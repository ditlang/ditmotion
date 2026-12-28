# ditmotion Specification

`ditmotion` implements a deterministic, pure-integer programmatic video and audio rendering contract written in [Dit](https://github.com/ditlang/Dit).

## Frame Contract

Every visual composition exposes a pure pixel shader function:

```text
draw_px(x, y, frame, total_frames) -> packed 0x00RRGGBB
```

- All math uses **fixed-point integers** (`0..1000` normalized time `t`, `0..255` alpha, `-1000..1000` trig waves, 64-bit fused mul-div `K`).
- Zero floating-point operations are used, guaranteeing bit-exact frame determinism across runs and targets.
- Scenes compose cleanly as pure functions taking `(x, y, t)`.

## Streaming Output Protocols

### Video (`PPM P6`)
`ditmotion` streams raw **PPM (`P6`)** frames directly to `stdout` using a single reusable 1 KB scanline buffer (`H#1024`) and buffered `write(1, buf, len)` syscalls (`s #1`).

### Audio (`RIFF/WAVE PCM`)
`src/audio.dt` streams a standard 44-byte RIFF/WAVE header followed by 16-bit signed little-endian mono PCM samples at `8000 Hz` (`40,000` samples = `5.0s`).

## Module Function ID Map

| Module | ID Range | Functions |
|---|---|---|
| `src/math.dt` | `f10..f19` | `min`, `max`, `abs`, `clamp`, `lerp`, `dist_sq`, `rem`, `inv_lerp`, `sin_wave`, `cos_wave` |
| `src/easing.dt` | `f20..f29` | `clamp01`, `linear`, `in_quad`, `out_quad`, `in_out_quad`, `out_cubic`, `smoothstep`, `in_cubic`, `out_back`, `out_bounce` |
| `src/color.dt` | `f30..f39` | `rgb`, `ch_r`, `ch_g`, `ch_b`, `blend_ch`, `blend_rgb`, `add_rgb`, `scale_rgb`, `hue_rgb`, `palette` |
| `src/font.dt` | `f40..f45` | Full 5×5 bitmap font dispatcher (45 glyphs: `A–Z`, `0–9`, `- + . : / ! % ( )`), `pow2`, pixel sampler |
| `src/shapes.dt` | `f80..f87` | `box_hit`, `rrect_hit`, `circle_hit`, `ring_hit`, `soft_glow`, `grid_dot`, `vignette_mul`, `wipe_mask` |
| `src/fx.dt` | `f90..f97` | `scanlines`, `film_grain`, `checker_bg`, `starfield_hit`, `stripe_diag`, `iris_mask`, `diamond_hit`, `blinds_mask` |
| `src/audio.dt` | `f100..f103`, `f0` | Pure-Dit RIFF/WAVE PCM audio synthesizer (5.0s, 8000 Hz, 16-bit mono) |
| `src/motion.dt` | `f50..f67`, `f0` | 5-scene showcase reel (150 frames, 5.0s @ 30fps) |
| `src/minimal.dt` | `f50..f51`, `f0` | Minimal 2-second progress bar composition |
| `examples/*.dt` | `f50..f65`, `f0` | `lower_third`, `bar_chart`, `countdown`, `particles`, `audio_wave`, `starfield`, `terminal`, `transitions` |
| `tests/core_test.dt` | `f70`, `f0` | 59 deterministic assertions over all core modules |
