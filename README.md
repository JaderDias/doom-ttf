# Doom in a Font

**[Play in full color](https://jaderdias.github.io/doom-ttf/)** · [Start in reduced color](https://jaderdias.github.io/doom-ttf/reduced.html)

Explore the starting room of DOOM’s first level in an OpenType color font. The page opens directly in touch mode and works with JavaScript disabled.

**Full color** is the default and has the smallest initial download. **Reduced color** loads all 26 positions in one font for both touch and typing. Its first download is larger, but walking into the Hall or switching to typing needs no further font downloads. Both modes use the same 320 × 200 scenes. Switching palettes preserves your position, automap and typed commands.

Tap the scene to walk forward. From the start, you can walk seven steps straight ahead. Use **Left** and **Right** to turn in 45° steps. **Automap** shows the walls visible from the 26 available positions, with an arrow marking your location and direction. Dimmed controls mark the edge of the demo.

For keyboard play, select **Type in the font**, tap the scene and type `wwaf` to walk two steps, turn left and see the pistol flash. Touch and typing keep separate positions.

| Key | Action |
| --- | --- |
| W / S | Walk forward / backward |
| A / D | Turn left / right |
| F | Toggle the muzzle flash |
| M | Show the automap. Type M again or move to return. |
| X | Reset |
| Backspace | Undo the last command |

The demo freezes the room at one moment. It has 416 first-person views across 26 positions, eight directions and two pistol poses. It does not simulate enemies or track ammunition.

## How it works

The [build workflow](https://github.com/JaderDias/doom-ttf/actions/workflows/hangar.yml) requests four byte ranges from a fixed revision of the shareware IWAD. The downloader checks the response ranges and SHA-256 digests. It skips audio, executables and the remaining levels.

A headless build of [doomgeneric](https://github.com/ozkl/doomgeneric/tree/e257a09527062bfb986b6e5e0780839b6cbd5b71) renders the 320 × 200 scenes and automaps with the original palette and status bar. The compiler draws the room, pistol and HUD as stacked color glyphs. It reuses identical pistol poses and status bars. It groups room pixels by their normal and muzzle-flash color pair so both lighting states can paint the same outlines with different colors. A small C++ helper encodes pixel runs into TrueType outlines at build time. OpenType substitution rules process typed commands. Touch controls use ordinary links to display command strings in the active regional font.

Full color preserves the engine palette. Reduced color groups similar room shades with at most eight levels of difference per RGB channel. Both retain the original pistol, status bar and automap colors. Each build checks both sets of frames at native size, then tests touch, typing and palette changes with scripts disabled. Browser scaling and antialiasing can affect the displayed pixels.

The compiler measures the glyph and color layer counts before committing a layout to the font. When sharing all color pairs would overflow a 16-bit count, it shares the most common pairs and paints rarer pixels independently for each lighting state. This changes storage only. Every pixel is still checked.

For each area and direction, the build also tries a common background and transparent corrections. It estimates the compressed cost of both choices, then reuses a background only when it looks smaller and still fits both font limits. Identical outline bytes share a glyph even across different colors.

The last optimization tries repeated projected shapes as TrueType composite glyphs. It checks each transformed point, compresses both versions and keeps the smaller WOFF2 independently for each font. Perspective and visibility are still determined by the engine at build time. The font handles exact translations and scale changes where possible.

Only main publishes to Pages. CSS and ordinary links load fonts on demand, with no scripts. In full color, each regional font contains the complete movement rules and its own area’s artwork. Walking four steps forward loads the Hall. Typing needs all positions in a single font so a command string can cross the boundary. Reduced color uses that same all-in-one layout for touch.

| Palette | Touch controls | Type in the font | Distinct files |
| --- | --- | --- | --- |
| Full color | Entrance (14 positions) and Hall (12) | Hangar (26) | 3 |
| Reduced color | HangarReduced (26) | HangarReduced (26) | 1 |

The WAD, intermediate frames and engine stay out of Pages and Git. After deployment, Actions checks the public page against the tested file and plays it in mobile Chrome emulation.

## Build locally

Use Python 3.12, Git, Make, GCC, G++ (C++17) and `python -m pip install -r requirements.txt`. From the repository root, run the commands below with your shareware v1.9 archive outside the checkout. You can also pass a path to DOOM1.WAD or use `--download` in place of `../doom95.zip` for the same verified download as CI.

```sh
git clone https://github.com/ozkl/doomgeneric.git engine
git -C engine checkout --detach e257a09527062bfb986b6e5e0780839b6cbd5b71
python hangar/assets.py ../doom95.zip hangar-out
bash hangar/engine.sh engine/doomgeneric hangar-out
python hangar/poses.py hangar-out
python hangar/font.py hangar-out
python hangar/check.py hangar-out
python hangar/viewer.py hangar-out
```

Open hangar-out/Hangar.html locally for touch or keyboard controls. It embeds both palettes and runs without JavaScript or a network connection. The same directory contains Hangar.ttf and Hangar.woff2. The site subdirectory contains index.html, reduced.html and four on-demand fonts. To test the same site locally in mobile emulation, install Playwright and Chrome and run `python hangar/mobile.py hangar-out`.
