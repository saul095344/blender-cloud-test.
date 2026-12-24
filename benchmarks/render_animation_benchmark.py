#!/usr/bin/env python3
"""Prepare a single, batched CPU render for the ChronicleX motion benchmark."""

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chroniclex.storyboard import build_plan
from prepare_production import captions_to_srt


NARRATION = (
    "Two explorers move through a shipwreck. One discovers a bronze mechanism, "
    "reaches for it, and lifts it as their companion reacts in amazement."
)
SOURCE_FPS = 12
OUTPUT_FPS = 30
RENDER_SIZE = (720, 1280)
BENCHMARK_SECONDS = 8.0
BATCH_FRAMES = 24


def _run(*args):
    subprocess.run(args, check=True)


def _audio_duration(audio):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
        check=True, capture_output=True, text=True,
    )
    return float(result.stdout.strip())


def build_benchmark_plan(duration):
    words = NARRATION.split()
    word_times = [
        {"text": word, "start": duration * index / len(words), "end": duration * (index + 1) / len(words)}
        for index, word in enumerate(words)
    ]
    plan = build_plan(
        duration, {"text": NARRATION, "words": word_times}, None,
        fps=SOURCE_FPS, width=RENDER_SIZE[0], height=RENDER_SIZE[1],
        batch_frames=BATCH_FRAMES,
    )
    cut_frame = min(max(1, round(duration * 0.48 * SOURCE_FPS)), plan["frame_count"] - 1)
    cut_time = cut_frame / SOURCE_FPS
    plan["scenes"] = [
        {
            "id": "benchmark_shipwreck",
            "title": "Explorers move through a shipwreck",
            "description": "Two divers walk through a detailed wreck, then turn toward the bronze relic.",
            "start": 0.0, "end": cut_time,
            "start_frame": 1, "end_frame": cut_frame,
            "setting": "underwater", "action": "walk", "emotion": "curiosity",
        },
        {
            "id": "benchmark_discovery",
            "title": "One explorer lifts the mechanism from the wreck",
            "description": "The lead diver reaches for the ancient mechanism while their companion reacts in awe.",
            "start": cut_time, "end": duration,
            "start_frame": cut_frame + 1, "end_frame": plan["frame_count"],
            "setting": "underwater", "action": "lift", "emotion": "shock",
        },
    ]
    plan.update({
        "fps": SOURCE_FPS,
        "render_engine": "CYCLES",
        "samples": 4,
        "adaptive_threshold": 0.03,
        "denoise": True,
        "output_fps": OUTPUT_FPS,
        "output_width": 1080,
        "output_height": 1920,
        "preview_width": 540,
        "preview_height": 960,
        "output_frame_count": math.ceil(duration * OUTPUT_FPS),
        "batch_frames": BATCH_FRAMES,
        "benchmark_seconds": BENCHMARK_SECONDS,
        "animation_method": "12 fps rendered poses; FFmpeg motion interpolation to 30 fps",
    })
    batches = []
    for index, start in enumerate(range(1, plan["frame_count"] + 1, BATCH_FRAMES)):
        end = min(plan["frame_count"], start + BATCH_FRAMES - 1)
        batches.append({"batch": index, "start": start, "end": end})
    plan["batches"] = batches
    matrix = {"include": batches}
    metadata = {
        "duration": duration,
        "render_fps": SOURCE_FPS,
        "delivery_fps": OUTPUT_FPS,
        "render_resolution": list(RENDER_SIZE),
        "delivery_resolution": [plan["output_width"], plan["output_height"]],
        "source_frames": plan["frame_count"],
        "output_frames": plan["output_frame_count"],
        "samples": plan["samples"],
        "batch_count": len(batches),
        "render_engine": plan["render_engine"],
        "animation_method": plan["animation_method"],
    }
    return plan, matrix, metadata


def prepare(output):
    output.mkdir(parents=True, exist_ok=True)
    audio = output / "benchmark_narration.wav"
    speech = shutil.which("espeak-ng") or shutil.which("espeak")
    if not speech:
        raise RuntimeError("The benchmark requires espeak-ng for offline narration.")
    source_audio = output / "benchmark_narration_source.wav"
    _run(speech, "-v", "en-us", "-s", "185", "-w", str(source_audio), NARRATION)
    duration = min(BENCHMARK_SECONDS, _audio_duration(source_audio))
    _run("ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(source_audio),
         "-t", f"{duration:.6f}", "-c:a", "pcm_s16le", str(audio))
    source_audio.unlink()
    plan, matrix, metadata = build_benchmark_plan(duration)
    (output / "production.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (output / "matrix.json").write_text(json.dumps(matrix), encoding="utf-8")
    (output / "captions.srt").write_text(captions_to_srt(plan["captions"]), encoding="utf-8")
    (output / "benchmark-metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(
        f"BENCHMARK_PLAN_OK duration={duration:.3f}s source_frames={plan['frame_count']} "
        f"batches={len(plan['batches'])} source_size={RENDER_SIZE[0]}x{RENDER_SIZE[1]} samples={plan['samples']}",
        flush=True,
    )


def main():
    output = Path(os.environ.get("CHRONICLEX_OUT", ROOT / "out" / "benchmark")).resolve()
    prepare(output)


if __name__ == "__main__":
    main()
