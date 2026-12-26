"""A small walkable patch inside the starting room, in 64-unit steps."""
from collections import deque
from pathlib import Path
import os
import subprocess

START = (0, 0, 0, 0)
LOCATIONS = {(x, y) for x in (-1, 0, 1) for y in range(8)} | {(-2, 2), (2, 2)}
VECTORS = ((0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1))
KEYS = 'wasdf'


def region(pose):
    """Group cameras on either side of the entrance to the main floor."""
    return 'Entrance' if pose[1] < 4 else 'Hall'


# Each palette needs one continuous typing face. Reduced color reuses it
# for touch, so only full color needs the smaller regional downloads.
REGIONS = sorted({region(place) for place in LOCATIONS})
FONTS = (('Hangar', False), ('Hangar', True), *((area, False) for area in REGIONS))


def includes(family, pose):
    return family == 'Hangar' or family == region(pose)


def move(pose, key):
    x, y, d, flash = pose
    if key == 'x':
        return START
    if key in 'ws':
        dx, dy = VECTORS[d]
        step = 1 if key == 'w' else -1
        target = x+step*dx, y+step*dy
        if target in LOCATIONS:
            x, y = target
    if key in 'ad':
        d = (d + (1 if key == 'd' else -1)) % 8
    return x, y, d, int(key == 'f' and not flash)


def routes():
    queue = deque([START])
    paths = {START: 'x'}
    while queue:
        current = queue.popleft()
        for key in KEYS:
            dest = move(current, key)
            if dest not in paths:
                paths[dest] = paths[current]+key
                queue.append(dest)
    return paths


PATHS = routes()
NAMES = {pose: 'g'+str(i) for i, pose in enumerate(PATHS)}


def capture(out):
    commands = ''.join('%d %d %d %d %d\n' % (*pose, show_map)
                       for show_map in (0, 1) for pose in PATHS)
    subprocess.run(['./capture', '-iwad', 'doom1.wad', '-nosound', '-warp',
                    '1', '1', '-skill', '3', '-config', 'config.cfg'],
                   cwd=out, env={**os.environ, 'HOME': str(out.resolve())},
                   check=True, text=True, input=commands, timeout=30)
    assert (out/'frames.bin').stat().st_size == 2*len(PATHS)*64000
    print(f'Captured {len(PATHS)} poses and their automaps across {len(LOCATIONS)} locations.')


if __name__ == '__main__':
    import sys
    capture(Path(sys.argv[1]))
