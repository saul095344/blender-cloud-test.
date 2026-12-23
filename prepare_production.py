#!/usr/bin/env python3
"""Probe narration, transcribe and write a timed ChronicleX production plan."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from chroniclex.storyboard import build_plan, read_script


def audio_duration(path: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    )
    try:
        duration = float(result.stdout.strip())
    except ValueError as exc:
        raise RuntimeError(f"ffprobe returned an invalid duration for {path}") from exc
    if duration <= 0:
        raise RuntimeError(f"Audio file has no positive duration: {path}")
    return duration


def transcribe(path: Path, model_name: str) -> dict:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Install faster-whisper to transcribe narration.") from exc
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _info = model.transcribe(
        str(path), beam_size=3, word_timestamps=True, vad_filter=True,
    )
    text_parts = []
    words = []
    for segment in segments:
        text_parts.append(segment.text.strip())
        if segment.words:
            for word in segment.words:
                words.append({
                    "text": word.word.strip(),
                    "start": float(word.start),
                    "end": float(word.end),
                })
        else:
            pieces = segment.text.split()
            span = max(0.0, segment.end - segment.start)
            for index, piece in enumerate(pieces):
                words.append({
                    "text": piece,
                    "start": segment.start + span * index / max(1, len(pieces)),
                    "end": segment.start + span * (index + 1) / max(1, len(pieces)),
                })
    return {"text": " ".join(text_parts).strip(), "words": words}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--script", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default="tiny.en")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--batch-frames", type=int, default=180)
    parser.add_argument("--engine", choices=("BLENDER_EEVEE_NEXT", "CYCLES"), default="BLENDER_EEVEE_NEXT")
    parser.add_argument("--samples", type=int, default=32)
    args = parser.parse_args()
    if not args.audio.is_file():
        parser.error(f"audio file not found: {args.audio}")
    duration = audio_duration(args.audio)
    transcript = transcribe(args.audio, args.model)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else None
    plan = build_plan(
        duration, transcript, read_script(args.script), args.fps, args.width,
        args.height, args.batch_frames, manifest,
    )
    plan["render_engine"] = args.engine
    plan["samples"] = args.samples
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "production.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (args.out / "captions.srt").write_text(captions_to_srt(plan["captions"]), encoding="utf-8")
    (args.out / "matrix.json").write_text(json.dumps({
        "include": [{"batch": b["index"], "start": b["start_frame"], "end": b["end_frame"]}
                    for b in plan["batches"]]
    }), encoding="utf-8")
    print(f"PLAN_OK duration={duration:.3f}s frames={plan['frame_count']} scenes={len(plan['scenes'])} batches={len(plan['batches'])}")


def captions_to_srt(captions: list[dict]) -> str:
    def timestamp(seconds: float) -> str:
        milliseconds = round(seconds * 1000)
        hours, remainder = divmod(milliseconds, 3_600_000)
        minutes, remainder = divmod(remainder, 60_000)
        seconds_part, millis = divmod(remainder, 1000)
        return f"{hours:02}:{minutes:02}:{seconds_part:02},{millis:03}"
    return "\n\n".join(
        f"{index}\n{timestamp(cue['start'])} --> {timestamp(cue['end'])}\n{cue['text']}"
        for index, cue in enumerate(captions, 1)
    ) + "\n"


if __name__ == "__main__":
    main()
