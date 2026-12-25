# Forge Atlas

[Play online](https://jaderdias.github.io/doom-ttf/) · [TrueType font](https://jaderdias.github.io/doom-ttf/ForgeAtlas.ttf) · [Web font](https://jaderdias.github.io/doom-ttf/ForgeAtlas.woff2)

A first-person dungeon crawler in a color font. Both ways to play work with JavaScript disabled.

![First-person view](Start.png)

## Type in the font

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

## Touch controls

Tap the scene to move or use the controls beneath it. **First shot** jumps in front of the first drone. Press **Fire** to destroy it. Browser Back undoes a change of position. Map is a separate checkbox. Touch and typing have independent progress.

![Foundry automap](Atlas.png)

## How it works

The compiler precomputes each view. In typing mode the OpenType rlig feature reads the previous state glyph and substitutes each command with the next state in a single forward pass. A second pass replaces earlier states with invisible zero-width glyphs. The text stays editable. The last visible output is either a scene or the map and its player marker. The previous limit of 96 successive lookups is gone.

The touch mode uses ordinary HTML fragment links generated from the same transition graph. Each destination displays a short command string in the game font. The CSS selects which room to show. The font draws both modes. The offline page embeds the WOFF2 font and disallows scripts.

## Build and test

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

GitHub Actions builds on pushes to main, pull requests and manual runs. Download **ForgeAtlas** from a successful [build](https://github.com/JaderDias/doom-ttf/actions/workflows/build.yml) for the offline viewer and both fonts. Only main deploys to Pages.

## Hangar · E1M1

[Check Hangar](https://github.com/JaderDias/doom-ttf/actions/workflows/hangar.yml) builds a separate, silent first-room demo. On changes to the demo or a manual run, Actions requests four byte ranges from a fixed revision of the shareware IWAD. The downloader requires HTTP 206 with the exact Content-Range and verifies each SHA-256 digest before invoking native code. These ranges exclude audio, executable files and the other eight maps. The runner deletes the temporary input, frames, viewer and fonts after testing. No Hangar files go to Pages, releases or workflow artifacts.

The build runs a headless version of [doomgeneric](https://github.com/ozkl/doomgeneric/tree/e257a09527062bfb986b6e5e0780839b6cbd5b71) at 320 × 200 with the status bar visible. Only the build uses the engine. There are 13 locations, eight directions and two pistol poses. The room is frozen. F toggles a muzzle flash, without simulating combat or persistent ammo. W and S step, A and D turn, X resets. M opens the full-screen automap. Tap M again or move to return to the 3D view. The touch viewer has an independent Automap toggle. The map shows the union of walls seen from the demo locations, with the player’s current heading and position. The 3D view has no corner minimap.

The starting frame is checked against the engine's normal game loop. The test then compares each frame to the shaped color font at 200 px using FreeType and RAQM. The reference is this source port, with the original palette. Browser antialiasing and fractional scaling can change the displayed result.

### Make a local copy

Use the Python dependencies above with Git, Make and GCC. From the repository root, put the shareware v1.9 archive outside the checkout and run the following commands. You can substitute a path to DOOM1.WAD or use the same verified download as CI by replacing the first argument to assets.py with `--download`.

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
