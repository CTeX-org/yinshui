"""Draw glyphs of the emboldened font over the regular ones and over what a round pen would give.

usage: glyphs.py REGULAR.ttf BOLD.ttf AMOUNT OUT.png ITEM...     ITEM is a character or gid:<number>

BOLD may be "pen": then the right-hand colours are not used and the picture shows the regular glyph in dark grey
and what a round pen AMOUNT wide adds in blue, which is what a PDF viewer paints for fake bold.

dark grey  the regular glyph
blue       what the emboldened glyph adds, where a round pen AMOUNT wide adds it too
orange     ink of the emboldened glyph beyond the round pen
red        ink of the round pen that the emboldened glyph lacks
"""

import sys

import freetype
import numpy as np
from PIL import Image
from scipy import ndimage

PPEM = 400
SIZE = 560
ORIGIN = (80, 420)  # x of the left edge of the em box, y of the baseline


def bitmap(face, index):
    face.load_glyph(index, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER)
    canvas = np.zeros((SIZE, SIZE), dtype=bool)
    b = face.glyph.bitmap
    if not b.rows or not b.width:
        return canvas
    pixels = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width] >= 128
    top, left = ORIGIN[1] - face.glyph.bitmap_top, ORIGIN[0] + face.glyph.bitmap_left
    y0, x0, y1, x1 = max(top, 0), max(left, 0), min(top + b.rows, SIZE), min(left + b.width, SIZE)
    canvas[y0:y1, x0:x1] = pixels[y0 - top : y1 - top, x0 - left : x1 - left]
    return canvas


def panel(regular, bold, index, disc):
    thin = bitmap(regular, index)
    pen = ndimage.binary_dilation(thin, structure=disc)
    thick = pen if bold is None else bitmap(bold, index)
    image = np.full((SIZE, SIZE, 3), 255, dtype=np.uint8)
    image[thick & pen] = (42, 120, 214)
    image[thick & ~pen] = (235, 104, 52)
    image[pen & ~thick] = (208, 59, 59)
    image[thin & thick] = (82, 81, 78)
    return image


def main():
    regular = freetype.Face(sys.argv[1])
    bold = None if sys.argv[2] == "pen" else freetype.Face(sys.argv[2])
    amount, out, items = float(sys.argv[3]), sys.argv[4], sys.argv[5:]
    regular.set_pixel_sizes(0, PPEM)
    if bold is not None:
        bold.set_pixel_sizes(0, PPEM)
    radius = amount / 2 / regular.units_per_EM * PPEM
    r = int(np.ceil(radius))
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    disc = xx * xx + yy * yy <= radius * radius
    panels = []
    for item in items:
        index = int(item[4:]) if item.startswith("gid:") else regular.get_char_index(ord(item))
        panels.append(panel(regular, bold, index, disc))
    Image.fromarray(np.concatenate(panels, axis=1)).save(out, optimize=True)
    print(out, len(panels), "glyphs")


if __name__ == "__main__":
    main()
