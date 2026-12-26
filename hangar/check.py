"""Check both palettes against every 320 x 200 engine framebuffer."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from colors import MAX_ERROR, font_name, room_palette
from poses import FONTS, PATHS, START, includes, move


def verify(out, area, reduced):
    family = font_name(area, reduced)
    frames, maps = np.fromfile(out/'frames.bin', np.uint8).reshape(2, len(PATHS), 200, 320)
    palette = np.fromfile(out/'palette.rgb', np.uint8).reshape(256, 3)
    font = ImageFont.truetype(out/(family+'.ttf'), 200, layout_engine=ImageFont.Layout.RAQM)
    if reduced:
        masks = np.fromfile(out/'weapon.bin', np.bool_).reshape(len(PATHS), 168, 320)
        remap, shades = room_palette(palette, frames, masks)
        delta = np.abs(shades[remap].astype(np.int16) - palette)
        assert 0 < delta.max() <= MAX_ERROR
        assert np.unique(remap).size < 256

    def compare(route, i, automap=False):
        image = Image.new('RGB', (320, 200), '#ff00ff')
        assert font.getlength(route) == 320, route
        ImageDraw.Draw(image).text((0, 0), route, font=font, embedded_color=True)
        reference = palette[maps[i] if automap else frames[i]]
        if reduced and not automap:
            room = ~masks[i]
            reference[:168][room] = shades[remap[frames[i, :168][room]]]
        count = np.count_nonzero(np.any(np.asarray(image) != reference, axis=2))
        if count:
            raise AssertionError(f'{family} {route[:20]} changed {count} of 64000 pixels')
        return image

    checked = 0
    for i, (pose, route) in enumerate(PATHS.items()):
        if not includes(area, pose):
            continue
        checked += 2
        image = compare(route, i)
        compare(route+'m', i, automap=True)
        if route == 'x' and area == 'Hangar':
            image.save(out/(family+'.png'))
    if area == 'Hangar':
        forward = list(PATHS).index(move(START, 'w'))
        compare('x'+'ad'*5000+'W', forward)
        compare('xwwfdx', 0)
        compare('xmm', 0)
        compare('xmw', forward)
    # The explainer shows raw typed prefixes without the touch panel's reset.
    pose = START
    for i, key in enumerate('wwaf', 1):
        pose = move(pose, key)
        if includes(area, pose):
            compare('wwaf'[:i], list(PATHS).index(pose))
    if includes(area, pose):
        flash = list(PATHS).index(pose)
        compare('wwafm', flash, automap=True)
        compare('wwafmm', flash)
    assert checked > 0
    print(f'{family} matched {checked * 64000:,} pixels.', flush=True)
    with TTFont(out/(family+'.ttf'), lazy=True) as src, TTFont(out/(family+'.woff2'), lazy=True) as web:
        for table in ('GSUB', 'COLR', 'CPAL', 'glyf', 'cmap', 'hmtx'):
            assert src.getTableData(table) == web.getTableData(table), table


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(verify, folder, area, reduced) for area, reduced in FONTS]
        for job in jobs:
            job.result()
