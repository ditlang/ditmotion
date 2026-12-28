# ditmotion Specification

`ditmotion` implements a deterministic, pure-integer programmatic video rendering contract written in [Dit](https://github.com/ditlang/Dit).

## Frame Contract

Every composition exposes a pure pixel shader function:

```text
draw_px(x, y, frame, total_frames) -> packed 0x00RRGGBB
```

- All math uses **fixed-point integers** (`0..1000` normalized time `t`, `0..255` alpha, `-1000..1000` trig waves, 64-bit fused mul-div `K`).
- Zero floating-point operations are used, guaranteeing bit-exact frame determinism across runs and targets.
- Scenes compose cleanly as pure functions taking `(x, y, t)`.

## Streaming Output Protocol

`ditmotion` streams raw **PPM (`P6`)** frames directly to `stdout` using a single reusable 1 KB scanline buffer (`H#1024`) and buffered `write(1, buf, len)` syscalls (`s #1`):

```text
P6\n<width> <height>\n255\n<width * height * 3 raw RGB bytes>
```

Pipe directly into `ffmpeg` to produce H.264 MP4 or optimized palette-gen GIF output.

## Module Function ID Map

| Module | ID Range | Functions |
|---|---|---|
| `src/math.dt` | `f10..f19` | `min`, `max`, `abs`, `clamp`, `lerp`, `dist_sq`, `rem` (Euclidean), `inv_lerp`, `sin_wave`, `cos_wave` |
| `src/easing.dt` | `f20..f29` | `clamp01`, `linear`, `in_quad`, `out_quad`, `in_out_quad`, `out_cubic`, `smoothstep`, `in_cubic`, `out_back`, `out_bounce` |
| `src/color.dt` | `f30..f39` | `rgb`, `ch_r`, `ch_g`, `ch_b`, `blend_ch`, `blend_rgb`, `add_rgb` (additive bloom), `scale_rgb`, `hue_rgb` (color wheel), `palette` |
| `src/font.dt` | `f40..f45` | Full 5×5 bitmap font dispatcher (45 glyphs: `A–Z`, `0–9`, `- + . : / ! % ( )`), `pow2`, pixel sampler |
| `src/shapes.dt` | `f80..f87` | `box_hit`, `rrect_hit` (rounded rect), `circle_hit`, `ring_hit`, `soft_glow`, `grid_dot`, `vignette_mul`, `wipe_mask` |
| `src/motion.dt` | `f50..f67`, `f0` | 5-scene showcase reel (150 frames, 5.0s @ 30fps) |
| `src/minimal.dt` | `f50..f51`, `f0` | Minimal 2-second animated progress bar composition |
| `examples/lower_third.dt` | `f50..f57`, `f0` | Broadcast slide-in rounded lower-third overlay |
| `examples/bar_chart.dt` | `f50..f65`, `f0` | Animated staggered vertical bar chart |
| `examples/countdown.dt` | `f50..f57`, `f0` | 3-2-1-GO glowing ring countdown |
| `examples/particles.dt` | `f53..f57`, `f0` | 5-orb additive-bloom rainbow orbital wave |
| `tests/core_test.dt` | `f70`, `f0` | 52 deterministic assertions over all core modules |
