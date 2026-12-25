# Doom in a Font

**[Play Doom in a Font](https://jaderdias.github.io/doom-ttf/)**

Explore the starting room of DOOM’s first level in an OpenType color font. The page opens directly in touch mode and works with JavaScript disabled.

Tap the scene to walk forward. Use **Left** and **Right** to turn in 45° steps. **Automap** shows the walls visible from the 13 available positions, with an arrow marking your location and direction. Dimmed controls mark the edge of the demo.

For keyboard play, select **Type in the font**, tap the scene and type `wwaf` to walk two steps, turn left and see the pistol flash. Touch and typing keep separate positions.

| Key | Action |
| --- | --- |
| W / S | Walk forward / backward |
| A / D | Turn left / right |
| F | Toggle the muzzle flash |
| M | Show the automap. Type M again or move to return. |
| X | Reset |
| Backspace | Undo the last command |

The demo freezes the room at one moment. It has 208 first-person views across 13 positions, eight directions and two pistol poses. It does not simulate enemies or track ammunition.

## How it works

The [build workflow](https://github.com/JaderDias/doom-ttf/actions/workflows/hangar.yml) requests four byte ranges from a fixed revision of the shareware IWAD. The downloader checks the response ranges and SHA-256 digests. It skips audio, executables and the remaining levels.

A headless build of [doomgeneric](https://github.com/ozkl/doomgeneric/tree/e257a09527062bfb986b6e5e0780839b6cbd5b71) renders the 320 × 200 scenes and automaps with the original palette and status bar. The compiler encodes them as color glyphs. OpenType substitution rules process typed commands. Touch controls use ordinary links to display command strings in the same font.

Each build compares all scenes and maps with the engine frames at native size, then tests touch and typing with scripts disabled. Browser scaling and antialiasing can affect the displayed pixels.

Only main publishes to Pages. The site contains a single HTML file with the web font embedded. The WAD, intermediate frames and engine stay out of Pages and Git. After deployment, Actions checks the public page against the tested file and plays it in mobile Chrome emulation.

## Build locally

Use Python 3.12, Git, Make, GCC and `python -m pip install -r requirements.txt`. From the repository root, run the commands below with your shareware v1.9 archive outside the checkout. You can also pass a path to DOOM1.WAD or use `--download` in place of `../doom95.zip` for the same verified download as CI.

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

Open hangar-out/Hangar.html locally for touch or keyboard controls. It embeds the web font and runs without JavaScript or a network connection. The same directory contains Hangar.ttf and Hangar.woff2. To run the browser checks, install Playwright and Chrome and run `python hangar/mobile.py hangar-out`.

## Previous demo

<details>
<summary>Forge Atlas · build, downloads and controls</summary>

A first-person dungeon crawler in a color font. Both ways to play work with JavaScript disabled.

![First-person view](Start.png)

### Type in the font

Select **Type in the font**, tap the scene and type `wwa` to walk two steps and turn left. In another app, select Forge Atlas and type `xwwa`. Use a single line without spaces, zero tracking and a renderer with required ligatures and COLR v0 support.

| Key | Action |
| --- | --- |
| W / S | Step forward / backward |
| A / D | Turn left / right |
| F | Shoot down the corridor |
| M | Show the map. Type M again or move to return. |
| X | Start again |
| Backspace | Undo the last letter |

Clear both drones and enter the yellow exit in the north. Copy the underlying text to save a route. The font has no fixed move count. An editor can still break context by splitting the command string into separate shaping runs. Mixing styles, inserting spaces, or letting autocorrect change the text can interrupt play.

### Touch controls

Tap the scene to move or use the controls beneath it. **First shot** jumps in front of the first drone. Press **Fire** to destroy it. Browser Back undoes a change of position. Map is a separate checkbox. Touch and typing have independent progress.

![Foundry automap](Atlas.png)

### How it works

The compiler precomputes each view. In typing mode the OpenType rlig feature reads the previous state glyph and substitutes each command with the next state in a single forward pass. A second pass replaces earlier states with invisible zero-width glyphs. The text stays editable. The last visible output is either a scene or the map and its player marker. The previous limit of 96 successive lookups is gone.

The touch mode uses ordinary HTML fragment links generated from the same transition graph. Each destination displays a short command string in the game font. The CSS selects which room to show. The font draws both modes. The offline page embeds the WOFF2 font and disallows scripts.

### Build and test

On Ubuntu with Python 3.12:

```sh
sudo apt-get update
sudo apt-get install -y fonts-dejavu-core libharfbuzz0b
python -m pip install -r requirements.txt
python build.py
python validate.py
python viewer.py
```

Open ForgeAtlas.html locally. The build also writes the shortest winning input to route. To test both modes with Chrome installed, run `python -m pip install playwright` and `python mobile_test.py`.

The level lives in level.py, the transition graph in game.py, the map in chart.py, the scene renderer in build.py and the OpenType rules in shaping.py. Run `python preview.py` to render screenshots.

GitHub Actions builds on pushes to main, pull requests and manual runs. Download **ForgeAtlas** from a successful [build](https://github.com/JaderDias/doom-ttf/actions/workflows/build.yml) for the offline viewer and both fonts. This workflow does not publish to Pages.

</details>
