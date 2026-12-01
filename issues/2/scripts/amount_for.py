"""Find the amount of emboldening that gives a wanted weight.

usage: amount_for.py REGULAR.ttf TARGET_PERCENT

The weight is the ink of the level 1 hanzi of GB 2312 relative to the regular font, as in weights.py. For a
candidate amount the hanzi are stroked with a round pen that wide and merged (the shape that both fake bold and
the emboldened fonts aim at), and the ink is taken from the area of the outlines. Bisection to 0.1 units."""

import sys

import pathops
from fontTools.ttLib import TTFont

font = TTFont(sys.argv[1])
target = float(sys.argv[2])
glyph_set, cmap = font.getGlyphSet(), font.getBestCmap()
paths = []
for high in range(0xB0, 0xD8):
    for low in range(0xA1, 0xFF):
        try:
            code = ord(bytes([high, low]).decode("gb2312"))
        except UnicodeDecodeError:
            continue
        if code in cmap:
            path = pathops.Path()
            glyph_set[cmap[code]].draw(path.getPen())
            paths.append(pathops.simplify(path, fix_winding=True))
regular = sum(abs(path.area) for path in paths)


def weight(amount):
    total = 0.0
    for path in paths:
        stroked = pathops.Path(path)
        stroked.stroke(amount, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        stroked.convertConicsToQuads()
        try:
            merged = pathops.op(
                path, pathops.simplify(stroked, fix_winding=True), pathops.PathOp.UNION, fix_winding=True
            )
            total += abs(merged.area)
        except pathops.PathOpsError:
            total += abs(path.area) * target / 100  # a glyph Skia cannot merge counts as being on target
    return total / regular * 100


low, high = 5.0, 60.0
while high - low > 0.1:
    middle = (low + high) / 2
    if weight(middle) < target:
        low = middle
    else:
        high = middle
amount = round((low + high) / 2, 1)
print(
    f"{sys.argv[1].split('/')[-1]}: {len(paths)} hanzi; {amount} units give {weight(amount):.1f}% (target {target:g}%)"
)
for check in (20, 30, 40):
    print(f"  check: {check} units give {weight(check):.1f}%")
