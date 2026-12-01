"""Embolden some glyphs with Clipper instead of Skia, for the glyphs Skia gets wrong.

usage: clipper_bold.py REGULAR.ttf BOLD.ttf AMOUNT GID,GID,... OUT.ttf

Clipper offsets polygons with whole-number coordinates and does not fail on particular shapes. The curves of the
regular glyph are first cut into straight pieces (at most 0.05 units off), and the result consists of straight
pieces only (round joins at most 0.1 units off), so it has several times as many points as a Skia outline: fine for
a few dozen glyphs, too much for a whole font. The listed glyphs replace those of BOLD."""

import math
import sys

import pyclipper
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

SCALE = 256  # Clipper units per font unit
FLATNESS, ARC = 0.05, 0.1


class FlattenPen(BasePen):
    def __init__(self, glyph_set):
        super().__init__(glyph_set)
        self.contours = []

    def _moveTo(self, pt):
        self.contours.append([pt])

    def _lineTo(self, pt):
        self.contours[-1].append(pt)

    def _qCurveToOne(self, control, end):
        start = self.contours[-1][-1]
        bend = math.hypot(start[0] - 2 * control[0] + end[0], start[1] - 2 * control[1] + end[1])
        steps = max(1, math.ceil(math.sqrt(bend / (4 * FLATNESS))))
        for i in range(1, steps + 1):
            t = i / steps
            a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
            self.contours[-1].append(
                (a * start[0] + b * control[0] + c * end[0], a * start[1] + b * control[1] + c * end[1])
            )

    def _curveToOne(self, first, second, end):
        raise NotImplementedError("cubic curve in a TrueType glyph")


def embolden(glyph_set, name, amount):
    pen = FlattenPen(glyph_set)
    glyph_set[name].draw(pen)
    paths = [[(round(x * SCALE), round(y * SCALE)) for x, y in contour] for contour in pen.contours]
    clipper = pyclipper.Pyclipper()
    clipper.AddPaths(paths, pyclipper.PT_SUBJECT, True)
    filled = clipper.Execute(pyclipper.CT_UNION, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)
    offset = pyclipper.PyclipperOffset(2, ARC * SCALE)
    offset.AddPaths(filled, pyclipper.JT_ROUND, pyclipper.ET_CLOSEDPOLYGON)
    out = TTGlyphPen(None)
    for path in offset.Execute(amount / 2 * SCALE):
        points = []
        for x, y in path:
            point = (round(x / SCALE), round(y / SCALE))
            if not points or point != points[-1]:
                points.append(point)
        if len(points) > 1 and points[0] == points[-1]:
            points.pop()
        if len(points) < 3:
            continue
        # Clipper returns outer contours counter-clockwise; TrueType wants them clockwise.
        points.reverse()
        out.moveTo(points[0])
        for point in points[1:]:
            out.lineTo(point)
        out.closePath()
    return out.glyph()


def main():
    regular_path, bold_path, amount, gids, target = sys.argv[1:6]
    regular, bold = TTFont(regular_path), TTFont(bold_path)
    order, glyph_set = regular.getGlyphOrder(), regular.getGlyphSet()
    before = after = 0
    for gid in (int(g) for g in gids.split(",")):
        name = order[gid]
        before += len(bold["glyf"][name].coordinates)
        glyph = embolden(glyph_set, name, float(amount))
        glyph.recalcBounds(bold["glyf"])
        bold["glyf"][name] = glyph
        bold["hmtx"][name] = (regular["hmtx"][name][0], glyph.xMin)
        if "vmtx" in regular:
            height, top = regular["vmtx"][name]
            bold["vmtx"][name] = (height, top + regular["glyf"][name].yMax - glyph.yMax)
        after += len(glyph.coordinates)
    bold.save(target)
    print(f"{target.split('/')[-1]}: {len(gids.split(','))} glyphs from Clipper, {before} -> {after} points")


if __name__ == "__main__":
    main()
