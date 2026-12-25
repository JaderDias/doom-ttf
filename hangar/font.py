"""Compile full-color and reduced-color COLR v0 fonts from engine frames."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import struct
import sys

import numpy as np
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont, woff2, newTable
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables.ttProgram import Program

from colors import font_name, room_palette
from lighting import pair_colors, fit
from planes import CLEAR, Encoder
from perspective import reuse_projections
from poses import FONTS, KEYS, PATHS, NAMES, includes, move
from shaping import compile_game


class Artwork:
    """The last glyph in a stack advances the pen by one screen width."""
    def __init__(self, encoder, room_offset):
        self.room_offset = room_offset
        self.encode = encoder
        self.bounds = next(encoder(np.zeros((200, 320), np.uint8)))[1]
        self.raw = dict.fromkeys(['.notdef', 'silent', 'm', 'resume', *KEYS], b'')
        self.zero_width = set(self.raw) - {'.notdef'}
        self.raw.update(dict.fromkeys(NAMES.values(), self.bounds))
        self.raw.update({'v'+str(i): b'' for i in range(len(PATHS))})
        self.layers = {}
        self.cache = {}
        self.outlines = {}

    def add(self, data):
        if data in self.outlines:
            return self.outlines[data]
        name = 'p'+str(len(self.raw))
        self.outlines[data] = name
        self.raw[name] = data
        return name

    def plane(self, pixels, offset=0, opaque=True):
        return [(self.add(data), color) for color, data in self.encode(pixels, offset, opaque)]

    def component(self, records, advance=False):
        if not records:
            raise ValueError('Empty color layer list')
        name = 'part'+str(len(self.layers))
        self.raw[name] = self.bounds
        self.layers[name] = records
        if not advance:
            self.zero_width.add(name)
        return name

    def shared(self, pixels, *, offset=0, opaque=True, advance=False):
        key = (offset, opaque, advance, pixels.shape, pixels.tobytes())
        if key not in self.cache:
            self.cache[key] = self.component(self.plane(pixels, offset, opaque), advance)
        return self.cache[key]

    def hud(self, frame):
        return self.shared(frame[168:], offset=168, advance=True)


def scenes(art, frames, masks, family, room_pixels):
    index = {pose: i for i, pose in enumerate(PATHS) if includes(family, pose)}
    pairs, overlays = {}, {}
    for pose, i in index.items():
        if pose[-1]:
            continue
        fired = (*pose[:3], 1)
        j = index[fired]
        labels = pair_colors(room_pixels[i], room_pixels[j], masks[i], masks[j])
        pairs[pose[:3]] = labels
        for state, k in [(pose, i), (fired, j)]:
            view = frames[k, :168].astype(np.uint32)
            weapon = art.shared(np.where(masks[k], view, CLEAR), opaque=False)
            overlays[state] = [weapon, art.hud(frames[k])]
    rooms = fit(art, pairs)
    return {pose: rooms[pose] + overlays[pose] for pose in index}


def build(out, area, reduced):
    family = font_name(area, reduced)
    frames, maps = np.fromfile(out/'frames.bin', np.uint8).reshape(2, len(PATHS), 200, 320)
    masks = np.fromfile(out/'weapon.bin', np.bool_).reshape(len(PATHS), 168, 320)
    palette = np.fromfile(out/'palette.rgb', np.uint8).reshape(256, 3)
    room_pixels = frames[:, :168]
    if reduced:
        # Keep the first 256 CPAL entries untouched for the weapon, bars
        # and automap. Only scene layers use the second block of colors.
        remap, shades = room_palette(palette, frames, masks)
        room_pixels = remap[room_pixels]
        palette = np.vstack((palette, shades))
    art = Artwork(Encoder(), room_offset=256 if reduced else 0)
    overlays = {pose: [art.shared(frame[:168]), art.hud(frame)]
                for pose, frame in zip(PATHS, maps, strict=True) if includes(area, pose)}
    views = scenes(art, frames, masks, area, room_pixels)
    count = sum(map(len, art.layers.values()))
    print(f'{family} has {len(views)} views, {len(art.raw)} glyphs, {count} layer records.', flush=True)
    if max(len(art.raw), count) > 65535:
        raise ValueError('COLR v0 or TrueType size limit exceeded')
    fb = FontBuilder(1600, isTTF=True)
    fb.setupGlyphOrder(list(art.raw))
    fb.setupCharacterMap({ord(ch): 'g0' if k == 'x' else k
                          for k in KEYS+'mx' for ch in (k, k.upper())})
    fb.setupGlyf({n: Glyph(raw) for n, raw in art.raw.items()},
                 calcGlyphBounds=False, validateGlyphFormat=False)
    # The encoder writes the exact bounding box in each glyph header.
    fb.setupHorizontalMetrics({n: (0 if n in art.zero_width else 2560,
                                   struct.unpack_from('>h', raw, 2)[0] if raw else 0)
                               for n, raw in art.raw.items()})
    fb.setupHorizontalHeader(ascent=1600, descent=0, advanceWidthMax=2560,
                             xMaxExtent=2560, minRightSideBearing=-2560)
    fb.setupNameTable(dict(familyName=family, styleName='Regular',
                           psName=family+'-Regular', fullName=family+' Regular'))
    fb.setupOS2(sTypoAscender=1600, sTypoDescender=0, usWinAscent=1600, usWinDescent=0)
    fb.setupPost(keepGlyphNames=False)
    font = fb.font
    font.recalcBBoxes = False
    font['head'].xMax, font['head'].yMax = 2560, 1600
    font['maxp'].maxContours = max(struct.unpack_from('>h', raw)[0]
                                   for raw in art.raw.values() if raw)
    font['maxp'].maxPoints = 4 * font['maxp'].maxContours
    font['COLR'] = buildCOLR(art.layers, version=0, glyphMap=font.getReverseGlyphMap())
    font['CPAL'] = buildCPAL([[tuple(c/255 for c in rgb)+(1.,) for rgb in palette.tolist()]])
    compile_game(font, list(PATHS), NAMES, move, KEYS, map_layers=overlays, scene_layers=views)
    # Suppress auto-hinting that would otherwise move one-pixel contours.
    for tag in ('fpgm', 'prep'):
        table = font[tag] = newTable(tag)
        table.program = Program()
        table.program.fromAssembly(['PUSHB[ ] 0', 'POP[ ]'])
    font['maxp'].maxStackElements = 1
    font.save(out/(family+'.ttf'))
    # The unmodified font is also the control for this exact input. Both
    # candidates use the same timestamp and compression settings.
    font.recalcTimestamp = False
    if reuse_projections(font, art.raw, family):
        font.save(out/(family+'-projected.ttf'))
        return True
    return False


def compress(out, family):
    with TTFont(out/(family+'.ttf'), lazy=True, recalcTimestamp=False) as font:
        font.flavor = 'woff2'
        font.flavorData = woff2.WOFF2FlavorData(transformedTables=set())
        font.save(out/(family+'.woff2'))
    return (out/(family+'.woff2')).stat().st_size


def compile_face(folder, area, reduced):
    family = font_name(area, reduced)
    has_alternative = build(folder, area, reduced)
    plain = compress(folder, family)
    candidate = family+'-projected'
    if has_alternative:
        size = compress(folder, candidate)
        print(f'{family} WOFF2 comparison, plain {plain}, projected {size}.', flush=True)
        for suffix in ('.ttf', '.woff2'):
            trial = folder/(candidate+suffix)
            if size < plain:
                trial.replace(folder/(family+suffix))
            else:
                trial.unlink()
    print(family, 'WOFF2 bytes', (folder/(family+'.woff2')).stat().st_size, flush=True)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(compile_face, folder, family, reduced)
                for family in FONTS for reduced in (False, True)]
        for job in jobs:
            job.result()
