# ditmotion

An ultra-compact, deterministic programmatic video **and audio** engine written in **[Dit](https://github.com/ditlang/Dit)** — a systems-language alternative to [HyperFrames](https://github.com/heygen-com/hyperframes).

Instead of writing HTML/CSS/JS and driving headless Chromium + Node.js, **ditmotion** compiles your composition straight to a tiny **native binary (~17–22 KB)** that evaluates every frame and audio sample with pure fixed-point integer math and streams directly into `ffmpeg` to produce MP4 (H.264 + AAC) or GIF output.

## 32-Second Ditlang Promo Pitch (`examples/ditlang_pitch.dt`)

960 frames (32.0s @ 30fps, rendered to **1280×720 HD MP4 + looped pure-Dit AAC soundtrack**, 1.3 MB, 52 KB binary):

[![Ditlang 32-second promo pitch video (click for full HD MP4 with audio)](docs/ditlang_pitch.gif)](docs/ditlang_pitch.mp4)

▶️ **[Play / Download Full HD MP4 with Audio (`ditlang_pitch.mp4`, 1280×720, 1.3 MB)](docs/ditlang_pitch.mp4)** · [Raw MP4](https://github.com/ditlang/ditmotion/raw/main/docs/ditlang_pitch.mp4)

<details>
<summary>View 4×2 Contact Sheet</summary>

![ditlang 32-second promotional pitch contact sheet](docs/ditlang_pitch_sheet.png)

</details>

```sh
./ditmotion render build/ditlang_pitch.mp4 ditlang_pitch --hd --audio
```

## 8-Scene Mega Demo (`examples/mega_demo.dt`)

240 frames (8.0s @ 30fps, rendered to **1280×720 HD MP4 + looped pure-Dit AAC soundtrack**, 858 KB):

[![ditmotion 8-scene mega demo video (click for full HD MP4 with audio)](docs/mega_demo.gif)](docs/mega_demo.mp4)

▶️ **[Play / Download Full HD MP4 with Audio (`mega_demo.mp4`, 1280×720, 858 KB)](docs/mega_demo.mp4)** · [Raw MP4](https://github.com/ditlang/ditmotion/raw/main/docs/mega_demo.mp4)

<details>
<summary>View 4×2 Contact Sheet</summary>

![ditmotion 8-scene mega demo contact sheet](docs/mega_demo_sheet.png)

</details>

```sh
./ditmotion render build/mega_demo.mp4 mega_demo --hd --audio
```

## Showcase Contact Sheet

5-scene showcase reel (`src/motion.dt` — 150 frames, 5.0s @ 30fps) rendered directly in pure Dit:

![ditmotion 5-scene contact sheet](docs/contact_sheet.png)

## Built-in Examples (10 Compositions)

| Audio Wave (`audio_wave`) | Starfield (`starfield`) | Terminal (`terminal`) | Transitions (`transitions`) |
| :---: | :---: | :---: | :---: |
| ![Audio Wave](docs/audio_wave.png) | ![Starfield](docs/starfield.png) | ![Terminal](docs/terminal.png) | ![Transitions](docs/transitions.png) |

| Lower Third (`lower_third`) | Bar Chart (`bar_chart`) | Countdown (`countdown`) | Orbital Wave (`particles`) |
| :---: | :---: | :---: | :---: |
| ![Lower Third](docs/lower_third.png) | ![Bar Chart](docs/bar_chart.png) | ![Countdown](docs/countdown.png) | ![Particles](docs/particles.png) |

| 9:16 Social Reel (`social_reel`) | Pricing Cards (`pricing_card`) |
| :---: | :---: |
| ![Social Reel](docs/social_reel.png) | ![Pricing Cards](docs/pricing_card.png) |

## New Pro Modules & Tooling

- **Declarative `.dtm` DSL & Dynamic Props (`tools/dtm_compile.py`)**: author JSON compositions (`examples/hello.dtm`, `examples/promo.dtm`) and override `--set title=...`, `--set accent=#...`, `--width`, `--height`, `--fps` at compile time.
- **Color Grading & Overlay Pipeline (`src/grade.dt`, `tools/overlay.py`, `examples/sample.srt`)**: pure-Dit grading (`brightness`, `contrast`, `grayscale`, `warm`, `cool`, `cinema`, `chroma_key`) plus CLI overlays for SRT subtitles, badges, and lower thirds on existing MP4 footage.
- **44.1 kHz HQ Audio & SFX (`src/audio_hq.dt`, `src/sfx.dt`)**: pure-Dit **44.1 kHz 16-bit PCM WAV** synth (`17.7 KB` binary) with `C–Am–F–G` pad, 120 BPM kick, off-beat hi-hat, whoosh, pop SFX, and `beat_pulse` visual sync.
- **Camera, Physics & UI Blocks (`src/camera.dt`, `src/blocks.dt`)**: pan, zoom, shake, quadratic Bézier, cubic-damped spring (`spring_01`), parallax, pill badge, glowing rounded card border, ticker, split panel, and centering helper.
- **Live Preview Studio (`tools/studio.py`)**: zero-dependency dark-mode HTTP preview server with HTTP `Range` scrubbing, `-1f`/`+1f` frame step, speed control, composition switcher, and auto-reload banner.
- **Visual Regression Diff (`tools/diff.py`)**: deterministic `ffprobe` + `ffmpeg` PSNR/SSIM video comparison with `--json` output.
- **AI Agent Skill (`skills/ditmotion/SKILL.md`)**: quickstart reference for coding agents authoring and verifying `ditmotion` videos.
- **Zero-Python Pure-Dit Tooling (`tools/*.dt`)**:
  - `tools/studio.dt` (`./ditmotion studio-dit`) — **17 KB** native ARM64 HTTP/1.1 preview server (`http://127.0.0.1:8765`).
  - `tools/diff.dt` (`./ditmotion diff-dit`) — **16 KB** FNV-1a deterministic stream checksum & byte counter.
  - `tools/grade_cli.dt` (`./ditmotion grade-dit <in.mp4> <out.mp4>`) — **18 KB** streaming PPM `P6` cinematic color-grading filter.

## Features

- **Pure-Dit audio synthesizer (`src/audio.dt`)**: generates a 5.0s 16-bit mono PCM WAV soundtrack with harmonic chords and envelopes (`17 KB` binary, zero external audio libraries).
- **Pure fixed-point math (`src/math.dt`)**: `min`, `max`, `abs`, `clamp`, `lerp`, `inv_lerp`, `dist_sq`, Euclidean `rem`, plus integer `sin_wave` & `cos_wave` (`-1000..1000`).
- **10 easing curves (`src/easing.dt`)**: `linear`, `in_quad`, `out_quad`, `in_out_quad`, `in_cubic`, `out_cubic`, `smoothstep`, `out_back` (spring overshoot), and `out_bounce`.
- **Color & bloom system (`src/color.dt`)**: packed `0xRRGGBB`, alpha blending (`blend_rgb`), additive glow/bloom (`add_rgb`), brightness scaling (`scale_rgb`), HSV color wheel (`hue_rgb`), and curated dark UI `palette`.
- **2D shapes (`src/shapes.dt`)**: rectangles, rounded cards (`rrect_hit`), circles, rings, radial `soft_glow`, architectural dot grids, cinematic `vignette_mul`, and diagonal `wipe_mask`.
- **Post-FX & transitions (`src/fx.dt`)**: CRT `scanlines`, deterministic `film_grain`, `checker_bg`, parallax `starfield_hit`, `stripe_diag`, circular `iris_mask`, `diamond_hit`, and horizontal `blinds_mask`.
- **Full 5×5 bitmap font (`src/font.dt`)**: 45 built-in glyphs (`A–Z`, `0–9`, `- + . : / ! % ( )`).
- **10 ready-to-render compositions**: `motion`, `minimal`, `lower_third`, `bar_chart`, `countdown`, `particles`, `audio_wave`, `starfield`, `terminal`, and `transitions`.
- **Export options**: standard MP4, **HD 1280×720 (`--hd`)**, optimized palette-gen **GIF (`--gif`)**, **muxed pure-Dit soundtrack (`--audio`)**, and **5×2 contact sheet** previews.

## ditmotion vs HyperFrames

| | HyperFrames | ditmotion |
|---|---|---|
| Authoring language | HTML / CSS / JS (TypeScript) | Pure [Dit](https://github.com/ditlang/Dit) (`.dt`) |
| Runtime | Node.js + Headless Chromium | Standalone native binary (**~17–22 KB**) |
| Frame & audio math | Browser layout / JS floats | Fixed-point integers (bit-exact) |
| Typography | Web fonts / DOM | Built-in 45-glyph pure-Dit 5×5 bitmap font |
| Audio synthesis | External assets / Web Audio | Built-in pure-Dit RIFF/WAVE PCM synth (`src/audio.dt`) |
| Output | MP4 via Chromium capture + FFmpeg | MP4 / HD / GIF / AAC audio via direct pipe + FFmpeg |
| Type & effect checking | TypeScript | Built-in `dit check` (`@i`, `@n` effects) |

## Quickstart

```sh
./ditmotion list                                            # List all 10 compositions + audio synth
./ditmotion check                                           # Type & effect check all 15 .dt files
./ditmotion test                                            # Run 59/59 deterministic assertions
./ditmotion audio build/soundtrack.wav                      # Synthesize 5.0s WAV soundtrack in pure Dit
./ditmotion render build/motion.mp4 motion                  # Render 5-scene showcase MP4
./ditmotion render build/motion_av.mp4 motion --audio       # Render MP4 with pure-Dit AAC soundtrack
./ditmotion render build/motion_hd.mp4 motion --hd --audio  # Render 1280×720 HD MP4 + audio
./ditmotion render build/motion.gif motion --gif            # Render optimized animated GIF
./ditmotion render-all                                      # Render all 10 compositions
./ditmotion preview build/motion.mp4                        # Extract keyframes + 5×2 contact sheet
./ditmotion bench                                           # Print binary size and render timing
```

## License

MIT — see [LICENSE](LICENSE).
