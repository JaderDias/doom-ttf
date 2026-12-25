"""Represent normal and muzzle-flash views by one colored set of outlines."""
from dataclasses import dataclass

import numpy as np

from planes import CLEAR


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
                stacks[0].append((name, a))
            if b is not None:
                stacks[1].append((name, b))
        return [art.component(stack) for stack in stacks]


def plan(encode, labels, minimum):
    records = []
    if minimum:
        counts = np.bincount(labels.ravel(), minlength=65536)
        shared = counts[labels] >= minimum
        # A single opaque rectangle covers the most frequent color pair.
        base = int(counts.argmax())
        fill = next(encode(np.zeros_like(labels)))[1]
        records.append((fill, base >> 8, base & 255))
        a, b = labels >> 8, labels & 255
        dark = np.where(~shared & (a != (base >> 8)), a, CLEAR)
        bright = np.where(~shared & (b != (base & 255)), b, CLEAR)
        records.extend((data, c, None) for c, data in encode(dark, opaque=False))
        records.extend((data, None, c) for c, data in encode(bright, opaque=False))
        labels = np.where(shared & (labels != base), labels, CLEAR)
    records.extend((data, key >> 8, key & 255)
                   for key, data in encode(labels, opaque=not minimum))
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
            return {(*key, i): [name] for key, p in options.items()
                    for i, name in enumerate(p.paint(art))}
    raise ValueError('Split this area into smaller fonts to fit the artwork')
