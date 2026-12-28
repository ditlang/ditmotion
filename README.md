# ditmotion

An ultra-compact, deterministic programmatic video engine written in **[Dit](https://github.com/ditlang/Dit)** — a systems-language alternative to [HyperFrames](https://github.com/heygen-com/hyperframes).

Instead of writing HTML/CSS/JS and driving headless Chromium + Node.js, **ditmotion** compiles your video composition straight to an **18 KB native binary** that evaluates every frame with pure fixed-point integer math and streams raw `P6` RGB frames directly into `ffmpeg` to produce MP4 video.

## Rendered Preview

Frames rendered directly by `build/ditmotion` (18 KB native binary, 320×180 @ 30fps, 90 frames in ~2.5s):

| Scene 1 — Launch Title (`f54`) | Scene 2 — Easing Race (`f55`) | Scene 3 — Pulsing Core (`f56`) |
| :---: | :---: | :---: |
| ![Scene 1: DITMOTION launch title](docs/scene1.png) | ![Scene 2: Easing curves comparison](docs/scene2.png) | ![Scene 3: Pulsing DIT core](docs/scene3.png) |

## ditmotion vs HyperFrames

| | HyperFrames | ditmotion |
|---|---|---|
| Authoring language | HTML / CSS / JS (TypeScript) | Pure [Dit](https://github.com/ditlang/Dit) (`.dt`) |
| Runtime | Node.js + Headless Chromium | Standalone native binary (**~18 KB**) |
| Frame math | Browser layout / JS floats | Fixed-point integers (`0..1000`, bit-exact) |
| Typography | Web fonts / DOM | Built-in pure-Dit 5×5 bitmap glyphs |
| Output | MP4 via Chromium capture + FFmpeg | MP4 via direct `P6` scanline pipe + FFmpeg |
| Type & effect checking | TypeScript | Built-in `dit check` (`@i`, `@n` effects) |

## Requirements

- [Dit](https://github.com/ditlang/Dit) compiler (`dit` on `PATH`, sibling `../Dit/dit`, or set `DIT=/path/to/dit`)
- `ffmpeg` and `ffprobe`

## Quickstart

```sh
./ditmotion check                     # Type & effect check all .dt modules
./ditmotion test                      # Run 27/27 pure-Dit unit assertions
./ditmotion render build/demo.mp4     # Compile 18 KB binary and render H.264 MP4
./ditmotion preview build/demo.mp4    # Extract keyframe PNG previews
./ditmotion bench                     # Print binary size and render timing
```

Render the minimal 2-second composition (`src/minimal.dt`):

```sh
./ditmotion render build/minimal.mp4 src/minimal.dt
```

## Project Layout

```text
ditmotion/
├── ditmotion           # CLI wrapper (check, test, build, render, preview, bench)
├── SPEC.md             # Composition & P6 streaming protocol spec
├── src/
│   ├── math.dt         # Pure math helpers (min, max, abs, clamp, lerp, dist_sq, rem)
│   ├── easing.dt       # Fixed-point easing curves (linear, quad, cubic, smoothstep)
│   ├── color.dt        # Packed 24-bit RGB utilities & alpha blending
│   ├── font.dt         # Pure-Dit 5×5 bitmap glyph renderer (A-Z subset, 0-9, symbols)
│   ├── motion.dt       # 3-scene launch composition (320×180 @ 30fps, 90 frames)
│   └── minimal.dt      # Minimal 2-second progress bar composition
├── tests/
│   └── core_test.dt    # 27 deterministic assertions over math, easing, color, font
└── docs/
    ├── scene1.png      # Extracted keyframe — Scene 1
    ├── scene2.png      # Extracted keyframe — Scene 2
    └── scene3.png      # Extracted keyframe — Scene 3
```

## How It Works

1. Every scene is a pure Dit function `(x, y, t) -> 0xRRGGBB` using zero floats and zero heap allocations per frame.
2. `f0` allocates a single 1 KB scanline buffer (`H#1024`) once and reuses it across every row of every frame.
3. Each row is blasted directly to `stdout` with a single `s #1 buf 960` syscall in standard PPM `P6` format.
4. `ffmpeg` encodes the stream directly to H.264 (`yuv420p`) MP4.

See [SPEC.md](SPEC.md) for the full function ID map and contract.

## License

MIT — see [LICENSE](LICENSE).
