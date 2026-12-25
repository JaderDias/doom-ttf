# Forge Atlas

A first-person dungeon crawler in a TrueType color font. Type `x` to play or `xm` to see the automap. The font uses OpenType ligature substitutions to turn a sequence of moves into a scene. The HTML viewer adds keyboard and touch controls.

![Foundry automap](Atlas.png)

![First-person view](Start.png)

## Play

[Play Forge Atlas](https://jaderdias.github.io/doom-ttf/) · [TrueType font](https://jaderdias.github.io/doom-ttf/ForgeAtlas.ttf) · [Web font](https://jaderdias.github.io/doom-ttf/ForgeAtlas.woff2)

Open [Build Forge Atlas](https://github.com/JaderDias/doom-ttf/actions/workflows/build.yml), select a successful run on `main`, and download **ForgeAtlas** under **Artifacts**. Sign in to GitHub to download the ZIP. Extract it and open `ForgeAtlas.html` in a browser. The viewer includes the font and works offline.

The same ZIP includes `ForgeAtlas.ttf` and `ForgeAtlas.woff2` for font testers.

Tap **Play** to step forward, then tap the scene or **Forward** to keep walking. On a keyboard use the arrow keys or WASD. Tap Show first shot to restart with a guided opening, then take over with any control. Tap M to switch views. W and S step forward and back, A and D rotate a quarter turn, F fires in a straight line. The red drones block travel until destroyed. Defeat both and walk to the yellow ring in the north. Backspace undoes a command and R resets. The blue rings and stair stripes mark landmarks. They don't block travel. Flooring is decorative. The map always faces north.

For a font tester, start with lowercase x. Append up to 96 wasdf commands without spaces. Append m at the end for the corresponding map. Remove that m before adding more commands. Example: xwwm. Use a single text run with zero tracking, required ligatures and COLR v0 color support. The viewer maintains the trailing m automatically. The route file contains a winning string.

The layout is an adaptation of a top-down map for square grid movement. Corners are beveled on the automap. The 3D view uses grid collision and a local radar. The font stores a precomputed view and map for every reachable state, sharing color layers. The viewer only edits the text input.

## Build and test

GitHub Actions builds on pushes to main, pull requests and manual runs. The job checks the game transitions with HarfBuzz and verifies the embedded web font before uploading the ZIP. Only main deploys the verified viewer and fonts to GitHub Pages. Generated fonts, the viewer and the winning route stay out of version control.

To reproduce the build on Ubuntu with Python 3.12, run the following from the repository root.

```sh
sudo apt-get update
sudo apt-get install -y fonts-dejavu-core libharfbuzz0b
python -m pip install -r requirements.txt
python build.py
python validate.py
python viewer.py
```

The build also generates `route`, the winning input string. Run `python preview.py` to refresh screenshots. The level is in `level.py`, the automap in `chart.py`, and the raycaster and font compiler in `build.py`.
