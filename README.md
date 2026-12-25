# Forge Atlas

A first-person dungeon crawler in a TrueType color font. Type `x` to play or `xm` to see the automap. The font uses OpenType ligature substitutions to turn a sequence of moves into a scene. The HTML viewer adds keyboard and touch controls.

![Foundry automap](Atlas.png)

![First-person view](Start.png)

## Play

[Download the offline game](https://github.com/JaderDias/doom-ttf/raw/refs/heads/main/ForgeAtlas.html) and open it in a browser. The viewer includes the font.

For a font tester, download [ForgeAtlas.woff2](https://github.com/JaderDias/doom-ttf/raw/refs/heads/main/ForgeAtlas.woff2). The [original TrueType font](https://github.com/JaderDias/doom-ttf/raw/refs/heads/main/ForgeAtlas.ttf.xz) is compressed with XZ. Extract it with `xz -dk ForgeAtlas.ttf.xz` or an archive utility before use.

The map opens first. Tap M to switch views. W and S step forward and back, A and D rotate a quarter turn, F fires in a straight line. The red drones block travel until destroyed. Defeat both and walk to the yellow ring in the north. Backspace undoes a command and R resets. The blue rings and stair stripes mark landmarks. They don't block travel. Flooring is decorative. The map always faces north.

For a font tester, start with lowercase x. Append up to 96 wasdf commands without spaces. Append m at the end for the corresponding map. Remove that m before adding more commands. Example: xwwm. Use a single text run with zero tracking, required ligatures and COLR v0 color support. The viewer maintains the trailing m automatically. The route file contains a winning string.

The layout is an adaptation of a top-down map for square grid movement. Corners are beveled on the automap. The 3D view uses grid collision and a local radar. The font stores a precomputed view and map for every reachable state, sharing color layers. The viewer only edits the text input.

## Build and test

Build with Python 3, fonttools, numpy, Pillow with RAQM and FreeType, and DejaVu Sans Mono Bold at its Debian path. Install dependencies with `python -m pip install -r requirements.txt`. Run `python build.py` then `python viewer.py`. Run python validate.py with system HarfBuzz to check all transitions, and python preview.py for rendered samples. level.py defines paths and room centers. chart.py draws the map and its markers. build.py contains the raycaster and compiles the font.
