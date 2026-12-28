#!/usr/bin/env python3
"""Deterministic visual regression diff tool for ditmotion renders using ffmpeg."""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

PSNR_RE = re.compile(r"average:([0-9.]+|inf)", re.IGNORECASE)
SSIM_RE = re.compile(r"All:([0-9.]+)", re.IGNORECASE)


def probe_stream(path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_frames,duration",
        "-show_entries",
        "format=duration,size",
        "-of",
        "json",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path}: {res.stderr.strip()}")
    data = json.loads(res.stdout or "{}")
    streams = data.get("streams") or []
    if not streams:
        raise RuntimeError(f"No video stream found in {path}")
    s = streams[0]
    fmt = data.get("format") or {}
    nb_frames = s.get("nb_frames")
    duration = s.get("duration") or fmt.get("duration")
    return {
        "codec": s.get("codec_name"),
        "width": int(s["width"]) if s.get("width") is not None else None,
        "height": int(s["height"]) if s.get("height") is not None else None,
        "pix_fmt": s.get("pix_fmt"),
        "r_frame_rate": s.get("r_frame_rate"),
        "nb_frames": int(nb_frames) if nb_frames not in (None, "N/A") else None,
        "duration": float(duration) if duration not in (None, "N/A") else None,
        "size": int(fmt["size"]) if fmt.get("size") not in (None, "N/A") else path.stat().st_size,
    }


def compute_psnr_ssim(base: Path, curr: Path) -> tuple[float, float]:
    cmd = [
        "ffmpeg",
        "-v",
        "info",
        "-i",
        str(base),
        "-i",
        str(curr),
        "-lavfi",
        "[0:v][1:v]psnr;[0:v][1:v]ssim",
        "-f",
        "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg diff failed: {res.stderr.strip()}")
    log = res.stderr
    psnr_matches = PSNR_RE.findall(log)
    ssim_matches = SSIM_RE.findall(log)
    if not psnr_matches or not ssim_matches:
        raise RuntimeError("Could not parse PSNR/SSIM output from ffmpeg")
    raw_psnr = psnr_matches[-1].lower()
    psnr = math.inf if raw_psnr == "inf" else float(raw_psnr)
    ssim = float(ssim_matches[-1])
    return psnr, ssim


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare two rendered videos with ffmpeg PSNR/SSIM and stream metadata checks."
    )
    parser.add_argument("base", help="Baseline video path.")
    parser.add_argument("curr", help="Current video path to compare against baseline.")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    parser.add_argument(
        "--min-psnr",
        type=float,
        default=35.0,
        help="Minimum passing PSNR in dB (default: 35).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        err = "ffmpeg and ffprobe are required on PATH."
        if args.json:
            print(json.dumps({"pass": False, "error": err}))
        else:
            print(f"error: {err}", file=sys.stderr)
        return 1

    base = Path(args.base)
    curr = Path(args.curr)
    for p in (base, curr):
        if not p.is_file():
            err = f"File not found: {p}"
            if args.json:
                print(json.dumps({"pass": False, "error": err}))
            else:
                print(f"error: {err}", file=sys.stderr)
            return 1

    try:
        base_meta = probe_stream(base)
        curr_meta = probe_stream(curr)
    except RuntimeError as exc:
        if args.json:
            print(json.dumps({"pass": False, "error": str(exc)}))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1

    reasons: list[str] = []
    if (base_meta["width"], base_meta["height"]) != (curr_meta["width"], curr_meta["height"]):
        reasons.append(
            f"resolution mismatch: {base_meta['width']}x{base_meta['height']} != {curr_meta['width']}x{curr_meta['height']}"
        )
    if (
        base_meta["nb_frames"] is not None
        and curr_meta["nb_frames"] is not None
        and base_meta["nb_frames"] != curr_meta["nb_frames"]
    ):
        reasons.append(
            f"frame count mismatch: {base_meta['nb_frames']} != {curr_meta['nb_frames']}"
        )
    if base_meta["r_frame_rate"] != curr_meta["r_frame_rate"]:
        reasons.append(
            f"fps mismatch: {base_meta['r_frame_rate']} != {curr_meta['r_frame_rate']}"
        )

    psnr: float | None = None
    ssim: float | None = None
    if not any(r.startswith("resolution mismatch") for r in reasons):
        try:
            psnr, ssim = compute_psnr_ssim(base, curr)
        except RuntimeError as exc:
            if args.json:
                print(json.dumps({"pass": False, "error": str(exc)}))
            else:
                print(f"error: {exc}", file=sys.stderr)
            return 1
        if not math.isinf(psnr) and psnr < args.min_psnr:
            reasons.append(f"PSNR {psnr:.2f} dB < threshold {args.min_psnr:.2f} dB")

    passed = len(reasons) == 0
    psnr_out = "inf" if (psnr is not None and math.isinf(psnr)) else (round(psnr, 4) if psnr is not None else None)
    ssim_out = round(ssim, 6) if ssim is not None else None

    result = {
        "pass": passed,
        "base": str(base),
        "curr": str(curr),
        "min_psnr": args.min_psnr,
        "psnr": psnr_out,
        "ssim": ssim_out,
        "reasons": reasons,
        "metadata": {
            "base": base_meta,
            "curr": curr_meta,
        },
    }

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        status = "PASS" if passed else "FAIL"
        psnr_str = "inf" if psnr_out == "inf" else (f"{psnr_out:.2f} dB" if psnr_out is not None else "n/a")
        ssim_str = f"{ssim_out:.6f}" if ssim_out is not None else "n/a"
        print(
            f"{status}: {base} vs {curr} | PSNR={psnr_str} (min {args.min_psnr:.2f} dB) | SSIM={ssim_str}"
        )
        print(
            f"  base: {base_meta['width']}x{base_meta['height']} @ {base_meta['r_frame_rate']} "
            f"({base_meta['nb_frames']} frames, {base_meta['codec']}, {base_meta['pix_fmt']})"
        )
        print(
            f"  curr: {curr_meta['width']}x{curr_meta['height']} @ {curr_meta['r_frame_rate']} "
            f"({curr_meta['nb_frames']} frames, {curr_meta['codec']}, {curr_meta['pix_fmt']})"
        )
        for r in reasons:
            print(f"  diff: {r}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
