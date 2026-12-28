# ditmotion

An ultra-compact, deterministic programmatic video engine written in **[Dit](https://github.com/ditlang/Dit)** — a systems-language alternative to [HyperFrames](https://github.com/heygen-com/hyperframes).

Instead of writing HTML/CSS/JS and driving headless Chromium + Node.js, **ditmotion** compiles your video composition straight to a tiny **native binary** that evaluates every frame with pure fixed-point integer math and streams raw `P6` RGB frames directly into `ffmpeg` to produce MP4 or GIF video.

## Showcase Contact Sheet

5-scene showcase reel (`src/motion.dt` — 150 frames, 5.0s @ 30fps) rendered directly in pure Dit:

![ditmotion 5-scene contact sheet](docs/contact_sheet.png)

## Built-in Examples

| Lower Third (`lower_third`) | Bar Chart (`bar_chart`) | Countdown (`countdown`) | Orbital Wave (`particles`) |
| :---: | :---: | :---: | :---: |
| ![Lower Third](docs/lower_third.png) | ![Bar Chart](docs/bar_chart.png) | ![Countdown](docs/countdown.png) | ![Particles](docs/particles.png) |

## Features

- **Pure fixed-point math (`src/math.dt`)**: `min`, `max`, `abs`, `clamp`, `lerp`, `inv_lerp`, `dist_sq`, Euclidean `rem`, plus integer `sin_wave` & `cos_wave` (`-1000..1000`).
- **10 easing curves (`src/easing.dt`)**: `linear`, `in_quad`, `out_quad`, `in_out_quad`, `in_cubic`, `out_cubic`, `smoothstep`, `out_back` (spring overshoot), and `out_bounce`.
- **Color & bloom system (`src/color.dt`)**: packed `0xRRGGBB`, alpha blending (`blend_rgb`), additive glow/bloom (`add_rgb`), brightness scaling (`scale_rgb`), HSV color wheel (`hue_rgb`), and curated dark UI `palette`.
- **2D shapes & FX (`src/shapes.dt`)**: rectangles, rounded cards (`rrect_hit`), circles, rings, radial `soft_glow`, architectural dot grids, cinematic `vignette_mul`, and diagonal `wipe_mask`.
- **Full 5×5 bitmap font (`src/font.dt`)**: 45 built-in glyphs (`A–Z`, `0–9`, `- + . : / ! % ( )`) — zero external font files or libraries.
- **6 ready-to-render compositions**: `motion`, `minimal`, `lower_third`, `bar_chart`, `countdown`, and `particles`.
- **Export options**: standard MP4, **HD 1280×720 (`--hd`)**, optimized palette-gen **GIF (`--gif`)**, and **5×2 contact sheet** preview generation.

## ditmotion vs HyperFrames

| | HyperFrames | ditmotion |
|---|---|---|
| Authoring language | HTML / CSS / JS (TypeScript) | Pure [Dit](https://github.com/ditlang/Dit) (`.dt`) |
| Runtime | Node.js + Headless Chromium | Standalone native binary (**~18–20 KB**) |
| Frame math | Browser layout / JS floats | Fixed-point integers (`0..1000`, bit-exact) |
| Typography | Web fonts / DOM | Built-in 45-glyph pure-Dit 5×5 bitmap font |
| Output | MP4 via Chromium capture + FFmpeg | MP4 / HD / GIF via direct `P6` pipe + FFmpeg |
| Type & effect checking | TypeScript | Built-in `dit check` (`@i`, `@n` effects) |

## Requirements

- [Dit](https://github.com/ditlang/Dit) compiler (`dit` on `PATH`, sibling `../Dit/dit`, or set `DIT=/path/to/dit`)
- `ffmpeg` and `ffprobe`

## Quickstart

```sh
./ditmotion list                                    # List all 6 compositions
./ditmotion check                                   # Type & effect check all modules
./ditmotion test                                    # Run 52/52 deterministic assertions
./ditmotion render build/motion.mp4 motion          # Render 5-scene showcase MP4
./ditmotion render build/motion_hd.mp4 motion --hd  # Render upscaled 1280×720 HD MP4
./ditmotion render build/motion.gif motion --gif    # Render optimized animated GIF
./ditmotion render-all                              # Render all 6 compositions
./ditmotion preview build/motion.mp4                # Extract keyframes + contact sheet
./ditmotion bench                                   # Print binary size and render timing
```

## Project Layout

```text
ditmotion/
├── ditmotion                  # CLI wrapper
├── SPEC.md                    # Frame contract, P6 protocol & function ID map
├── src/
│   ├── math.dt                # Pure math & integer sin/cos wave oscillators
│   ├── easing.dt              # 10 fixed-point easing curves
│   ├── color.dt               # RGB, blend, additive bloom, color wheel & palette
│   ├── font.dt                # Full 45-glyph 5×5 bitmap font
│   ├── shapes.dt              # Rounded rects, circles, rings, glow, vignette, wipe
│   ├── motion.dt              # 5-scene showcase reel (150 frames, 5.0s @ 30fps)
│   └── minimal.dt             # Minimal 2-second progress bar composition
├── examples/
│   ├── lower_third.dt         # Broadcast slide-in lower third
│   ├── bar_chart.dt           # Staggered animated bar chart
│   ├── countdown.dt           # 3-2-1-GO glowing ring countdown
│   └── particles.dt           # 5-orb additive-bloom rainbow wave
├── tests/
│   └── core_test.dt           # 52 deterministic assertions
└── docs/
    ├── contact_sheet.png      # 5×2 timeline overview of src/motion.dt
    ├── lower_third.png        # Preview — examples/lower_third.dt
    ├── bar_chart.png          # Preview — examples/bar_chart.dt
    ├── countdown.png          # Preview — examples/countdown.dt
    └── particles.png          # Preview — examples/particles.dt
```

## License

MIT — see [LICENSE](LICENSE).
