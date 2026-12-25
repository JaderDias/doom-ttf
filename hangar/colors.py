"""Palette options shared by the compiler, verifier and HTML generator."""
import numpy as np

MAX_ERROR = 8


def font_name(family, reduced):
    return family + ('Reduced' if reduced else '')


def room_palette(palette, frames, masks):
    """Merge similar room shades using one mapping across both regions."""
    pixels = frames[:, :168][~masks]
    counts = np.bincount(pixels, minlength=256)
    remaining = counts.copy()
    rgb = palette.astype(np.int16)
    remap = np.arange(256, dtype=np.uint8)
    colors = palette.copy()
    while remaining.any():
        seed = remaining.argmax()
        low = high = rgb[seed]
        group = []
        # A group admits a representative within eight levels of every
        # channel exactly when each channel's range is at most sixteen.
        while True:
            span = np.maximum(high, rgb) - np.minimum(low, rgb)
            eligible = (remaining > 0) & (span <= 2 * MAX_ERROR).all(axis=1)
            if not eligible.any():
                break
            index = (remaining * eligible).argmax()
            remaining[index] = 0
            group.append(index)
            low = np.minimum(low, rgb[index])
            high = np.maximum(high, rgb[index])
        center = np.average(rgb[group], axis=0, weights=counts[group]).round()
        colors[seed] = np.clip(center, high - MAX_ERROR, low + MAX_ERROR)
        remap[group] = seed
    return remap, colors
