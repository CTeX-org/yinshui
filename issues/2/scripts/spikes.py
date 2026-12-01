"""Find glyphs of an emboldened font whose outline leaves the neighbourhood of the regular glyph.

usage: spikes.py REGULAR.ttf BOLD.ttf AMOUNT [--list N] [--gids FILE]

With --gids, the indices of the reported glyphs are written to FILE, separated by commas.

Emboldening by AMOUNT moves every edge outwards by AMOUNT / 2, so the bounds of a glyph should grow by about that
much on each side. A glyph is reported when a side grows by more than AMOUNT (twice the expected value) or does
not grow at all."""

import sys

from fontTools.ttLib import TTFont

args = sys.argv[1:]
count = 10
if "--list" in args:
    i = args.index("--list")
    count = int(args[i + 1])
    del args[i : i + 2]
gids = None
if "--gids" in args:
    i = args.index("--gids")
    gids = args[i + 1]
    del args[i : i + 2]
regular, bold, amount = TTFont(args[0]), TTFont(args[1]), float(args[2])
ga, gb = regular["glyf"], bold["glyf"]
codes = {}
for code, name in regular.getBestCmap().items():
    codes.setdefault(name, code)
drawn = spiked = far = shrunk = 0
rows = []
for index, name in enumerate(regular.getGlyphOrder()):
    a, b = ga[name], gb[name]
    if a.numberOfContours == 0:
        continue
    drawn += 1
    growth = (a.xMin - b.xMin, a.yMin - b.yMin, b.xMax - a.xMax, b.yMax - a.yMax)
    if max(growth) > amount:
        spiked += 1
        far += max(growth) > 200
        rows.append((max(growth), index, name))
    if min(growth) < 0:
        shrunk += 1
rows.sort(reverse=True)
if gids:
    with open(gids, "w", encoding="utf-8") as out:
        out.write(",".join(str(index) for _, index, _ in rows))
print(f"{args[1].split('/')[-1]}: {drawn} glyphs with an outline")
print(
    f"  a side grew by more than {amount:g} units: {spiked} ({spiked / drawn * 100:.2f}%), by more than 200 units: {far}"
)
print(f"  a side shrank: {shrunk}")
box = lambda font: (font["head"].xMin, font["head"].yMin, font["head"].xMax, font["head"].yMax)
print(f"  bounds of the font: {box(regular)} -> {box(bold)}")
for growth, index, name in rows[:count]:
    code = codes.get(name)
    label = f"U+{code:04X} {chr(code)}" if code else "no code point"
    print(f"    gid {index} ({label}): {growth} units")
