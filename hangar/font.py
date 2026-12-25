"""Lossless indexed frame to COLR v0 compiler for the Hangar demo."""
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, woff2, newTable
from fontTools.ttLib.tables.ttProgram import Program

from poses import KEYS, PATHS, NAMES, move
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shaping import compile_game


def rectangles(pixels, y_offset):
    # Collect horizontal spans by palette index. Merge identical spans on
    # consecutive lines to cut the number of simple glyph contours.
    parts = defaultdict(list)
    previous = {}
    for y, row in enumerate(pixels, y_offset):
        current = {}
        x = 0
        for end in (np.flatnonzero(row[:-1] != row[1:])+1).tolist()+[320]:
            color = int(row[x])
            key = color, x, end
            rect = previous.get(key)
            if rect is None:
                rect = [x, y, end, y+1]
                parts[color].append(rect)
            else:
                rect[3] += 1
            current[key] = rect
            x = end
        previous = current
    # One opaque base coat also prevents transparent seams at fractional zoom.
    background = max(parts, key=lambda color: len(parts[color]))
    del parts[background]
    yield background, [(0, y_offset, 320, y_offset+len(pixels))]
    yield from sorted(parts.items())


def outline(rects):
    pen = TTGlyphPen(None)
    for x, y, right, bottom in rects:
        x, right, y, bottom = 8*x, 8*right, 1600-8*y, 1600-8*bottom
        pen.moveTo((x, bottom))
        pen.lineTo((x, y))
        pen.lineTo((right, y))
        pen.lineTo((right, bottom))
        pen.closePath()
    return pen.glyph()


def build(out):
    frames, maps = np.fromfile(out/'frames.bin', np.uint8).reshape(2, len(PATHS), 200, 320)
    palette = np.fromfile(out/'palette.rgb', np.uint8).reshape(256, 3)
    glyphs = {name: outline([]) for name in ['.notdef', 'silent', 'm', 'resume', *KEYS]}
    layers = {}
    # Give each base glyph a full bounding box, including in browser text fields.
    for name in NAMES.values():
        glyphs[name] = outline([(0, 0, 320, 200)])

    def encode(pixels, offset):
        result = []
        for color, rects in rectangles(pixels, offset):
            for start in range(0, len(rects), 12000):
                name = 'p'+str(len(glyphs))
                glyphs[name] = outline(rects[start:start+12000])
                result.append((name, color))
        return result

    bars = {}
    for i, (name, frame) in enumerate(zip(NAMES.values(), frames)):
        key = frame[168:].tobytes()
        if key not in bars:
            bars[key] = encode(frame[168:], 168)
        layers[name] = encode(frame[:168], 0) + bars[key]
        if i % 40 == 0:
            print('Encoded pose', i, flush=True)
    # Split the automap and HUD to reuse each status bar across many
    # directions and keep the COLR v0 layer index below 65536.
    cached_maps, cached_huds, overlays = {}, {}, {}
    for i, (pose, atlas) in enumerate(zip(PATHS, maps)):
        glyphs['v'+str(i)] = outline([])
        top, bottom = atlas[:168].tobytes(), atlas[168:].tobytes()
        if top not in cached_maps:
            name = 'map'+str(i)
            cached_maps[top] = name
            glyphs[name] = outline([(0, 0, 320, 168)])
            layers[name] = encode(atlas[:168], 0)
        if bottom not in cached_huds:
            name = 'hud'+str(i)
            cached_huds[bottom] = name
            glyphs[name] = outline([(0, 168, 320, 200)])
            if bottom not in bars:
                bars[bottom] = encode(atlas[168:], 168)
            layers[name] = bars[bottom]
        overlays[pose] = [cached_maps[top], cached_huds[bottom]]
    assert len(glyphs) < 65536 and sum(map(len, layers.values())) < 65536
    fb = FontBuilder(1600, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap({ord(ch): 'g0' if k == 'x' else k
                          for k in KEYS+'mx' for ch in (k, k.upper())})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (0 if n in [*KEYS, 'silent', 'm', 'resume'] or n.startswith('map') else 2560,
                                   getattr(g, 'xMin', 0)) for n, g in glyphs.items()})
    fb.setupHorizontalHeader(ascent=1600, descent=0)
    fb.setupNameTable(dict(familyName='Hangar', styleName='Regular',
                           psName='Hangar-Regular', fullName='Hangar Regular'))
    fb.setupOS2(sTypoAscender=1600, sTypoDescender=0, usWinAscent=1600, usWinDescent=0)
    fb.setupPost(keepGlyphNames=False)
    font = fb.font
    font['COLR'] = buildCOLR(layers, version=0, glyphMap=font.getReverseGlyphMap())
    font['CPAL'] = buildCPAL([[tuple(c/255 for c in rgb)+(1.,) for rgb in palette.tolist()]])
    compile_game(font, list(PATHS), NAMES, move, KEYS, map_layers=overlays)
    # A native no-op program prevents FreeType from auto-hinting thousands
    # of one-pixel contours independently, which otherwise shifts some by a row.
    for tag in ('fpgm', 'prep'):
        table = font[tag] = newTable(tag)
        table.program = Program()
        table.program.fromAssembly(['PUSHB[ ] 0', 'POP[ ]'])
    font['maxp'].maxStackElements = 1
    font.save(out/'Hangar.ttf')
    print(f'Saved {len(layers)} views, {len(glyphs)} glyphs.', flush=True)


def compress(out):
    with TTFont(out/'Hangar.ttf', lazy=True, recalcTimestamp=False) as font:
        font.flavor = 'woff2'
        font.flavorData = woff2.WOFF2FlavorData(transformedTables=set())
        font.save(out/'Hangar.woff2')


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    build(folder)
    compress(folder)
