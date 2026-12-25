"""Represent normal and muzzle-flash views by one colored set of outlines."""
from collections import defaultdict
from dataclasses import dataclass
import zlib

import numpy as np

from planes import CLEAR
from poses import region


def pair_colors(dark, bright, dark_mask, bright_mask):
    """Pack both palette indices into each label, ignoring covered pixels."""
    a, b = dark.astype(np.uint32), bright.astype(np.uint32)
    visible = ~(dark_mask | bright_mask)
    counts = np.bincount((256 * a + b)[visible], minlength=65536).reshape(256, 256)
    # When one pistol pose covers a pixel, its hidden color can take the most
    # common value paired with the other pose. Never approximate a visible pixel.
    a[dark_mask] = counts.argmax(axis=0)[b[dark_mask]]
    b[bright_mask] = counts.argmax(axis=1)[a[bright_mask]]
    labels = a * 256 + b
    labels[dark_mask & bright_mask] = counts.argmax()
    return labels


@dataclass
class Plan:
    # Each entry is (outline bytes, normal index, flash index). A missing
    # index means this outline only appears in the other light level.
    records: list

    @property
    def glyphs(self):
        return len(self.records) + 2

    @property
    def layers(self):
        return sum((a is not None) + (b is not None) for _, a, b in self.records)

    def paint(self, art):
        stacks = [[], []]
        for data, a, b in self.records:
            name = art.add(data)
            if a is not None:
                stacks[0].append((name, art.room_offset + a))
            if b is not None:
                stacks[1].append((name, art.room_offset + b))
        return [art.component(stack) if stack else None for stack in stacks]


def plan(encode, labels, minimum, backdrop=None):
    records = []
    visible = True if backdrop is None else labels != backdrop
    if minimum:
        counts = np.bincount(labels[visible].ravel(), minlength=65536)
        shared = counts[labels] >= minimum
        # A single opaque rectangle covers the most frequent color pair.
        if backdrop is None:
            base = int(counts.argmax())
            fill = next(encode(np.zeros_like(labels)))[1]
            records.append((fill, base >> 8, base & 255))
        else:
            base = backdrop
        a, b = labels >> 8, labels & 255
        dark = np.where(~shared & (a != (base >> 8)), a, CLEAR)
        bright = np.where(~shared & (b != (base & 255)), b, CLEAR)
        records.extend((data, c, None) for c, data in encode(dark, opaque=False))
        records.extend((data, None, c) for c, data in encode(bright, opaque=False))
        labels = np.where(shared & (labels != base), labels, CLEAR)
    elif backdrop is not None:
        labels = np.where(visible, labels, CLEAR)
    records.extend((data, key >> 8, key & 255)
                   for key, data in encode(labels, opaque=not minimum and backdrop is None))
    return Plan(records)


def fit(art, pairs):
    # Budget after allocating the HUD, maps, weapon, state and control glyphs.
    glyph_limit = 65535 - len(art.raw)
    layer_limit = 65535 - sum(map(len, art.layers.values()))
    for minimum in (0, 64, 128, 192, 256, 384, 512, 1024, 65536):
        options = {key: plan(art.encode, labels, minimum) for key, labels in pairs.items()}
        if (sum(p.glyphs for p in options.values()) <= glyph_limit and
                sum(p.layers for p in options.values()) <= layer_limit):
            print('Minimum pixels per shared color pair', minimum, flush=True)
            return backgrounds(art, pairs, options, minimum, glyph_limit, layer_limit)
    raise ValueError('Split this area into smaller fonts to fit the artwork')


def common_image(images):
    """Most frequent pair at each screen coordinate, with stable ties."""
    samples = np.stack(images)
    result = samples[0].copy()
    best = np.zeros_like(result)
    for image in samples:
        votes = (samples == image).sum(axis=0)
        wins = votes > best
        result[wins] = image[wins]
        best[wins] = votes[wins]
    # Avoid a noisy shared image where few cameras agree.
    fill = np.bincount(result.ravel()).argmax()
    result[best < 3] = fill
    return result


def estimate(plans):
    # Fast compressed-size proxy for the outlines, plus record overhead.
    data = b''.join(raw for p in plans for raw, _, _ in p.records)
    return len(zlib.compress(data, level=1)) + sum(4*p.layers + 6*p.glyphs for p in plans)


def backgrounds(art, pairs, options, minimum, glyph_limit, layer_limit):
    groups = defaultdict(list)
    for key in pairs:
        groups[region(key), key[2]].append(key)
    remaining_glyphs = glyph_limit - sum(p.glyphs for p in options.values())
    remaining_layers = layer_limit - sum(p.layers for p in options.values())
    rooms = {}
    reused = 0
    for keys in groups.values():
        original = [options[key] for key in keys]
        common = common_image([pairs[key] for key in keys])
        base = plan(art.encode, common, minimum)
        patches = [plan(art.encode, pairs[key], minimum, common) for key in keys]
        candidate = [base, *patches]
        extra_glyphs = sum(p.glyphs for p in candidate) - sum(p.glyphs for p in original)
        extra_layers = sum(p.layers for p in candidate) - sum(p.layers for p in original)
        use = (extra_glyphs <= remaining_glyphs and extra_layers <= remaining_layers
               and estimate(candidate) < estimate(original))
        if use:
            remaining_glyphs -= extra_glyphs
            remaining_layers -= extra_layers
            reused += 1
        under = base.paint(art) if use else [None, None]
        for key, piece in zip(keys, patches if use else original, strict=True):
            for i, name in enumerate(piece.paint(art)):
                rooms[(*key, i)] = [n for n in (under[i], name) if n is not None]
    print(f'Shared backgrounds for {reused} of {len(groups)} area/direction groups.', flush=True)
    return rooms
