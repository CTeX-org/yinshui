"""Embolden some glyphs again with a different way of using Skia, for the glyphs the main way gets wrong.

usage: skia_retry.py REGULAR.ttf BOLD.ttf AMOUNT METHOD GID,GID,... OUT.ttf

BOLD comes from pathops_bold.py. The listed glyphs are emboldened again from REGULAR and replace those of BOLD.

METHOD is one of
  contours  stroke every contour on its own and merge the strokes one by one with the glyph
  scaled    as pathops_bold.py, but on the outline enlarged 16 times
  direct    as pathops_bold.py, but without simplifying the stroke before the union
A glyph for which Skia reports an error keeps the outline it has in BOLD and is reported."""

import sys

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

MAX_ERR = 0.5
SCALE = 16


def stroke(path, width):
    stroked = pathops.Path(path)
    stroked.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    stroked.convertConicsToQuads()
    return stroked


def embolden(glyph_set, name, amount, method):
    path = pathops.Path()
    if method == "scaled":
        glyph_set[name].draw(TransformPen(path.getPen(), (SCALE, 0, 0, SCALE, 0, 0)))
        merged = pathops.op(
            path,
            pathops.simplify(stroke(path, amount * SCALE), fix_winding=True),
            pathops.PathOp.UNION,
            fix_winding=True,
        )
        scale = 1 / SCALE
    else:
        glyph_set[name].draw(path.getPen())
        scale = 1
        if method == "direct":
            merged = pathops.op(path, stroke(path, amount), pathops.PathOp.UNION, fix_winding=True)
        else:
            merged = pathops.simplify(path, fix_winding=True)
            for contour in path.contours:
                single = pathops.Path()
                contour.draw(single.getPen())
                thick = pathops.simplify(stroke(single, amount), fix_winding=True)
                merged = pathops.op(merged, thick, pathops.PathOp.UNION, fix_winding=True)
    pen = TTGlyphPen(None)
    merged.draw(TransformPen(Cu2QuPen(pen, MAX_ERR, reverse_direction=True), (scale, 0, 0, scale, 0, 0)))
    glyph = pen.glyph()
    glyph.coordinates.toInt()
    return glyph


def main():
    regular_path, bold_path, amount, method, gids, out = sys.argv[1:7]
    regular, bold = TTFont(regular_path), TTFont(bold_path)
    order = regular.getGlyphOrder()
    glyph_set = regular.getGlyphSet()
    failed = []
    for gid in (int(g) for g in gids.split(",")):
        name = order[gid]
        try:
            glyph = embolden(glyph_set, name, float(amount), method)
        except pathops.PathOpsError:
            failed.append(gid)
            continue
        glyph.recalcBounds(bold["glyf"])
        bold["glyf"][name] = glyph
        bold["hmtx"][name] = (regular["hmtx"][name][0], glyph.xMin)
        if "vmtx" in regular:
            height, top = regular["vmtx"][name]
            bold["vmtx"][name] = (height, top + regular["glyf"][name].yMax - glyph.yMax)
    bold.save(out)
    print(f"{method}: Skia reported an error for {len(failed)} glyphs: {failed}")


if __name__ == "__main__":
    main()
