#!/usr/bin/env python3
"""Check MP4 metadata against narration duration and production settings."""

import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--video", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-show_entries",
         "stream=codec_type,width,height,r_frame_rate,avg_frame_rate,duration,nb_read_frames:format=duration",
         "-of", "json", str(args.video)],
        check=True, capture_output=True, text=True,
    )
    metadata = json.loads(result.stdout)
    video = next((stream for stream in metadata.get("streams", []) if stream["codec_type"] == "video"), None)
    audio = next((stream for stream in metadata.get("streams", []) if stream["codec_type"] == "audio"), None)
    if video is None or audio is None:
        raise ValueError("The final MP4 must contain both video and narration audio.")
    expected_width = int(plan.get("output_width", plan["width"]))
    expected_height = int(plan.get("output_height", plan["height"]))
    if (int(video["width"]), int(video["height"])) != (expected_width, expected_height):
        raise ValueError("Final video resolution does not match the production plan.")
    rate = video.get("avg_frame_rate") or video["r_frame_rate"]
    numerator, denominator = map(int, rate.split("/"))
    actual_fps = numerator / denominator
    expected_fps = int(plan.get("output_fps", plan["fps"]))
    if abs(actual_fps - expected_fps) > 0.01:
        raise ValueError(f"Expected {expected_fps} fps but received {actual_fps:.3f}.")
    expected_frames = int(plan.get("output_frame_count", plan["frame_count"]))
    if int(video.get("nb_read_frames", -1)) != expected_frames:
        raise ValueError(
            f"Expected {expected_frames} frames but read {video.get('nb_read_frames', 'unknown')}."
        )
    duration = float(metadata["format"]["duration"])
    tolerance = 1.0 / int(plan["fps"]) + 0.08
    if abs(duration - float(plan["duration"])) > tolerance:
        raise ValueError(f"Final duration {duration:.3f}s does not match narration {plan['duration']:.3f}s.")
    if float(audio.get("duration", duration)) < float(plan["duration"]) - tolerance:
        raise ValueError("The narration audio stream ends before the planned narration duration.")
    print(f"VIDEO_OK resolution={video['width']}x{video['height']} fps={actual_fps:g} duration={duration:.3f}s")


if __name__ == "__main__":
    main()
