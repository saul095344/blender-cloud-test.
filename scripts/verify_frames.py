#!/usr/bin/env python3
"""Fail closed when a frame batch is missing, corrupt, or rendered at the wrong size."""

import argparse
import json
from pathlib import Path


def jpeg_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as image:
        if image.read(2) != b"\xff\xd8":
            raise ValueError(f"{path} is not a JPEG image.")
        while True:
            prefix = image.read(1)
            if not prefix:
                break
            if prefix != b"\xff":
                continue
            marker = image.read(1)
            while marker == b"\xff":
                marker = image.read(1)
            if marker in {b"\xd8", b"\xd9"}:
                continue
            length_bytes = image.read(2)
            if len(length_bytes) != 2:
                break
            length = int.from_bytes(length_bytes, "big")
            data = image.read(length - 2)
            if marker and marker[0] in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
                if len(data) < 5:
                    break
                return int.from_bytes(data[3:5], "big"), int.from_bytes(data[1:3], "big")
    raise ValueError(f"Could not read JPEG dimensions from {path}.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--frames", type=Path, required=True)
    parser.add_argument("--start-frame", type=int, default=1)
    parser.add_argument("--end-frame", type=int)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    expected_end = int(args.end_frame or plan["frame_count"])
    if args.start_frame < 1 or expected_end < args.start_frame or expected_end > int(plan["frame_count"]):
        raise ValueError("The requested validation range is outside the production plan.")
    width, height = int(plan["width"]), int(plan["height"])
    missing = []
    for frame in range(args.start_frame, expected_end + 1):
        path = args.frames / f"frame_{frame:06d}.jpg"
        if not path.is_file() or path.stat().st_size < 1000:
            missing.append(frame)
            continue
        actual = jpeg_size(path)
        if actual != (width, height):
            raise ValueError(f"Frame {frame} is {actual[0]}x{actual[1]}, expected {width}x{height}.")
    if missing:
        raise ValueError(f"Missing or empty frames ({len(missing)}): {missing[:20]}")
    expected_count = expected_end - args.start_frame + 1
    extra = sorted(args.frames.glob("frame_*.jpg"))
    if len(extra) != expected_count:
        raise ValueError(f"Expected {expected_count} frames, found {len(extra)}.")
    print(f"FRAMES_OK count={expected_count} resolution={width}x{height}")


if __name__ == "__main__":
    main()
