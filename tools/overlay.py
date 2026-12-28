#!/usr/bin/env python3
"""Apply optional color grading, SRT subtitles, badge, and lower-third overlays via ffmpeg."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

GRADE_FILTERS: dict[str, str] = {
    "cinema": (
        "eq=contrast=1.08:saturation=1.06,"
        "colorbalance=rs=-0.04:gs=0.01:bs=0.05:rh=0.05:gh=0.01:bh=-0.04"
    ),
    "warm": "colorbalance=rs=0.08:gs=0.02:bs=-0.08",
    "cool": "colorbalance=rs=-0.08:gs=0.02:bs=0.08",
    "bw": "hue=s=0,eq=contrast=1.12",
}


def escape_drawtext(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
    )


def escape_filter_path(path: str) -> str:
    return (
        os.path.abspath(path)
        .replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
    )


def build_filter_chain(
    grade: str | None,
    srt_path: str | None,
    badge: str | None,
    lower_third: str | None,
) -> list[str]:
    filters: list[str] = []

    if grade:
        filters.append(GRADE_FILTERS[grade])

    if badge:
        text = escape_drawtext(badge)
        filters.append(
            f"drawtext=text='{text}':"
            "fontcolor=white:fontsize=20:"
            "x=w-tw-28:y=24:"
            "box=1:boxcolor=black@0.55:boxborderw=10"
        )

    if lower_third:
        if "|" in lower_third:
            title_raw, subtitle_raw = lower_third.split("|", 1)
        else:
            title_raw, subtitle_raw = lower_third, ""

        title = escape_drawtext(title_raw.strip())
        subtitle = escape_drawtext(subtitle_raw.strip())
        bar_y = "h-108" if subtitle else "h-76"
        bar_h = "84" if subtitle else "52"

        filters.append(
            f"drawbox=x=28:y={bar_y}:w=460:h={bar_h}:color=black@0.6:t=fill"
        )
        filters.append(
            f"drawbox=x=28:y={bar_y}:w=5:h={bar_h}:color=0x38bdf8@1.0:t=fill"
        )
        filters.append(
            f"drawtext=text='{title}':"
            f"fontcolor=white:fontsize=24:x=48:y={bar_y}+12"
        )
        if subtitle:
            filters.append(
                f"drawtext=text='{subtitle}':"
                f"fontcolor=0xcbd5e1:fontsize=16:x=48:y={bar_y}+48"
            )

    if srt_path:
        escaped = escape_filter_path(srt_path)
        style = (
            "FontSize=18,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,BorderStyle=3,"
            "Outline=1,BackColour=&H80000000,MarginV=24"
        )
        filters.append(f"subtitles='{escaped}':force_style='{style}'")

    return filters


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Overlay subtitles, color grading, badge, and lower-third onto a video."
    )
    parser.add_argument("--in", dest="input_path", required=True, help="Input video file")
    parser.add_argument("--out", dest="output_path", required=True, help="Output video file")
    parser.add_argument("--srt", dest="srt_path", help="Optional SRT subtitle file")
    parser.add_argument(
        "--grade",
        choices=sorted(GRADE_FILTERS.keys()),
        help="Optional color grade preset",
    )
    parser.add_argument("--badge", help="Optional top-right text badge")
    parser.add_argument(
        "--lower-third",
        dest="lower_third",
        help='Optional lower-third overlay formatted as "Title|Subtitle"',
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not shutil.which("ffmpeg"):
        print("error: ffmpeg not found on PATH", file=sys.stderr)
        return 1

    if not os.path.isfile(args.input_path):
        print(f"error: input file not found: {args.input_path}", file=sys.stderr)
        return 1

    if args.srt_path and not os.path.isfile(args.srt_path):
        print(f"error: subtitle file not found: {args.srt_path}", file=sys.stderr)
        return 1

    filters = build_filter_chain(
        grade=args.grade,
        srt_path=args.srt_path,
        badge=args.badge,
        lower_third=args.lower_third,
    )

    cmd = ["ffmpeg", "-y", "-i", args.input_path]
    if filters:
        cmd.extend(["-vf", ",".join(filters)])
    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            args.output_path,
        ]
    )

    result = subprocess.run(cmd, check=False)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
