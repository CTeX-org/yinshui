"""Where do two emboldened fonts differ: along the edges (thin slivers) or at corners (blobs)?

usage: route_corners.py REGULAR.ttf FIRST.ttf SECOND.ttf FIRST.npz SECOND.npz

The npz files come from defects.py --save; glyphs that either font got wrong are left out. 200 hanzi are picked at
random (fixed seed) and rasterised at 1000 ppem, one pixel per unit. A pixel of the difference counts as part of a
blob if it survives an erosion by a disc of radius 2, so that the difference is about 5 units thick there."""

import random
import sys

import freetype
import numpy as np
from fontTools.ttLib import TTFont
from scipy import ndimage

P = 1000
FLAGS = freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER
yy, xx = np.mgrid[-2:3, -2:3]
DISC = xx * xx + yy * yy <= 4


def render(face, char):
    face.load_char(char, FLAGS)
    b = face.glyph.bitmap
    canvas = np.zeros((int(P * 1.5), int(P * 1.3)), dtype=bool)
    px = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width] >= 128
    top, left = int(P * 1.1) - face.glyph.bitmap_top, int(P * 0.1) + face.glyph.bitmap_left
    canvas[top : top + b.rows, left : left + b.width] = px
    return canvas


def main():
    regular, first, second = sys.argv[1:4]
    font = TTFont(regular)
    cmap, order = font.getBestCmap(), font.getGlyphOrder()
    bad = set()
    for path in sys.argv[4:6]:
        bad |= {order[int(row[0])] for row in np.load(path)["data"] if row[1] + row[2] > 0.05}
    hanzi = [chr(code) for code, name in cmap.items() if 0x4E00 <= code <= 0x9FFF and name not in bad]
    random.seed(1)
    sample = random.sample(hanzi, 200)
    faces = [freetype.Face(first), freetype.Face(second)]
    for face in faces:
        face.set_pixel_sizes(0, P)
    ink = 0
    only, blobs = [0, 0], [0, 0]
    for character in sample:
        a, b = render(faces[0], character), render(faces[1], character)
        for side, mask in enumerate((a & ~b, b & ~a)):
            only[side] += mask.sum()
            blobs[side] += ndimage.label(ndimage.binary_erosion(mask, structure=DISC))[1]
        ink += a.sum()
    print(f"{len(sample)} hanzi")
    for side, path in enumerate((first, second)):
        print(f"  ink only in {path.split('/')[-1]}: {only[side] / ink:.2%} of the ink, {blobs[side]} blobs")


if __name__ == "__main__":
    main()
