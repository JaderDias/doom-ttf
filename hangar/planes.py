"""Accelerate lossless plane encoding for the many tiny color layers."""
import ctypes as ct
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np

CLEAR = 0xffffffff


class Encoder:
    def __init__(self):
        # Load our own freshly compiled helper, never a library from the IWAD.
        with tempfile.TemporaryDirectory() as work:
            binary = Path(work)/'rectangles.so'
            source = Path(__file__).with_name('rectangles.cpp')
            subprocess.run(['g++', '-std=c++17', '-O3', '-shared', '-fPIC',
                            source, '-o', binary], check=True)
            self.encode = ct.CDLL(str(binary.resolve())).encode
        self.encode.argtypes = [ct.c_void_p, *([ct.c_int] * 4), ct.c_void_p, ct.c_int]
        self.encode.restype = ct.c_int
        self.buffer = ct.create_string_buffer(8 * 1024 * 1024)

    def __call__(self, pixels, offset=0, opaque=True):
        image = np.ascontiguousarray(pixels, dtype=np.uint32)
        h, w = image.shape
        if opaque and np.any(image == CLEAR):
            raise ValueError('Transparent pixels need an overlay')
        n = self.encode(image.ctypes.data, h, w, offset, opaque, self.buffer, len(self.buffer))
        if n < 0:
            raise ValueError('Invalid image dimensions or outline buffer exhausted')
        data = self.buffer[:n]
        start = 0
        while start < n:
            color, length = struct.unpack_from('>II', data, start)
            start += 8
            yield color, data[start:start+length]
            start += length
