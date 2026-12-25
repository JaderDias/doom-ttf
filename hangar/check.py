"""Compare shaped text against every 320 x 200 engine framebuffer."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from poses import FONTS, PATHS, START, includes, move


def verify(out, family):
    frames, maps = np.fromfile(out/'frames.bin', np.uint8).reshape(2, len(PATHS), 200, 320)
    palette = np.fromfile(out/'palette.rgb', np.uint8).reshape(256, 3)
    font = ImageFont.truetype(out/(family+'.ttf'), 200, layout_engine=ImageFont.Layout.RAQM)

    def compare(route, reference):
        image = Image.new('RGB', (320, 200), '#ff00ff')
        assert font.getlength(route) == 320, route
        ImageDraw.Draw(image).text((0, 0), route, font=font, embedded_color=True)
        count = np.count_nonzero(np.any(np.asarray(image) != palette[reference], axis=2))
        if count:
            raise AssertionError(f'{route[:20]} changed {count} of 64000 pixels')
        return image

    checked = 0
    for (pose, route), frame, map_frame in zip(PATHS.items(), frames, maps, strict=True):
        if not includes(family, pose):
            continue
        checked += 2
        image = compare(route, frame)
        compare(route+'m', map_frame)
        if route == 'x' and family == 'Hangar':
            image.save(out/'Hangar.png')
    if family == 'Hangar':
        compare('x'+'ad'*5000+'W', frames[list(PATHS).index(move(START, 'w'))])
        compare('xwwfdx', frames[0])
        compare('xmm', frames[0])
        compare('xmw', frames[list(PATHS).index(move(START, 'w'))])
    assert checked > 0
    print(f'{family} matched {checked * 64000:,} pixels.', flush=True)
    with TTFont(out/(family+'.ttf'), lazy=True) as src, TTFont(out/(family+'.woff2'), lazy=True) as web:
        for table in ('GSUB', 'COLR', 'CPAL', 'glyf', 'cmap', 'hmtx'):
            assert src.getTableData(table) == web.getTableData(table), table


if __name__ == '__main__':
    for family in FONTS:
        verify(Path(sys.argv[1]), family)
