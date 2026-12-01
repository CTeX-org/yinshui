"""FontForge: embolden the glyphs of a TrueType font and write the new outlines to a file.

usage: fontforge -quiet -lang=py -script embolden.py IN.ttf OUT.jsonl AMOUNT quadratic|cubic [GID,GID,...]

With a list of glyph indices only those glyphs are processed.

AMOUNT  how much thicker every stroke gets, in font units.

Every glyph with contours goes through glyph.changeWeight(AMOUNT, "CJK", 0, 0, "squish"), the "Change Weight"
command in its CJK mode: the outline is expanded on all sides and counters are left to shrink. With "cubic" the
outlines are converted to cubic curves before and back to quadratic ones after. Composite glyphs are left alone;
they follow their components.

FontForge is used for the geometry only. OUT.jsonl has one line per changed glyph, [glyph index, contours], where
a contour is a list of [x, y, on-curve]; transplant.py puts these outlines into a copy of the input font. The last
line is a summary."""

import json
import sys
import time

import fontforge

source, target, amount, curves = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
only = {int(i) for i in sys.argv[5].split(",")} if len(sys.argv) > 5 else None
start = time.time()
font = fontforge.open(source)
if curves == "cubic":
    font.is_quadratic = False
done = []
summary = {"amount": amount, "curves": curves, "glyphs": 0, "composite": 0, "empty": 0, "failed": []}
for glyph in font.glyphs():
    if only is not None and glyph.originalgid not in only:
        continue
    summary["glyphs"] += 1
    if glyph.references:
        summary["composite"] += 1
        continue
    if not len(glyph.foreground):
        summary["empty"] += 1
        continue
    try:
        glyph.changeWeight(amount, "CJK", 0, 0, "squish")
    except Exception as error:  # noqa: BLE001  FontForge raises plain exceptions; record the glyph and go on
        summary["failed"].append(f"{glyph.originalgid}: {error}")
        continue
    done.append(glyph)
if curves == "cubic":
    font.is_quadratic = True
with open(target, "w", encoding="utf-8") as out:
    for glyph in done:
        glyph.round()
        contours = [[[int(p.x), int(p.y), int(p.on_curve)] for p in contour] for contour in glyph.foreground]
        out.write(json.dumps([glyph.originalgid, contours]) + "\n")
    summary["changed"] = len(done)
    summary["seconds"] = round(time.time() - start, 1)
    out.write(json.dumps(summary) + "\n")
