"""Reuse exact projections of repeated shapes as single-level TrueType components.

The engine determines visibility and perspective at capture time. Here the
font handles the change in scale and position when the projected contours
are related by an exact transform. Leave foreshortening, clipping or pixel
rounding that cannot be represented this way in the original outlines.
"""
from collections import defaultdict
from dataclasses import dataclass
from struct import pack, unpack_from

import numpy as np
from fontTools.ttLib.tables._g_l_y_f import Glyph

ONE = 1 << 14  # TrueType F2Dot14


@dataclass(frozen=True)
class Projection:
    name: str
    x: int
    y: int
    unit_x: int
    unit_y: int


def axis(origin, unit, dest, step):
    """Solve dest = origin * scale + translation without rounding."""
    scale, residue = divmod(ONE * step, unit)
    if residue or not 0 < scale < 2 * ONE:
        return None
    scaled, residue = divmod(origin * scale, ONE)
    if residue:
        return None
    return scale, dest - scaled


def component(source, target, glyph_id, header):
    x = axis(source.x, source.unit_x, target.x, target.unit_x)
    y = axis(source.y, source.unit_y, target.y, target.unit_y)
    if x is None or y is None:
        return None
    sx, dx = x
    sy, dy = y
    # Signed word offsets in font units, applied after scaling.
    flags = 0x1003
    transform = b''
    if sx != ONE or sy != ONE:
        flags |= 0x0040  # WE_HAVE_AN_X_AND_Y_SCALE
        transform = pack('>hh', sx, sy)
    return pack('>h', -1) + header + pack('>HHhh', flags, glyph_id, dx, dy) + transform


def reuse_projections(font, raw, family):
    glyf = font['glyf']
    templates = defaultdict(list)
    refs = scaled = largest = 0
    for name, data in raw.items():
        if not data:
            continue
        count, x, y = unpack_from('>hhh', data)
        # Tiny fills compress cheaply, and large, noisy color masks almost
        # never have exact matches at a different camera position.
        if not 2 <= count <= 160:
            continue
        original = Glyph(data)
        original.expand(glyf)
        points = np.asarray(original.coordinates, dtype=np.int32)
        coords = points - (x, y)
        steps = np.gcd.reduce(coords)
        key = (coords // steps).astype(np.int16).tobytes()
        target = Projection(name, x, y, int(steps[0]), int(steps[1]))
        for source in templates[key]:
            projected = component(source, target, font.getGlyphID(source.name), data[2:10])
            if projected is None or len(projected) >= len(data):
                continue
            # A normalized key is only a candidate. Check the actual font
            # transform against every point before replacing the outline.
            glyph = Glyph(projected)
            glyph.expand(glyf)
            if not np.array_equal(points, glyph.getCoordinates(glyf)[0]):
                raise ValueError(f'Projection changed coordinates of {name}')
            glyf.glyphs[name] = Glyph(projected)
            largest = max(largest, count)
            refs += 1
            scaled += (source.unit_x, source.unit_y) != (target.unit_x, target.unit_y)
            break
        else:
            # Only original outlines can become sources. Never build chains.
            templates[key].append(target)
    if refs:
        maxp = font['maxp']
        maxp.maxComponentDepth = maxp.maxComponentElements = 1
        maxp.maxCompositeContours = largest
        maxp.maxCompositePoints = 4 * largest
    print(f'{family} reuses {refs} projected shapes, including {scaled} rescaled.', flush=True)
    return refs
