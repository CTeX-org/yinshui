"""Compare two emboldened fonts glyph by glyph, leaving out the glyphs that either of them got wrong.

usage: route_quality.py REGULAR.ttf FIRST.ttf SECOND.ttf AMOUNT FIRST.npz SECOND.npz

The npz files come from defects.py --save. Prints, for the glyphs both fonts got right (deviation from the
round-pen shape at most 5%): the deviation of each, the pixels in which the two differ (400 ppem, share of the
ink of FIRST), the number of points, and the number of very short segments (under 2 units between neighbouring
points of a contour)."""

import sys

import freetype
import numpy as np
from fontTools.ttLib import TTFont

PPEM = 400


def bitmap(face, index):
    face.load_glyph(index, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER)
    canvas = np.zeros((PPEM * 2, PPEM * 2), dtype=bool)
    b = face.glyph.bitmap
    if not b.rows or not b.width:
        return canvas
    pixels = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width] >= 128
    top, left = int(PPEM * 1.4) - face.glyph.bitmap_top, PPEM // 2 + face.glyph.bitmap_left
    y0, x0, y1, x1 = max(top, 0), max(left, 0), min(top + b.rows, PPEM * 2), min(left + b.width, PPEM * 2)
    if y1 > y0 and x1 > x0:
        canvas[y0:y1, x0:x1] = pixels[y0 - top : y1 - top, x0 - left : x1 - left]
    return canvas


def points_and_short(glyph):
    if glyph.numberOfContours <= 0:
        return 0, 0, 0
    coords, ends = np.array(glyph.coordinates, dtype=float), glyph.endPtsOfContours
    short, start = 0, 0
    for end in ends:
        contour = coords[start : end + 1]
        steps = np.hypot(*(np.roll(contour, -1, axis=0) - contour).T)
        short += int((steps < 2).sum())
        start = end + 1
    return len(coords), short, len(ends)


def main():
    regular, first, second = sys.argv[1:4]
    bad = set()
    devs = []
    for path in sys.argv[5:7]:
        data = np.load(path)["data"]
        devs.append({int(row[0]): row[1] + row[2] for row in data})
        bad |= {int(row[0]) for row in data if row[1] + row[2] > 0.05}
    fonts = [TTFont(p) for p in (regular, first, second)]
    faces = [freetype.Face(p) for p in (first, second)]
    for face in faces:
        face.set_pixel_sizes(0, PPEM)
    order = fonts[0].getGlyphOrder()
    differ, counts = [], []
    for index in sorted(set(devs[0]) - bad):
        name = order[index]
        if fonts[0]["glyf"][name].numberOfContours <= 0:
            continue
        a, b = bitmap(faces[0], index), bitmap(faces[1], index)
        if a.any():
            differ.append((a ^ b).sum() / a.sum())
        counts.append([points_and_short(f["glyf"][name]) for f in fonts])
    counts, differ = np.array(counts), np.array(differ)
    print(f"glyphs compared: {len(counts)} (left out as bad in either font: {len(bad)})")
    for label, d in zip(("first", "second"), devs):
        values = np.array([v for k, v in d.items() if k not in bad])
        print(
            f"  deviation from the round-pen shape, {label}: median {np.median(values):.2%}, 95th {np.percentile(values, 95):.2%}"
        )
    print(
        f"  pixels in which the two differ: median {np.median(differ):.2%}, 95th {np.percentile(differ, 95):.2%}, max {differ.max():.2%}"
    )
    for column, what in enumerate(("points", "segments shorter than 2 units", "contours")):
        totals = counts[:, :, column].sum(axis=0)
        print(f"  {what}: regular {totals[0]}, first {totals[1]}, second {totals[2]}")


main()
