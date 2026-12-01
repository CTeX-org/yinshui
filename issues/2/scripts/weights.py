"""How much heavier is each bold? Ink of the level 1 hanzi of GB 2312, relative to a regular font.

usage: weights.py LABEL=REGULAR.ttf:OTHER.ttf ...

Rasterises every hanzi at 200 ppem without hinting and prints the total ink of OTHER relative to REGULAR, and
the same for the median glyph."""

import sys

import freetype
import numpy as np

PPEM = 200
HANZI = []
for high in range(0xB0, 0xD8):
    for low in range(0xA1, 0xFF):
        try:
            HANZI.append(bytes([high, low]).decode("gb2312"))
        except UnicodeDecodeError:
            pass


def ink(path):
    face = freetype.Face(path)
    face.set_pixel_sizes(0, PPEM)
    values = []
    for char in HANZI:
        face.load_char(char, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER)
        values.append(sum(face.glyph.bitmap.buffer) / 255)
    return np.array(values)


for item in sys.argv[1:]:
    label, paths = item.split("=")
    regular, other = (ink(p) for p in paths.split(":"))
    ratio = other / regular
    print(f"{label:34s} total {other.sum() / regular.sum() * 100:6.1f}%   median glyph {np.median(ratio) * 100:6.1f}%")
