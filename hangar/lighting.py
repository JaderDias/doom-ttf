"""Represent normal and muzzle-flash views by one colored set of outlines."""
import numpy as np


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


def paint(art, labels):
    """Use each outline twice, painting it with the requested light level."""
    normal, flash = [], []
    for key, data in art.encode(labels):
        name = art.add(data)
        normal.append((name, key >> 8))
        flash.append((name, key & 255))
    return art.component(normal), art.component(flash)
