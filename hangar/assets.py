"""Read verified E1M1 and art ranges from the shareware IWAD. No audio or EXEs."""
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from
import sys
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

SOURCE = ('https://raw.githubusercontent.com/Akbar30Bill/DOOM_wads/'
          '9b384dc68add3eb2f5eb7754654cafeeaea5103b/doom1.wad')
SIZE = 4196020
# Offsets are half-open. Do not fetch the demos, remaining levels or audio.
RANGES = (
    (0, 19468, '03a146f694a2ad1e08bca6a0e801b5bbd13cc0f2e6dc8323314810c6b68f8224'),
    (67500, 123220, '596ed24a3e2d2361b5967d79647589a30cedf812168258e2c03a1e416ed85f0e'),
    (915712, 927752, 'e7f01f73ed3973b2d6427361aec6290568bc773b03e435e9fb831484dedefcc8'),
    (1728520, SIZE, 'be91302277890d309ff66d99ca400cbb6f0a96c83b3e8f764d06ee6027dd81b1'),
)


def fetch(start, end):
    span = f'{start}-{end-1}'
    request = Request(SOURCE, headers={'Range': 'bytes=' + span,
                                       'Accept-Encoding': 'identity'})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as reply:
                if (reply.status != 206 or
                        reply.getheader('Content-Range') != f'bytes {span}/{SIZE}'):
                    raise ValueError(f'Expected an exact partial response for {span}')
                return reply.read(end-start+1)
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def read_local(path):
    if path.suffix.lower() == '.zip':
        with ZipFile(path) as archive:
            info = archive.getinfo('DOOM1.WAD')
            if info.file_size != SIZE:
                raise ValueError('Expected the v1.9 shareware IWAD')
            return archive.read(info)
    if path.stat().st_size != SIZE:
        raise ValueError('Expected the v1.9 shareware IWAD')
    return path.read_bytes()


def prepare(source, output):
    local = None if source == '--download' else read_local(Path(source))
    buf = bytearray(SIZE)
    for start, end, expected in RANGES:
        data = local[start:end] if local is not None else fetch(start, end)
        if len(data) != end-start or sha256(data).hexdigest() != expected:
            raise ValueError(f'Unexpected shareware data at {start}')
        buf[start:end] = data
    # Keep offsets intact, but omit all unused directory entries.
    _, count, offset = unpack_from('<4sII', buf)
    directory = bytearray()
    for i in range(count):
        entry = buf[offset+16*i:offset+16*i+16]
        pos, size, name = unpack_from('<II8s', entry)
        if i in (0, 1, 105, 106) or 6 <= i <= 16 or i >= 232:
            if not any(start <= pos <= pos+size <= end for start, end, _ in RANGES):
                raise ValueError(f'Unverified lump {name!r}')
            directory += entry
    buf[:12] = pack('<4sII', b'IWAD', len(directory)//16, offset)
    buf[offset:] = directory
    output.mkdir(parents=True, exist_ok=True)
    (output/'doom1.wad').write_bytes(buf)
    (output/'palette.rgb').write_bytes(buf[12:12+768])
    print('Verified all four SHA-256 digests and prepared the E1M1 renderer input.')


if __name__ == '__main__':
    prepare(sys.argv[1], Path(sys.argv[2]))
