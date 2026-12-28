# ditmotion Specification

`ditmotion` implements a deterministic, pure-integer programmatic video rendering contract written in [Dit](https://github.com/ditlang/Dit).

## Frame Contract

Every composition exposes a pure pixel shader function:

```text
draw_px(x, y, frame, total_frames) -> packed 0x00RRGGBB
```

- All math uses **fixed-point integers** (`0..1000` normalized time `t`, `0..255` alpha, 64-bit fused mul-div `K`).
- Zero floating-point operations are used, guaranteeing bit-exact frame determinism across runs and targets.
- Scenes compose cleanly as pure functions taking `(x, y, t)`.

## Streaming Output Protocol

`ditmotion` streams raw **PPM (`P6`)** frames directly to `stdout` using a single reusable 1 KB scanline buffer (`H#1024`) and buffered `write(1, buf, len)` syscalls (`s #1`):

```text
P6\n<width> <height>\n255\n<width * height * 3 raw RGB bytes>
```

Pipe directly into `ffmpeg` to produce H.264 MP4 output:

```sh
./build/ditmotion | ffmpeg -y -f image2pipe -framerate 30 -c:v ppm -i - -c:v libx264 -pix_fmt yuv420p out.mp4
```

## Module Function ID Map

| Module | ID Range | Purpose |
|---|---|---|
| `src/math.dt` | `f10..f16` | `min`, `max`, `abs`, `clamp`, `lerp`, `dist_sq`, `rem` |
| `src/easing.dt` | `f20..f26` | `clamp01`, `linear`, `in_quad`, `out_quad`, `in_out_quad`, `out_cubic`, `smoothstep` |
| `src/color.dt` | `f30..f35` | `rgb`, `ch_r`, `ch_g`, `ch_b`, `blend_ch`, `blend_rgb` |
| `src/font.dt` | `f40..f42` | 5×5 bitmap glyph lookup, `pow2`, pixel sampler |
| `src/motion.dt` | `f50..f60`, `f0` | Multi-scene composition and `P6` scanline streamer |
| `src/minimal.dt` | `f50..f51`, `f0` | Minimal 2-second animated progress bar composition |
| `tests/core_test.dt` | `f70`, `f0` | 27 deterministic assertions over pure core modules |
