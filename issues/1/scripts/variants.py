"""Two control fonts that separate the effect of the instructions from other changes.

usage: variants.py DIR FAMILY

FAMILY-chlnf.ttf  the Chlorophytum font with the OVERLAP_SIMPLE flag, which Chlorophytum sets on every glyph,
                  cleared again: instructions only.
FAMILY-gasp.ttf   the unhinted font with what unhinted TrueType fonts conventionally carry: a gasp table that
                  asks for smoothing at every size and a prep program that only switches on dropout control."""

import sys

from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import ttProgram

OVERLAP_SIMPLE = 0x40
folder, family = sys.argv[1], sys.argv[2]

font = TTFont(f"{folder}/{family}-chl.ttf")
glyf = font["glyf"]
flagged = 0
for name in font.getGlyphOrder():
    glyph = glyf[name]
    if glyph.numberOfContours > 0 and glyph.flags[0] & OVERLAP_SIMPLE:
        glyph.flags[0] &= ~OVERLAP_SIMPLE
        flagged += 1
font.save(f"{folder}/{family}-chlnf.ttf")
print(f"{family}-chl.ttf: {flagged} glyphs carried OVERLAP_SIMPLE")

font = TTFont(f"{folder}/{family}-none.ttf")
gasp = newTable("gasp")
gasp.version = 1
gasp.gaspRange = {0xFFFF: 15}
font["gasp"] = gasp
prep = newTable("prep")
prep.program = ttProgram.Program()
prep.program.fromAssembly(["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"])
font["prep"] = prep
font["head"].flags |= 1 << 3
font.save(f"{folder}/{family}-gasp.ttf")
