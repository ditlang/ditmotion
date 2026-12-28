---
name: ditmotion
description: Author, type-check, test, render, preview, and regression-diff deterministic programmatic videos and audio with Ditmotion (pure Dit compiled to native binaries piped to ffmpeg).
---

# Ditmotion Skill

Ditmotion compiles `.dt` compositions directly to tiny native binaries that emit raw PPM (`P6`) frames (and optional PCM WAV audio) using pure fixed-point integer math, then pipes into `ffmpeg` for MP4 (H.264/AAC) or GIF output.

## Workflow

1. **Discover compositions**
   ```sh
   ./ditmotion list
   ```
2. **Check types & effects**
   ```sh
   ./ditmotion check
   dit check path/to/comp.dt   # single file
   ```
3. **Run deterministic unit tests**
   ```sh
   ./ditmotion test
   ```
4. **Render video / audio**
   ```sh
   ./ditmotion render build/out.mp4 motion                 # MP4 (30fps)
   ./ditmotion render build/out_hd.mp4 mega_demo --hd      # 1280x720 HD
   ./ditmotion render build/out.gif motion --gif           # Optimized palette GIF
   ./ditmotion render build/out_av.mp4 motion --hd --audio # Mux pure-Dit AAC soundtrack
   ./ditmotion audio build/soundtrack.wav                  # Standalone 5.0s PCM WAV
   ./ditmotion preview build/out.mp4                       # Keyframes + contact sheet
   ./ditmotion bench                                       # Binary size & render timing
   ```
5. **Live preview studio**
   ```sh
   python3 tools/studio.py --video build/mega_demo.mp4 --port 8765
   ```
   Opens a zero-dependency dark-mode HTML5 preview server with byte-range scrubbing, Play/Pause, `-1f`/`+1f` stepping, speed (`0.5x`/`1x`/`2x`), live frame/timecode readout, one-click switching across `build/` and `docs/`, and an automatic reload banner when the file updates on disk.
6. **Visual regression diff**
   ```sh
   python3 tools/diff.py docs/mega_demo.mp4 build/mega_demo.mp4 --min-psnr 35
   python3 tools/diff.py docs/mega_demo.mp4 build/mega_demo.mp4 --json
   ```
   Validates resolution, frame rate, frame count, and `ffmpeg` PSNR/SSIM metrics. Exit code `0` = pass, `1` = diff/fail.

## Standard Library Modules (`src/*.dt`)

- `src/math.dt` — fixed-point helpers (`min`, `max`, `abs`, `clamp`, `lerp`, `inv_lerp`, `dist_sq`, `rem`, `sin_wave`, `cos_wave` scaled `-1000..1000`).
- `src/easing.dt` — easing curves (`linear`, `in_quad`, `out_quad`, `in_out_quad`, `in_cubic`, `out_cubic`, `smoothstep`, `out_back`, `out_bounce`).
- `src/color.dt` — packed `0xRRGGBB` math (`blend_rgb`, `add_rgb`, `scale_rgb`, `hue_rgb`, dark UI `palette`).
- `src/shapes.dt` — primitives & shading (`rrect_hit`, circles, rings, `soft_glow`, dot grids, `vignette_mul`, `wipe_mask`).
- `src/fx.dt` — post-FX & transitions (`scanlines`, `film_grain`, `checker_bg`, `starfield_hit`, `stripe_diag`, `iris_mask`, `diamond_hit`, `blinds_mask`).
- `src/font.dt` — 45-glyph pure-Dit 5×5 bitmap font (`A–Z`, `0–9`, `- + . : / ! % ( )`).
- `src/audio.dt` — pure-Dit RIFF/WAVE PCM synthesizer (8000 Hz, 16-bit mono, 5.0s).
- `src/motion.dt` — 5-scene showcase reel (150 frames @ 30fps).
- `src/minimal.dt` — minimal progress-bar starter composition (60 frames @ 30fps).

## Authoring Rules

- Keep frame and audio math **deterministic and integer-only** (fixed-point scaling, no random/clock calls).
- Start new compositions from `src/minimal.dt` or an `examples/*.dt` template and import only the `src/*.dt` modules you need.
- Emit valid PPM `P6` frames to stdout; never write debug logs to stdout.
- Always run `dit check <file>` and `./ditmotion test` before rendering.
- Re-render and verify against a baseline with `python3 tools/diff.py <base.mp4> <curr.mp4>`.
