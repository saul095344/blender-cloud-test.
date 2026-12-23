#!/usr/bin/env python3
"""Render a frame range from an audio-timed ChronicleX production plan."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import time

import bpy

from chroniclex.production_scene import build_production


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start-frame", type=int, required=True)
    parser.add_argument("--end-frame", type=int, required=True)
    parser.add_argument("--samples", type=int, default=32)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    if args.start_frame < 1 or args.end_frame < args.start_frame or args.end_frame > plan["frame_count"]:
        parser.error("The requested frame range is outside the production plan.")
    started = time.monotonic()
    scene = build_production(plan)
    scene.frame_start = args.start_frame
    scene.frame_end = args.end_frame
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = args.samples
    else:
        scene.eevee.taa_render_samples = args.samples
    args.out.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.out / "frame_")
    for frame in range(args.start_frame, args.end_frame + 1):
        scene.frame_set(frame)
        scene.render.filepath = str(args.out / f"frame_{frame:06d}.jpg")
        bpy.ops.render.render(write_still=True)
        output = args.out / f"frame_{frame:06d}.jpg"
        if not output.is_file() or output.stat().st_size < 1000:
            raise RuntimeError(f"Blender did not produce a valid frame: {output}")
    metadata = {
        "start_frame": args.start_frame,
        "end_frame": args.end_frame,
        "rendered_frames": args.end_frame - args.start_frame + 1,
        "blender": bpy.app.version_string,
        "platform": platform.platform(),
        "engine": scene.render.engine,
        "render_seconds": round(time.monotonic() - started, 2),
        "render_resolution": [scene.render.resolution_x, scene.render.resolution_y],
    }
    (args.out / "batch_meta.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"BATCH_OK frames={metadata['rendered_frames']} seconds={metadata['render_seconds']}")


if __name__ == "__main__":
    main()
