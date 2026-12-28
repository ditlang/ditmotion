#!/usr/bin/env python3
"""Compile declarative .dtm JSON compositions into runnable pure-Dit (.dt) files."""

import argparse
import json
import os
import sys


def parse_hex_color(value, default=(11, 15, 30)):
    if not value:
        return default
    s = str(value).strip()
    if s.startswith("#"):
        s = s[1:]
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        raise ValueError(f"Invalid hex color: {value!r}")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def rgb_expr(rgb):
    r, g, b = rgb
    return f"c30 #{r} #{g} #{b}"


def text_width(text, scale):
    n = len(text)
    if n == 0:
        return 0
    return n * 6 * scale - scale


def fit_scale(text, max_width, preferred, minimum=1):
    if not text:
        return minimum
    for s in range(preferred, minimum - 1, -1):
        if text_width(text, s) <= max_width:
            return s
    return minimum


def emit_char_table(fn_id, text):
    """Emit f<fn_id> i>i returning ASCII code for index 0 (0 if out of range)."""
    s = text.upper()
    if not s:
        return f"f{fn_id} i>i #0"
    parts = [f"f{fn_id} i>i"]
    for idx, ch in enumerate(s):
        code = ord(ch)
        if code == 32:
            continue
        parts.append(f"~ = 0 #{idx} #{code}")
    parts.append("#0")
    return " ".join(parts)


def emit_text_hit(fn_id, tbl_id, text, x0, y0, scale):
    """Emit f<fn_id> ii>i returning 1 if pixel (x, y) hits the scaled bitmap text."""
    s = text.upper()
    if not s:
        return f"f{fn_id} ii>i #0"
    w = text_width(s, scale)
    h = 5 * scale
    x1 = x0 + w - 1
    y1 = y0 + h - 1
    step = 6 * scale
    return (
        f"f{fn_id} ii>i"
        f" ~ < 0 #{x0} #0"
        f" ~ > 0 #{x1} #0"
        f" ~ < 1 #{y0} #0"
        f" ~ > 1 #{y1} #0"
        f" S L2 / - 0 #{x0} #{step}"
        f" S L3 / - c16 - 0 #{x0} #{step} #1 #{scale}"
        f" S L4 / - 1 #{y0} #{scale}"
        f" ~ > 3 #4 #0"
        f" c42 c{tbl_id} 2 3 4"
    )


def emit_scene_title(fn_id, width, height, bg_rgb, bg2_rgb, accent_rgb, scene_rgb, title_fn, sub_fn, title_y, sub_y, title_scale, sub_scale):
    """Style 'title': gradient bg, subtle dot grid, animated underline, rising title & fading subtitle."""
    bar_y = title_y + 5 * title_scale + max(4, height // 36)
    bar_max_half = max(12, width * 3 // 10)
    bar_h = max(2, height // 90)
    cx = width // 2
    dot_step = max(12, width // 20)
    max_y = max(1, height - 1)
    shift_max = max(6, height // 15)
    # Local slots for iii>i: args 0=x, 1=y, 2=t; scratch 3..7
    # L3: current color (starts as bg gradient)
    # L4: eased progress 0..1000
    # L5: y-shift for title
    # L6: bar half-width
    # L7: subtitle alpha 0..255
    bg_e = rgb_expr(bg_rgb)
    bg2_e = rgb_expr(bg2_rgb)
    sc_e = rgb_expr(scene_rgb)
    ac_e = rgb_expr(accent_rgb)
    return (
        f"f{fn_id} iii>i"
        f" S L3 c35 {bg_e} {bg2_e} K 1 #255 #{max_y}"
        f" S L3 ~ = c85 0 1 #{dot_step} #1 c36 3 {ac_e} #35 3"
        f" S L4 c25 c17 #0 #550 2"
        f" S L5 - #{shift_max} K 4 #{shift_max} #1000"
        f" S L6 K c25 c17 #150 #750 2 #{bar_max_half} #1000"
        f" S L7 K c25 c17 #250 #850 2 #255 #1000"
        f" S L3 ~ = c{title_fn} 0 - 1 5 #1 c35 3 c30 #248 #250 #255 K 4 #255 #1000 3"
        f" S L3 ~ = c{sub_fn} 0 1 #1 c35 3 c30 #180 #195 #215 7 3"
        f" ~ = c80 - 0 - #{cx} 6 - 1 #{bar_y} * 6 #2 #{bar_h} #1 {sc_e} 3"
    )


def emit_scene_bars(fn_id, width, height, bg_rgb, bg2_rgb, accent_rgb, scene_rgb, title_fn, sub_fn):
    """Style 'bars': header text + 6 staggered animated vertical bars."""
    max_y = max(1, height - 1)
    bar_count = 6
    margin_x = max(12, width // 10)
    usable_w = max(bar_count * 6, width - margin_x * 2)
    slot_w = usable_w // bar_count
    bar_w = max(4, slot_w * 2 // 3)
    gap_offset = (slot_w - bar_w) // 2
    base_y = height - max(14, height // 10)
    max_bar_h = max(20, height * 48 // 100)
    heights_pct = [48, 82, 62, 95, 70, 88]
    starts = [0, 80, 160, 240, 320, 400]
    ends = [620, 700, 780, 860, 940, 1000]

    bg_e = rgb_expr(bg_rgb)
    bg2_e = rgb_expr(bg2_rgb)
    sc_e = rgb_expr(scene_rgb)
    ac_e = rgb_expr(accent_rgb)

    parts = [
        f"f{fn_id} iii>i",
        f"S L3 c35 {bg_e} {bg2_e} K 1 #255 #{max_y}",
        f"S L3 ~ = c{title_fn} 0 1 #1 c30 #248 #250 #255 3",
        f"S L3 ~ = c{sub_fn} 0 1 #1 c30 #160 #176 #204 3",
        f"S L3 ~ = 1 #{base_y} c30 #100 #116 #139 3",
    ]
    for idx in range(bar_count):
        bx = margin_x + idx * slot_w + gap_offset
        bh_max = max(6, max_bar_h * heights_pct[idx] // 100)
        blend_a = idx * 255 // (bar_count - 1)
        st = starts[idx]
        en = ends[idx]
        # L4 = current bar height, L5 = bar top y
        parts.append(
            f"S L4 K c25 c17 #{st} #{en} 2 #{bh_max} #1000"
            f" S L5 - #{base_y} 4"
            f" S L3 ~ = c80 - 0 #{bx} - 1 5 #{bar_w} 4 #1 c35 {sc_e} {ac_e} #{blend_a} 3"
        )
    parts.append("3")
    return " ".join(parts)


def emit_scene_orb(fn_id, width, height, bg_rgb, bg2_rgb, accent_rgb, scene_rgb, title_fn, sub_fn):
    """Style 'orb': glowing breathing orb, crisp ring, orbiting satellite dot, centered text."""
    cx = width // 2
    cy = height // 2
    max_y = max(1, height - 1)
    min_dim = min(width, height)
    glow_r = max(18, min_dim * 38 // 100)
    ring_r = max(14, min_dim * 30 // 100)
    ring_t = max(2, min_dim // 50)
    orbit_r = max(16, min_dim * 36 // 100)
    sat_r = max(2, min_dim // 35)

    bg_e = rgb_expr(bg_rgb)
    bg2_e = rgb_expr(bg2_rgb)
    sc_e = rgb_expr(scene_rgb)
    ac_e = rgb_expr(accent_rgb)

    # L3: color
    # L4: dx = x - cx, L5: dy = y - cy
    # L6: orbit angle 0..360 (from t), then sat dx/dy computed inline
    # L7: glow alpha
    return (
        f"f{fn_id} iii>i"
        f" S L3 c35 {bg_e} {bg2_e} K 1 #255 #{max_y}"
        f" S L4 - 0 #{cx}"
        f" S L5 - 1 #{cy}"
        f" S L7 c84 4 5 #{glow_r}"
        f" S L3 c36 3 {sc_e} K 7 #160 #255"
        f" S L3 ~ = c83 4 5 #{ring_r} #{ring_t} #1 {ac_e} 3"
        f" S L6 K 2 #360 #1000"
        f" S L3 ~ = c82 - 4 K c19 6 #{orbit_r} #1000 - 5 K c18 6 #{orbit_r} #1000 #{sat_r} #1 c30 #255 #255 #255 3"
        f" S L3 ~ = c{title_fn} 0 1 #1 c30 #248 #250 #255 3"
        f" ~ = c{sub_fn} 0 1 #1 c30 #185 #200 #225 3"
    )


def emit_scene_card(fn_id, width, height, bg_rgb, bg2_rgb, accent_rgb, scene_rgb, title_fn, sub_fn):
    """Style 'card': dot grid bg, animated rounded card with accent stripe, centered title & subtitle."""
    max_y = max(1, height - 1)
    card_w = max(40, width * 78 // 100)
    card_h = max(32, height * 56 // 100)
    card_x = (width - card_w) // 2
    card_y = (height - card_h) // 2
    stripe_h = max(3, height // 45)
    dot_step = max(12, width // 20)
    shift_max = max(8, height // 10)
    card_bg = (
        min(255, bg_rgb[0] + 18),
        min(255, bg_rgb[1] + 22),
        min(255, bg_rgb[2] + 34),
    )

    bg_e = rgb_expr(bg_rgb)
    bg2_e = rgb_expr(bg2_rgb)
    sc_e = rgb_expr(scene_rgb)
    ac_e = rgb_expr(accent_rgb)
    cb_e = rgb_expr(card_bg)

    # L3: color
    # L4: y slide offset (out_back / out_cubic)
    # L5: local card x
    # L6: local card y
    # L7: card hit (0 or 1)
    return (
        f"f{fn_id} iii>i"
        f" S L3 c35 {bg_e} {bg2_e} K 1 #255 #{max_y}"
        f" S L3 ~ = c85 0 1 #{dot_step} #1 c36 3 {ac_e} #40 3"
        f" S L4 - #{shift_max} K c25 c17 #0 #520 2 #{shift_max} #1000"
        f" S L5 - 0 #{card_x}"
        f" S L6 - - 1 4 #{card_y}"
        f" S L7 c81 5 6 #{card_w} #{card_h}"
        f" S L3 ~ = 7 #1 c35 3 {cb_e} #235 3"
        f" S L3 ~ = 7 #1 ~ < 6 #{stripe_h} {sc_e} 3 3"
        f" S L3 ~ = c{title_fn} 0 - 1 4 #1 c30 #248 #250 #255 3"
        f" ~ = c{sub_fn} 0 - 1 4 #1 c30 #168 #184 #210 3"
    )


def apply_set_overrides(spec, overrides):
    for item in overrides:
        if "=" not in item:
            raise ValueError(f"Invalid --set override (expected key=val): {item!r}")
        key, val = item.split("=", 1)
        key = key.strip()
        if key in ("width", "height", "fps"):
            spec[key] = int(val)
        elif key == "duration":
            spec["duration"] = float(val)
        elif key in ("bg", "bg2", "accent"):
            spec[key] = val
        elif key.startswith("scene."):
            parts = key.split(".", 2)
            if len(parts) != 3:
                raise ValueError(f"Invalid scene override: {item!r}")
            idx = int(parts[1])
            field = parts[2]
            scenes = spec.setdefault("scenes", [])
            if idx < 0 or idx >= len(scenes):
                raise IndexError(f"Scene index {idx} out of range (0..{len(scenes)-1})")
            if field == "duration":
                scenes[idx][field] = float(val)
            else:
                scenes[idx][field] = val
        elif key in ("title", "subtitle", "style", "color"):
            scenes = spec.setdefault("scenes", [])
            if not scenes:
                scenes.append({})
            scenes[0][key] = val
        else:
            raise ValueError(f"Unknown --set key: {key!r}")


def compile_dtm(spec):
    width = int(spec.get("width", 320))
    height = int(spec.get("height", 180))
    fps = int(spec.get("fps", 30))
    if width <= 0 or height <= 0 or fps <= 0:
        raise ValueError("width, height, and fps must be positive integers")

    bg_rgb = parse_hex_color(spec.get("bg", "#0b0f1e"))
    bg2_rgb = parse_hex_color(spec.get("bg2", "#172042"))
    accent_rgb = parse_hex_color(spec.get("accent", "#38bdf8"))

    scenes = spec.get("scenes")
    if not scenes:
        scenes = [
            {
                "title": "DITMOTION",
                "subtitle": "DECLARATIVE VIDEO",
                "duration": spec.get("duration", 2),
                "style": "title",
                "color": spec.get("accent", "#38bdf8"),
            }
        ]

    scene_durs = [max(0.05, float(s.get("duration", 2))) for s in scenes]
    total_dur = float(spec.get("duration", sum(scene_durs)))
    if total_dur <= 0:
        raise ValueError("duration must be positive")
    total_frames = max(1, round(total_dur * fps))

    # Allocate frame ranges proportionally across scenes so they sum exactly to total_frames.
    dur_sum = sum(scene_durs)
    ranges = []
    acc = 0
    for i, d in enumerate(scene_durs):
        if i == len(scene_durs) - 1:
            end = total_frames
        else:
            frames = max(1, round(total_frames * (d / dur_sum)))
            end = min(total_frames, acc + frames)
        ranges.append((acc, end))
        acc = end

    lines = [
        f";; Generated by tools/dtm_compile.py ({width}x{height} @ {fps}fps, {total_frames} frames, {len(scenes)} scene(s))",
        "u src/math.dt",
        "u src/easing.dt",
        "u src/color.dt",
        "u src/font.dt",
        "u src/shapes.dt",
    ]

    text_base = 100 + len(scenes)
    scene_fn_ids = []

    for i, scene in enumerate(scenes):
        title = str(scene.get("title", "")).upper()
        subtitle = str(scene.get("subtitle", "")).upper()
        style = str(scene.get("style", "title")).lower()
        scene_rgb = parse_hex_color(scene.get("color", spec.get("accent", "#38bdf8")))

        title_tbl_id = text_base + i * 4 + 0
        title_fn_id = text_base + i * 4 + 1
        sub_tbl_id = text_base + i * 4 + 2
        sub_fn_id = text_base + i * 4 + 3
        scene_fn_id = 100 + i
        scene_fn_ids.append(scene_fn_id)

        max_text_w = max(20, int(width * 0.86))
        if style == "bars":
            t_scale = fit_scale(title, max_text_w, max(1, height // 65), 1)
            s_scale = fit_scale(subtitle, max_text_w, max(1, height // 110), 1)
            t_y = max(6, height // 18)
            s_y = t_y + 5 * t_scale + max(4, height // 36)
        elif style == "card":
            card_w = max(40, width * 78 // 100)
            card_max_w = max(20, int(card_w * 0.84))
            t_scale = fit_scale(title, card_max_w, max(1, height // 55), 1)
            s_scale = fit_scale(subtitle, card_max_w, max(1, height // 105), 1)
            t_y = height // 2 - (5 * t_scale) // 2 - max(4, height // 24)
            s_y = t_y + 5 * t_scale + max(6, height // 22)
        else:
            t_scale = fit_scale(title, max_text_w, max(1, height // 45), 1)
            s_scale = fit_scale(subtitle, max_text_w, max(1, height // 100), 1)
            t_y = height // 2 - (5 * t_scale) // 2 - max(4, height // 28)
            s_y = t_y + 5 * t_scale + max(8, height // 14)

        t_x = max(0, (width - text_width(title, t_scale)) // 2)
        s_x = max(0, (width - text_width(subtitle, s_scale)) // 2)

        lines.append(emit_char_table(title_tbl_id, title))
        lines.append(emit_text_hit(title_fn_id, title_tbl_id, title, t_x, t_y, t_scale))
        lines.append(emit_char_table(sub_tbl_id, subtitle))
        lines.append(emit_text_hit(sub_fn_id, sub_tbl_id, subtitle, s_x, s_y, s_scale))

        if style == "title":
            lines.append(
                emit_scene_title(
                    scene_fn_id, width, height, bg_rgb, bg2_rgb, accent_rgb, scene_rgb,
                    title_fn_id, sub_fn_id, t_y, s_y, t_scale, s_scale,
                )
            )
        elif style == "bars":
            lines.append(
                emit_scene_bars(
                    scene_fn_id, width, height, bg_rgb, bg2_rgb, accent_rgb, scene_rgb,
                    title_fn_id, sub_fn_id,
                )
            )
        elif style == "orb":
            lines.append(
                emit_scene_orb(
                    scene_fn_id, width, height, bg_rgb, bg2_rgb, accent_rgb, scene_rgb,
                    title_fn_id, sub_fn_id,
                )
            )
        elif style == "card":
            lines.append(
                emit_scene_card(
                    scene_fn_id, width, height, bg_rgb, bg2_rgb, accent_rgb, scene_rgb,
                    title_fn_id, sub_fn_id,
                )
            )
        else:
            raise ValueError(f"Unsupported scene style: {style!r} (expected title, bars, orb, card)")

    # f53 iii>i: frame dispatcher
    if len(scenes) == 1:
        end_f = max(1, total_frames - 1)
        lines.append(f"f53 iii>i c{scene_fn_ids[0]} 0 1 c17 #0 #{end_f} 2")
    else:
        dispatch = ["f53 iii>i"]
        for i in range(len(scenes) - 1):
            start_f, end_f = ranges[i]
            span_end = max(start_f + 1, end_f - 1)
            dispatch.append(f"~ < 2 #{end_f} c{scene_fn_ids[i]} 0 1 c17 #{start_f} #{span_end} 2")
        last_start, last_end = ranges[-1]
        last_span_end = max(last_start + 1, last_end - 1)
        dispatch.append(f"c{scene_fn_ids[-1]} 0 1 c17 #{last_start} #{last_span_end} 2")
        lines.append(" ".join(dispatch))

    row_bytes = width * 3
    buf_size = max(1024, row_bytes + 64)

    lines.append(
        f"f57 ii>i@n S L2 #0 S W < 2 #{height} S L3 #0 S W < 3 #{width}"
        f" S L4 c53 3 2 1 S L5 * 3 #3"
        f" S L6 [ + 0 5 c31 4"
        f" S L6 [ + 0 + 5 #1 c32 4"
        f" S L6 [ + 0 + 5 #2 c33 4"
        f" L3 + 3 #1 S L7 s #1 0 #{row_bytes} L2 + 2 #1 #0"
    )
    lines.append(
        f'f0 >v@in S L0 H#{buf_size} S L1 #0 W < 1 #{total_frames}'
        f' S P"P6\\n{width} {height}\\n255\\n" S L2 c57 0 1 L1 + 1 #1'
    )
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Compile a declarative .dtm JSON composition to pure Dit (.dt)."
    )
    parser.add_argument("input", help="Input .dtm JSON file")
    parser.add_argument("output", help="Output .dt file")
    parser.add_argument("--set", dest="overrides", action="append", default=[], help="Override key=val (repeatable)")
    parser.add_argument("--width", type=int, help="Override video width")
    parser.add_argument("--height", type=int, help="Override video height")
    parser.add_argument("--fps", type=int, help="Override frames per second")
    args = parser.parse_args(argv)

    with open(args.input, "r", encoding="utf-8") as f:
        spec = json.load(f)

    if args.overrides:
        apply_set_overrides(spec, args.overrides)
    if args.width is not None:
        spec["width"] = args.width
    if args.height is not None:
        spec["height"] = args.height
    if args.fps is not None:
        spec["fps"] = args.fps

    dt_source = compile_dtm(spec)
    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(dt_source)
    return 0


if __name__ == "__main__":
    sys.exit(main())
