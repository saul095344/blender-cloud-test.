#!/usr/bin/env python3
"""Render a frame range from an audio-timed ChronicleX production plan."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import time
import traceback

import bpy

from chroniclex.production_scene import build_production


def smoke_check(scene):
    names = set(bpy.data.objects.keys())
    required = (
        "ChronicleX explorer 0_root",
        "ChronicleX companion 0_root",
        "ChronicleX explorer 0_head_pivot",
        "ChronicleX explorer 0_eyebrow_-1",
        "ChronicleX explorer 0_mouth_shock_ink",
        "ChronicleX companion 0_mouth_shock_ink",
        "ChronicleX vertical tracking camera",
        "Shot 1 | warm key",
    )
    missing = [name for name in required if name not in names]
    if missing:
        raise RuntimeError(f"Character/scene smoke check failed; missing {missing}")
    head_outline = bpy.data.objects["ChronicleX explorer 0_head_outline"]
    bpy.context.view_layer.update()
    if max(head_outline.dimensions.x, head_outline.dimensions.y) > 1.5 or head_outline.dimensions.z > 0.001:
        raise RuntimeError(
            "ChronicleX head must remain a small, flat 2D shape; "
            f"measured dimensions={tuple(round(value, 3) for value in head_outline.dimensions)}."
        )
    hero = bpy.data.objects["ChronicleX explorer 0_root"]
    partner = bpy.data.objects["ChronicleX companion 0_root"]
    camera = scene.camera
    head = bpy.data.objects["ChronicleX explorer 0_head_pivot"]
    if not hero.animation_data or not partner.animation_data or not camera.animation_data or not head.animation_data:
        raise RuntimeError("Character joints and cinematic camera must have actual animation keyframes.")
    fish = next((obj for obj in bpy.data.objects if "fish" in obj.name.lower()), None)
    if fish is None:
        raise RuntimeError("Underwater benchmark scene is missing animated marine life.")
    if not fish.animation_data:
        raise RuntimeError("Underwater benchmark fish must have animation keyframes.")
    if not any("kelp" in obj.name.lower() and obj.animation_data for obj in bpy.data.objects):
        raise RuntimeError("Underwater benchmark scene is missing animated kelp.")
    if not any("mouth" in obj.name.lower() and obj.animation_data for obj in bpy.data.objects):
        raise RuntimeError("Facial expression animation keyframes were not created.")
    scene.frame_set(scene.frame_start)
    camera_start = camera.matrix_world.copy()
    hero_start = hero.matrix_world.copy()
    scene.frame_set(scene.frame_end)
    camera_end = camera.matrix_world.copy()
    hero_end = hero.matrix_world.copy()
    if (camera_start.translation - camera_end.translation).length < 0.05:
        raise RuntimeError("The camera must move during the benchmark.")
    if (hero_start.translation - hero_end.translation).length < 0.05:
        raise RuntimeError("The lead character must move during the benchmark.")
    scene.frame_set(scene.frame_start)
    print(
        "BLENDER_SCENE_SMOKE_OK 2D_characters=2 expressions=animated "
        "body_animation=keyframed camera=keyframed fish=present kelp=animated",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start-frame", type=int, required=True)
    parser.add_argument("--end-frame", type=int, required=True)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--save-blend", action="store_true")
    parser.add_argument("--smoke-check", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    if args.start_frame < 1 or args.end_frame < args.start_frame or args.end_frame > plan["frame_count"]:
        parser.error("The requested frame range is outside the production plan.")
    started = time.monotonic()
    plan["render_start_frame"] = args.start_frame
    plan["render_end_frame"] = args.end_frame
    scene = build_production(plan)
    scene.frame_start = args.start_frame
    scene.frame_end = args.end_frame
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = args.samples
    else:
        scene.eevee.taa_render_samples = args.samples
    args.out.mkdir(parents=True, exist_ok=True)
    scene.render.threads_mode = "FIXED"
    scene.render.threads = max(1, args.threads)
    scene.render.filepath = str(args.out / "frame_")
    if args.smoke_check:
        smoke_check(scene)
    if args.save_blend:
        blend_path = args.out / "animation_benchmark.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"BLEND_SAVED path={blend_path}", flush=True)

    elapsed = 0.0
    rendered = 0
    total = args.end_frame - args.start_frame + 1
    for frame in range(args.start_frame, args.end_frame + 1):
        output = args.out / f"frame_{frame:06d}.jpg"
        if args.resume and output.is_file() and output.stat().st_size > 1000:
            print(f"FRAME_RESUME frame={frame}/{plan['frame_count']} existing={output.stat().st_size} bytes", flush=True)
            rendered += 1
            continue
        scene.frame_set(frame)
        scene.render.filepath = str(output)
        frame_started = time.monotonic()
        percent = 100.0 * (frame - args.start_frame + 1) / total
        print(
            f"FRAME_START frame={frame}/{plan['frame_count']} batch_progress={percent:.1f}% "
            f"size={scene.render.resolution_x}x{scene.render.resolution_y} samples={args.samples}",
            flush=True,
        )
        try:
            bpy.ops.render.render(write_still=True)
            if not output.is_file() or output.stat().st_size < 1000:
                raise RuntimeError(f"Blender did not produce a valid frame: {output}")
        except Exception:
            print(f"FRAME_ERROR frame={frame}/{plan['frame_count']}", flush=True)
            traceback.print_exc()
            raise
        frame_elapsed = time.monotonic() - frame_started
        elapsed += frame_elapsed
        rendered += 1
        average = elapsed / max(1, rendered)
        remaining = (total - rendered) * average
        print(
            f"FRAME_DONE frame={frame}/{plan['frame_count']} batch_progress={percent:.1f}% "
            f"render_seconds={frame_elapsed:.2f} average_seconds={average:.2f} "
            f"batch_eta_seconds={remaining:.1f} file_bytes={output.stat().st_size}",
            flush=True,
        )
    metadata = {
        "start_frame": args.start_frame,
        "end_frame": args.end_frame,
        "rendered_frames": args.end_frame - args.start_frame + 1,
        "blender": bpy.app.version_string,
        "platform": platform.platform(),
        "engine": scene.render.engine,
        "render_seconds": round(time.monotonic() - started, 2),
        "render_resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "render_samples": scene.cycles.samples if scene.render.engine == "CYCLES" else scene.eevee.taa_render_samples,
        "denoising": bool(scene.cycles.use_denoising) if scene.render.engine == "CYCLES" else "not-applicable",
    }
    meta_path = args.out / f"batch-{args.start_frame:06d}-{args.end_frame:06d}-meta.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"BATCH_OK frames={metadata['rendered_frames']} seconds={metadata['render_seconds']}", flush=True)


if __name__ == "__main__":
    main()
