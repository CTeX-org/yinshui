"""Basic facts about a TrueType font that matter for emboldening it."""

import sys

from fontTools.ttLib import TTFont

for path in sys.argv[1:]:
    font = TTFont(path)
    glyf = font["glyf"]
    order = font.getGlyphOrder()
    composites = sum(1 for name in order if glyf[name].isComposite())
    empty = sum(1 for name in order if glyf[name].numberOfContours == 0)
    points = sum(len(glyf[name].coordinates) for name in order if glyf[name].numberOfContours > 0)
    overlap = sum(1 for name in order if glyf[name].numberOfContours > 0 and glyf[name].flags[0] & 0x40)
    widths = {}
    for name in order:
        widths[font["hmtx"][name][0]] = widths.get(font["hmtx"][name][0], 0) + 1
    common = sorted(widths.items(), key=lambda kv: -kv[1])[:4]
    print(
        f"{path.split('/')[-1]}: upm {font['head'].unitsPerEm}, {len(order)} glyphs, {composites} composite, "
        f"{empty} empty, {points} points, OVERLAP_SIMPLE on {overlap}, post {font['post'].formatType}, "
        f"common advances {common}, usWeightClass {font['OS/2'].usWeightClass}, tables {' '.join(sorted(font.keys()))}"
    )
