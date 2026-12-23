#!/usr/bin/env python3
"""Mux narration, optional music/effects and external captions into the finished MP4."""

import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--captions", type=Path)
    parser.add_argument("--caption-mode", choices=("burn", "srt", "both", "none"), default="burn")
    parser.add_argument("--music", type=Path)
    parser.add_argument("--sfx", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
        "-framerate", str(plan["fps"]), "-start_number", "1",
        "-i", str(args.frames / "frame_%06d.jpg"), "-i", str(args.audio),
    ]
    audio_inputs = ["[1:a]aresample=48000,volume=1.0[voice]"]
    next_input = 2
    if args.music:
        command.extend(["-stream_loop", "-1", "-i", str(args.music)])
        audio_inputs.append(f"[{next_input}:a]aresample=48000,volume=0.16[music]")
        next_input += 1
    if args.sfx:
        command.extend(["-i", str(args.sfx)])
        audio_inputs.append(f"[{next_input}:a]aresample=48000,volume=0.35[sfx]")
        next_input += 1
    inputs = ["[voice]"]
    if args.music:
        inputs.append("[music]")
    if args.sfx:
        inputs.append("[sfx]")
    filters = ";".join(audio_inputs)
    filters += ";" + "".join(inputs) + f"amix=inputs={len(inputs)}:duration=first:dropout_transition=0,atrim=duration={plan['duration']:.6f},asetpts=N/SR/TB[aout]"
    command.extend(["-filter_complex", filters, "-map", "0:v:0", "-map", "[aout]"])

    caption_file = args.captions
    if args.caption_mode in {"burn", "both"}:
        if not caption_file or not caption_file.is_file():
            parser.error("Burned captions require a valid --captions SRT file.")
        font_size = round(50 * int(plan["width"]) / 1080)
        margin = round(480 * int(plan["height"]) / 1920)
        force_style = (
            f"FontName=DejaVu Sans,FontSize={font_size},PrimaryColour=&H00FFFFFF&,"
            "OutlineColour=&H00101010&,BorderStyle=1,Outline=3,Shadow=1,"
            f"Alignment=2,MarginV={margin}"
        )
        command.extend(["-vf", f"subtitles={caption_file}:force_style='{force_style}'"])
    command.extend([
        "-frames:v", str(plan["frame_count"]), "-t", f"{plan['duration']:.6f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(plan["fps"]),
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(args.out),
    ])
    subprocess.run(command, check=True)
    if args.caption_mode in {"srt", "both"}:
        if not caption_file or not caption_file.is_file():
            parser.error("SRT output requires a valid --captions file.")
        args.out.with_suffix(".srt").write_bytes(caption_file.read_bytes())
    print(f"ASSEMBLY_OK output={args.out} duration={plan['duration']:.3f}s")


if __name__ == "__main__":
    main()
