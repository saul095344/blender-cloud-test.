#!/usr/bin/env python3
"""Render a two-character walking, discovery and object-interaction benchmark."""

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from chroniclex.production_scene import build_production
from chroniclex.storyboard import build_plan
from prepare_production import captions_to_srt


NARRATION = (
    "Two explorers descend to a shipwreck. They uncover an ancient bronze mechanism "
    "and lift it carefully from the sand."
)


def command(*args):
    subprocess.run(args, check=True)


def get_duration(audio):
    value = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio)],
        text=True,
    )
    return float(value.strip())


def make_plan(duration, preview=False):
    words = NARRATION.split()
    timed = [
        {"text": word, "start": duration * i / len(words), "end": duration * (i + 1) / len(words)}
        for i, word in enumerate(words)
    ]
    plan = build_plan(duration, {"text": NARRATION, "words": timed}, None, fps=30,
                      width=540 if preview else 1080, height=960 if preview else 1920)
    split = min(max(1, round(duration * 0.53)), duration - 0.1)
    plan["scenes"] = [
        {
            "id": "benchmark_wreck",
            "title": "Explorers approach a wreck",
            "description": "Two divers walk through a detailed wreck site and turn toward the artifact.",
            "start": 0.0, "end": split, "start_frame": 1, "end_frame": math.ceil(split * 30),
            "setting": "underwater", "action": "walk", "emotion": "curious",
        },
        {
            "id": "benchmark_discovery",
            "title": "A diver finds the mechanism",
            "description": "One diver points, reaches for the bronze mechanism, and reacts with awe.",
            "start": split, "end": duration,
            "start_frame": math.floor(split * 30) + 1, "end_frame": plan["frame_count"],
            "setting": "workshop", "action": "reach", "emotion": "awe",
        },
    ]
    plan["render_engine"] = "CYCLES"
    plan["samples"] = 8 if preview else 16
    return plan


def render_pass(plan, frames_dir, blend_path=None):
    scene = build_production(plan)
    scene.render.resolution_x = plan["width"]
    scene.render.resolution_y = plan["height"]
    scene.render.resolution_percentage = 100
    scene.cycles.samples = int(plan["samples"])
    frames_dir.mkdir(parents=True, exist_ok=True)
    if blend_path:
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    for frame in range(1, plan["frame_count"] + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(frames_dir / f"frame_{frame:06d}.jpg")
        bpy.ops.render.render(write_still=True)
        path = frames_dir / f"frame_{frame:06d}.jpg"
        if not path.is_file() or path.stat().st_size < 1000:
            raise RuntimeError(f"Missing benchmark frame: {path}")


def main():
    output = Path(os.environ.get("CHRONICLEX_OUT", ROOT / "out" / "benchmark")).resolve()
    output.mkdir(parents=True, exist_ok=True)
    audio = output / "benchmark_narration.wav"
    voice = shutil.which("espeak-ng") or shutil.which("espeak")
    if not voice:
        raise RuntimeError("The benchmark requires espeak-ng to generate its offline narration.")
    command(voice, "-v", "en-us", "-s", "145", "-w", str(audio), NARRATION)
    duration = get_duration(audio)

    preview_plan = make_plan(duration, preview=True)
    (output / "preview_plan.json").write_text(json.dumps(preview_plan, indent=2), encoding="utf-8")
    (output / "preview_captions.srt").write_text(captions_to_srt(preview_plan["captions"]), encoding="utf-8")
    render_pass(preview_plan, output / "preview_frames")
    command(
        sys.executable, str(ROOT / "scripts" / "assemble_video.py"),
        "--plan", str(output / "preview_plan.json"), "--frames", str(output / "preview_frames"),
        "--audio", str(audio), "--captions", str(output / "preview_captions.srt"),
        "--caption-mode", "burn", "--out", str(output / "chroniclex-benchmark-preview.mp4"),
    )

    final_plan = make_plan(duration)
    (output / "production.json").write_text(json.dumps(final_plan, indent=2), encoding="utf-8")
    (output / "captions.srt").write_text(captions_to_srt(final_plan["captions"]), encoding="utf-8")
    render_pass(final_plan, output / "final_frames", output / "animation_benchmark.blend")
    command(
        sys.executable, str(ROOT / "scripts" / "assemble_video.py"),
        "--plan", str(output / "production.json"), "--frames", str(output / "final_frames"),
        "--audio", str(audio), "--captions", str(output / "captions.srt"),
        "--caption-mode", "both", "--out", str(output / "chroniclex-animation-benchmark.mp4"),
    )
    command(
        sys.executable, str(ROOT / "scripts" / "verify_video.py"),
        "--plan", str(output / "production.json"),
        "--video", str(output / "chroniclex-animation-benchmark.mp4"),
    )
    command(
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-i", str(output / "chroniclex-animation-benchmark.mp4"),
        "-vf", "fps=1/1,scale=270:480,tile=4x2",
        "-frames:v", "1", str(output / "contact-sheet.jpg"),
    )
    (output / "benchmark-metadata.json").write_text(json.dumps({
        "duration": duration,
        "fps": 30,
        "resolution": [1080, 1920],
        "frames": final_plan["frame_count"],
        "scenes": final_plan["scenes"],
        "engine": "Blender EEVEE Next",
        "blender": bpy.app.version_string,
    }, indent=2), encoding="utf-8")
    print(f"BENCHMARK_OK preview={output / 'chroniclex-benchmark-preview.mp4'} final={output / 'chroniclex-animation-benchmark.mp4'}")


if __name__ == "__main__":
    main()
