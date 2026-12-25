#!/usr/bin/env bash
# Build in a scratch directory. Never modify the upstream checkout.
set -euo pipefail
src="$(realpath "$1")"
out="$(realpath "$2")"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cp "$src"/*.c "$src"/*.h "$src"/Makefile "$work/"
cp "$(dirname "$0")/capture.c" "$work/"
cd "$work"
# S_Start tries to resolve a music lump even when the sound backend is off.
sed -i 's/^    S_ChangeMusic(mnum, true);/    (void)mnum;/' s_sound.c
sed -i 's/doomgeneric_xlib.o/capture.o/' Makefile
make -s -j 4 CC=gcc LIBS=-lm CFLAGS="-O2 -fwrapv -fno-strict-aliasing -DNORMALUNIX -DLINUX -D_DEFAULT_SOURCE"
cp doomgeneric "$out/capture"
