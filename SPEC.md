# ditmotion Specification

`ditmotion` implements a deterministic, pure-integer programmatic video and audio rendering contract written in [Dit](https://github.com/ditlang/Dit).

## Frame Contract

Every visual composition exposes a pure pixel shader function:

```text
draw_px(x, y, frame, total_frames) -> packed 0x00RRGGBB
```

- All math uses **fixed-point integers** (`0..1000` normalized time `t`, `0..255` alpha, `-1000..1000` trig waves, 64-bit fused mul-div `K`).
- Zero floating-point operations are used, guaranteeing bit-exact frame determinism across runs and targets.

## Streaming Output Protocols

- **Video (`PPM P6`)**: streams raw `P6\n<W> <H>\n255\n<W*H*3 RGB bytes>` via a single reusable scanline buffer (`H#max(1024, W*3+64)`) and buffered `s #1` syscalls.
- **Audio (`RIFF/WAVE PCM`)**:
  - `src/audio.dt`: `8000 Hz`, 16-bit mono, `5.0s` (`80,044` bytes).
  - `src/audio_hq.dt`: `44100 Hz`, 16-bit mono, `4.0s` (`352,844` bytes), pad + 120 BPM kick + hi-hat.

## Module Function ID Map

| Module | ID Range | Purpose |
|---|---|---|
| `src/math.dt` | `f10..f19` | `min`, `max`, `abs`, `clamp`, `lerp`, `dist_sq`, `rem`, `inv_lerp`, `sin_wave`, `cos_wave` |
| `src/easing.dt` | `f20..f29` | 10 easing curves (`linear`, `quad`, `cubic`, `smoothstep`, `out_back`, `out_bounce`) |
| `src/color.dt` | `f30..f39` | RGB pack/unpack, `blend_rgb`, `add_rgb`, `scale_rgb`, `hue_rgb`, `palette` |
| `src/font.dt` | `f40..f45` | 45-glyph 5×5 bitmap font (`A–Z`, `0–9`, `- + . : / ! % ( )`) |
| `src/shapes.dt` | `f80..f87` | `box_hit`, `rrect_hit`, `circle_hit`, `ring_hit`, `soft_glow`, `grid_dot`, `vignette_mul`, `wipe_mask` |
| `src/fx.dt` | `f90..f97` | `scanlines`, `film_grain`, `checker_bg`, `starfield_hit`, `stripe_diag`, `iris_mask`, `diamond_hit`, `blinds_mask` |
| `src/audio.dt` | `f100..f103`, `f0` | 8 kHz PCM WAV synth (5.0s) |
| `src/grade.dt` | `f200..f206` | `brightness`, `contrast`, `grayscale`, `warm`, `cool`, `cinema`, `chroma_key` |
| `src/audio_hq.dt` | `f210..f214`, `f0` | 44.1 kHz multi-track PCM WAV synth (4.0s) |
| `src/sfx.dt` | `f220..f224` | `beat_pulse`, `sfx_kick`, `sfx_hihat`, `sfx_whoosh`, `sfx_pop` |
| `src/camera.dt` | `f230..f235` | `cam_pan_x`, `cam_shake`, `cam_zoom`, `bezier_quad`, `spring_01`, `parallax` |
| `src/blocks.dt` | `f240..f244` | `badge_hit`, `card_border`, `ticker_offset`, `split_half`, `anchor_center` |
| `tests/core_test.dt` | `f70`, `f0` | 59 deterministic assertions |
