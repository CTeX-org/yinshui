"""Embolden a TrueType font without FontForge: stroke every outline with a round pen and merge it with the glyph.

usage: pathops_bold.py REGULAR.ttf BOLD.ttf AMOUNT

This is the shape a PDF viewer paints for fake bold (fill and stroke with round joins), computed once with Skia
(the skia-pathops package) and stored as an outline. Curves go back to quadratic ones with cu2qu, with an error of
at most 0.5 units. A glyph for which Skia cannot compute the union keeps its regular outline and is reported.
Glyph order, code points, advance widths and layout tables stay as they are."""

import sys
import time

import pathops
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

MAX_ERR = 0.5


def main():
    source, target, amount = sys.argv[1], sys.argv[2], float(sys.argv[3])
    start = time.time()
    font = TTFont(source)
    glyph_set = font.getGlyphSet()
    glyf, hmtx = font["glyf"], font["hmtx"]
    vmtx = font.get("vmtx")
    order = font.getGlyphOrder()
    drawn = [name for name in order if glyf[name].numberOfContours != 0]
    old_top = {name: glyf[name].yMax for name in drawn}
    changed = 0
    failed = []
    for name in drawn:
        if glyf[name].isComposite():
            continue
        path = pathops.Path()
        glyph_set[name].draw(path.getPen())
        stroked = pathops.Path(path)
        stroked.stroke(amount, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        stroked.convertConicsToQuads()  # round joins are conic sections, which the union cannot handle
        try:
            # The stroke of a dense glyph overlaps itself; merged as it is, parts of some glyphs go missing.
            stroked = pathops.simplify(stroked, fix_winding=True)
            merged = pathops.op(path, stroked, pathops.PathOp.UNION, fix_winding=True)
        except pathops.PathOpsError:
            failed.append(name)  # the glyph keeps its regular outline
            continue
        pen = TTGlyphPen(None)
        merged.draw(Cu2QuPen(pen, MAX_ERR, reverse_direction=True))
        glyph = pen.glyph()
        glyph.coordinates.toInt()
        glyf[name] = glyph
        changed += 1
    for name in drawn:
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        hmtx[name] = (hmtx[name][0], glyph.xMin)
        if vmtx is not None:
            height, top = vmtx[name]
            vmtx[name] = (height, top + old_top[name] - glyph.yMax)
    font["OS/2"].usWeightClass = 700
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection | 0x20) & ~0x40
    font["head"].macStyle |= 1
    for record in font["name"].names:
        text = record.toUnicode()
        if record.nameID in (2, 17):
            record.string = "Bold"
        elif record.nameID in (3, 4, 6):
            record.string = text.replace("-Regular", "-Bold").replace(" Regular", " Bold")
    font.save(target)
    print(f"{target.split('/')[-1]}: {changed} outlines replaced in {time.time() - start:.0f} s")
    print(f"  the union failed for {len(failed)} glyphs, which keep their regular outline: {' '.join(failed[:20])}")


if __name__ == "__main__":
    main()
