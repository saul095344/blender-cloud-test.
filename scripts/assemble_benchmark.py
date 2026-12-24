#!/usr/bin/env python3
"""Create a preview and 1080x1920 delivery from one reusable frame-batch render."""

import argparse
import json
from pathlib import Path
import subprocess


def _run(command):
    subprocess.run(command, check=True)


def _render(plan, frames, audio, captions, output, width, height, output_fps):
    seconds = float(plan["duration"])
    frame_count = int(plan["output_frame_count"])
    scale = f"scale={width}:{height}:flags=lanczos"
    style = (
        f"FontName=DejaVu Sans,FontSize={round(50 * width / 1080)},"
        "PrimaryColour=&H00FFFFFF&,OutlineColour=&H00101010&,"
        "BorderStyle=1,Outline=3,Shadow=1,Alignment=2,"
        f"MarginV={round(480 * height / 1920)}"
    )
    filters = (
        f"[0:v]tpad=stop_mode=clone:stop_duration=0.5,"
        f"minterpolate=fps={output_fps}:mi_mode=mci:mc_mode=obmc:me_mode=bidir:vsbmc=1,"
        f"{scale},subtitles={captions}:force_style='{style}'[v];"
        f"[1:a]aresample=48000,atrim=duration={seconds:.6f},asetpts=N/SR/TB[a]"
    )
    _run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-framerate", str(plan["fps"]), "-start_number", "1",
        "-i", str(frames / "frame_%06d.jpg"), "-i", str(audio),
        "-filter_complex", filters, "-map", "[v]", "-map", "[a]",
        "-frames:v", str(frame_count),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", str(output_fps),
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(output),
    ])
    print(f"BENCHMARK_VIDEO_OK path={output} resolution={width}x{height} fps={output_fps}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--captions", type=Path, required=True)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    _render(
        plan, args.frames, args.audio, args.captions,
        args.out / "chroniclex-benchmark-preview.mp4",
        int(plan["preview_width"]), int(plan["preview_height"]), int(plan["output_fps"]),
    )
    _render(
        plan, args.frames, args.audio, args.captions,
        args.out / "chroniclex-animation-benchmark.mp4",
        int(plan["output_width"]), int(plan["output_height"]), int(plan["output_fps"]),
    )
    _run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-i", str(args.out / "chroniclex-animation-benchmark.mp4"),
        "-vf", "fps=1/1,scale=270:480,tile=4x2",
        "-frames:v", "1", "-update", "1", str(args.out / "contact-sheet.jpg"),
    ])
    (args.out / "captions.srt").write_bytes(args.captions.read_bytes())
    report = json.loads(args.metadata.read_text(encoding="utf-8"))
    report.update({
        "preview": "chroniclex-benchmark-preview.mp4",
        "final": "chroniclex-animation-benchmark.mp4",
        "scene_inventory": {"2d_character_sheets": 2, "independent_render_batches": len(plan["batches"])},
        "contact_sheet": "contact-sheet.jpg",
    })
    (args.out / "benchmark-metadata.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("BENCHMARK_ASSEMBLY_OK preview_and_full_size_mp4 contact_sheet captions", flush=True)


if __name__ == "__main__":
    main()
