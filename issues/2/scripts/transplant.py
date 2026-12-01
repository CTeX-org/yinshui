"""Put the outlines written by embolden.py into a copy of the regular font and mark the copy as bold.

usage: transplant.py REGULAR.ttf OUTLINES.jsonl BOLD.ttf [RETRY.jsonl]

RETRY.jsonl holds a second attempt at some glyphs (see spikes.py). It replaces the first attempt for a glyph if
its bounds stay within AMOUNT of those of the regular glyph, that is, if the second attempt has no spike.

Glyph order, code points, advance widths, vertical origins and the OpenType layout tables stay as they are; only
the outlines, the side bearings that follow from them, and the weight and style entries change."""

import json
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import ttProgram
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates


def main():
    source, outlines, target = sys.argv[1:4]
    font = TTFont(source)
    order = font.getGlyphOrder()
    glyf, hmtx = font["glyf"], font["hmtx"]
    vmtx = font.get("vmtx")
    with open(outlines, encoding="utf-8") as lines:
        records = [json.loads(line) for line in lines]
    summary = records.pop()
    repaired = 0
    if len(sys.argv) > 4:
        with open(sys.argv[4], encoding="utf-8") as lines:
            retry = dict(json.loads(line) for line in lines if line.startswith("["))
        for position, (index, _) in enumerate(records):
            if index not in retry:
                continue
            old = glyf[order[index]]
            xs = [x for contour in retry[index] for x, _, _ in contour]
            ys = [y for contour in retry[index] for _, y, _ in contour]
            growth = max(old.xMin - min(xs), old.yMin - min(ys), max(xs) - old.xMax, max(ys) - old.yMax)
            if growth <= summary["amount"]:
                records[position] = [index, retry[index]]
                repaired += 1
    drawn = [name for name in order if glyf[name].numberOfContours != 0]
    old_top = {name: glyf[name].yMax for name in drawn}
    for index, contours in records:
        glyph = Glyph()
        coordinates, flags, ends = [], [], []
        for contour in contours:
            if len(contour) < 2:
                continue
            coordinates += [(x, y) for x, y, _ in contour]
            flags += [on for _, _, on in contour]
            ends.append(len(coordinates) - 1)
        glyph.numberOfContours = len(ends)
        glyph.coordinates = GlyphCoordinates(coordinates)
        glyph.flags = bytearray(flags)
        glyph.endPtsOfContours = ends
        glyph.program = ttProgram.Program()
        glyph.program.fromBytecode(b"")
        glyf[order[index]] = glyph
    # Side bearings follow the new bounds; the vertical origin stays where it was. Composite glyphs are included,
    # since their components have changed.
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
    print(f"{target.split('/')[-1]}: {len(records)} outlines replaced, {repaired} of them from the second attempt")
    print(f"  FontForge: {json.dumps(summary)[:300]}")


if __name__ == "__main__":
    main()
