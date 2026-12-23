"""Audio-timed storyboard and caption planning for ChronicleX productions."""

from __future__ import annotations

import difflib
import math
import re
from pathlib import Path
from typing import Any


TOKEN_RE = re.compile(r"\b[\w'-]+\b", re.UNICODE)
SENTENCE_RE = re.compile(r"[^.!?]+(?:[.!?]+|$)", re.UNICODE)

SETTING_TERMS = {
    "underwater": {"underwater", "ocean", "sea", "shipwreck", "diver", "amphora", "submerged"},
    "desert": {"desert", "sand", "pyramid", "pharaoh", "egypt", "caravan", "oasis"},
    "workshop": {"gear", "gears", "mechanism", "machine", "bronze", "workshop", "instrument"},
    "battlefield": {"battle", "army", "soldier", "war", "siege", "weapon", "invaded"},
    "city": {"city", "street", "village", "market", "house", "crowd", "port"},
    "temple": {"temple", "shrine", "ritual", "priest", "altar", "sacred", "god"},
}


def _tokens(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(0), m.start(), m.end()) for m in TOKEN_RE.finditer(text)]


def _normal(word: str) -> str:
    return re.sub(r"[^\w']", "", word.lower(), flags=re.UNICODE)


def _fallback_word_times(text: str, duration: float) -> list[dict[str, Any]]:
    words = _tokens(text)
    if not words:
        return []
    return [
        {"text": word, "start": duration * i / len(words), "end": duration * (i + 1) / len(words)}
        for i, (word, _, _) in enumerate(words)
    ]


def align_script(script: str, transcript_words: list[dict[str, Any]], duration: float) -> list[dict[str, Any]]:
    """Map supplied script tokens onto speech-recognition word times, interpolating unmatched words."""
    script_tokens = _tokens(script)
    if not script_tokens:
        return []
    recognized = [_normal(str(w.get("text", ""))) for w in transcript_words]
    authored = [_normal(word) for word, _, _ in script_tokens]
    matched: dict[int, tuple[float, float]] = {}
    for block in difflib.SequenceMatcher(a=authored, b=recognized, autojunk=False).get_matching_blocks():
        for offset in range(block.size):
            source_index, recognized_index = block.a + offset, block.b + offset
            matched[source_index] = (
                float(transcript_words[recognized_index]["start"]),
                float(transcript_words[recognized_index]["end"]),
            )

    timed: list[dict[str, Any]] = []
    for index, (word, _, _) in enumerate(script_tokens):
        if index in matched:
            start, end = matched[index]
        else:
            before = max((i for i in matched if i < index), default=None)
            after = min((i for i in matched if i > index), default=None)
            if before is not None and after is not None:
                ratio = (index - before) / (after - before)
                start = matched[before][1] + (matched[after][0] - matched[before][1]) * ratio
                end = start + max(0.06, (matched[after][0] - matched[before][1]) / (after - before))
            elif before is not None:
                span = max(0.06, duration - matched[before][1]) / max(1, len(script_tokens) - before)
                start, end = matched[before][1] + span * (index - before - 1), matched[before][1] + span * (index - before)
            elif after is not None:
                span = max(0.06, matched[after][0]) / max(1, after + 1)
                start, end = span * index, span * (index + 1)
            else:
                start, end = duration * index / len(script_tokens), duration * (index + 1) / len(script_tokens)
        start = min(max(0.0, start), duration)
        end = min(max(start + 0.02, end), duration)
        timed.append({"text": word, "start": start, "end": end})
    cursor = 0.0
    for word in timed:
        word["start"] = max(cursor, word["start"])
        word["end"] = min(duration, max(word["start"] + 0.02, word["end"]))
        cursor = word["end"]
    return timed


def captions_from_words(
    words: list[dict[str, Any]], duration: float, max_chars: int = 34, max_words: int = 6
) -> list[dict[str, Any]]:
    """Create short, readable subtitle cues using word timing and punctuation pauses."""
    captions: list[dict[str, Any]] = []
    current: list[dict[str, Any]] = []

    def flush() -> None:
        if not current:
            return
        text = " ".join(str(item["text"]) for item in current)
        start = max(0.0, float(current[0]["start"]))
        end = min(duration, float(current[-1]["end"]))
        if end <= start:
            end = min(duration, start + 0.25)
        captions.append({"start": start, "end": end, "text": text})
        current.clear()

    for word in words:
        text = str(word.get("text", "")).strip()
        if not text:
            continue
        candidate = " ".join([*(str(item["text"]) for item in current), text])
        gap = float(word["start"]) - float(current[-1]["end"]) if current else 0.0
        ends_sentence = bool(re.search(r"[.!?][\"')\]]?$", text))
        if current and (
            len(candidate) > max_chars
            or len(current) >= max_words
            or gap > 0.55
            or float(word["end"]) - float(current[0]["start"]) > 3.8
        ):
            flush()
        current.append({**word, "text": text})
        if ends_sentence:
            flush()
    flush()
    return captions


def classify_setting(text: str, previous: str | None = None) -> str:
    terms = set(_normal(token[0]) for token in _tokens(text))
    scores = {name: len(terms & vocab) for name, vocab in SETTING_TERMS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else (previous or "historical_site")


def _action_for(text: str) -> str:
    words = set(_normal(token[0]) for token in _tokens(text))
    if words & {"discover", "found", "finds", "found", "uncover", "reveals", "revealed", "notice", "saw"}:
        return "discover"
    if words & {"pick", "picked", "lift", "lifts", "held", "hold", "touch", "touches", "grab"}:
        return "reach"
    if words & {"walk", "walked", "run", "ran", "travel", "crossed", "arrived", "approached"}:
        return "walk"
    if words & {"predict", "calculated", "calculate", "measured", "examined", "study", "studied", "built"}:
        return "inspect"
    if words & {"danger", "impossible", "shocking", "strange", "mystery", "astonishing"}:
        return "react"
    return "gesture"


def _sentence_records(text: str, words: list[dict[str, Any]], duration: float) -> list[dict[str, Any]]:
    records = []
    word_index = 0
    for match in SENTENCE_RE.finditer(text):
        sentence = match.group(0).strip()
        positions = [t for t in _tokens(sentence)]
        if not positions:
            continue
        count = len(positions)
        segment = words[word_index: word_index + count]
        word_index += count
        if segment:
            start = float(segment[0]["start"])
            end = float(segment[-1]["end"])
        else:
            start, end = 0.0, duration
        records.append({"text": sentence, "start": start, "end": end})
    if not records:
        return [{"text": text.strip(), "start": 0.0, "end": duration}]
    records[0]["start"] = 0.0
    records[-1]["end"] = duration
    for index in range(1, len(records)):
        if records[index]["start"] < records[index - 1]["end"]:
            boundary = (records[index]["start"] + records[index - 1]["end"]) / 2
            records[index - 1]["end"] = boundary
            records[index]["start"] = boundary
    return records


def plan_scenes(text: str, words: list[dict[str, Any]], duration: float, fps: int) -> list[dict[str, Any]]:
    sentences = _sentence_records(text, words, duration)
    groups: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    current_setting: str | None = None
    for sentence in sentences:
        setting = classify_setting(sentence["text"], current_setting)
        sentence_action = _action_for(sentence["text"])
        previous_action = _action_for(" ".join(item["text"] for item in current)) if current else None
        elapsed = current[-1]["end"] - current[0]["start"] if current else 0.0
        has_setting_shift = current_setting is not None and setting != current_setting and setting != "historical_site"
        sentence_length = sentence["end"] - sentence["start"]
        action_shift = (
            current
            and sentence_action in {"walk", "discover", "reach", "inspect", "react"}
            and sentence_action != previous_action
            and (previous_action != "gesture" or elapsed >= 2.0)
        )
        if current and (
            has_setting_shift or action_shift or (elapsed >= 7.0 and sentence_length >= 1.0)
        ):
            groups.append(current)
            current = []
            current_setting = None
        current.append(sentence)
        if setting != "historical_site":
            current_setting = setting
    if current:
        groups.append(current)

    scenes = []
    for index, group in enumerate(groups, 1):
        start = 0.0 if index == 1 else group[0]["start"]
        end = duration if index == len(groups) else group[-1]["end"]
        description = " ".join(item["text"] for item in group).strip()
        setting = classify_setting(description, "historical_site")
        scenes.append({
            "id": f"shot_{index:02d}",
            "title": description[:72],
            "description": description,
            "start": round(max(0.0, start), 3),
            "end": round(min(duration, max(end, start + 0.1)), 3),
            "setting": setting,
            "action": _action_for(description),
            "emotion": "surprise" if _action_for(description) in {"discover", "react"} else "curious",
            "start_frame": max(1, math.floor(start * fps) + 1),
            "end_frame": max(1, math.ceil(end * fps)),
        })
    if scenes:
        scenes[0]["start"] = 0.0
        scenes[0]["start_frame"] = 1
        scenes[-1]["end"] = duration
        scenes[-1]["end_frame"] = math.ceil(duration * fps)
    return scenes


def _manifest_scenes(manifest: dict[str, Any], duration: float, fps: int) -> list[dict[str, Any]]:
    scenes = manifest.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("A scene manifest must contain a non-empty 'scenes' array.")
    normalized = []
    for index, item in enumerate(scenes, 1):
        if not isinstance(item, dict):
            raise ValueError(f"Manifest scene {index} must be an object.")
        start = float(item.get("start", 0 if index == 1 else -1))
        end = float(item.get("end", duration if index == len(scenes) else -1))
        if start < 0 or end <= start or end > duration + 0.01:
            raise ValueError(f"Manifest scene {index} has an invalid time range.")
        description = str(item.get("description") or item.get("title") or "").strip()
        if not description:
            raise ValueError(f"Manifest scene {index} needs a description or title.")
        normalized.append({
            "id": str(item.get("id") or f"shot_{index:02d}"),
            "title": str(item.get("title") or description[:72]),
            "description": description,
            "start": start,
            "end": min(end, duration),
            "setting": str(item.get("setting") or classify_setting(description, "historical_site")),
            "action": str(item.get("action") or _action_for(description)),
            "emotion": str(item.get("emotion") or "curious"),
            "start_frame": max(1, math.floor(start * fps) + 1),
            "end_frame": min(math.ceil(duration * fps), math.ceil(end * fps)),
        })
    normalized.sort(key=lambda item: item["start"])
    if normalized[0]["start"] > 0.01 or normalized[-1]["end"] < duration - 0.01:
        raise ValueError("Manifest scenes must cover the complete narration from 0 to its end.")
    for previous, current in zip(normalized, normalized[1:]):
        if current["start"] < previous["end"] - 0.01:
            raise ValueError("Manifest scene ranges must not overlap.")
        if current["start"] > previous["end"] + 0.01:
            raise ValueError("Manifest scene ranges must cover the narration without gaps.")
    normalized[0]["start"] = 0.0
    normalized[0]["start_frame"] = 1
    normalized[-1]["end"] = duration
    normalized[-1]["end_frame"] = math.ceil(duration * fps)
    return normalized


def build_plan(
    duration: float,
    transcript: dict[str, Any],
    script: str | None,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    batch_frames: int = 180,
    manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if duration <= 0 or fps <= 0 or width <= 0 or height <= 0 or batch_frames <= 0:
        raise ValueError("Audio duration, frame rate, dimensions, and batch size must be positive.")
    recognized_words = transcript.get("words") or _fallback_word_times(str(transcript.get("text", "")), duration)
    recognized_words = [
        {
            **word,
            "start": max(0.0, min(duration, float(word["start"]))),
            "end": min(duration, max(float(word["start"]) + 0.02, float(word["end"]))),
        }
        for word in recognized_words
        if float(word.get("start", 0.0)) < duration and float(word.get("end", 0.0)) > 0.0
    ]
    caption_words = align_script(script, recognized_words, duration) if script else recognized_words
    caption_text = script if script else str(transcript.get("text", ""))
    if not caption_text.strip() or not caption_words:
        raise ValueError("Speech recognition and the supplied script both produced no usable words.")
    scenes = _manifest_scenes(manifest, duration, fps) if manifest else plan_scenes(caption_text, caption_words, duration, fps)
    frame_count = math.ceil(duration * fps)
    batches = [
        {"index": index, "start_frame": start, "end_frame": min(frame_count, start + batch_frames - 1)}
        for index, start in enumerate(range(1, frame_count + 1, batch_frames))
    ]
    return {
        "duration": round(duration, 6),
        "fps": fps,
        "width": width,
        "height": height,
        "frame_count": frame_count,
        "transcript": str(transcript.get("text", "")),
        "script_used": bool(script),
        "scenes": scenes,
        "captions": captions_from_words(caption_words, duration),
        "batches": batches,
    }


def read_script(path: str | Path | None) -> str | None:
    if path is None:
        return None
    value = Path(path).read_text(encoding="utf-8").strip()
    return value or None
