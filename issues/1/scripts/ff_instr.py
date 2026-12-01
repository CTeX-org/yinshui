"""FontForge: convert a CFF font to TrueType and turn its PostScript stem hints into TrueType instructions.

usage: fontforge -quiet -lang=py -script ff_instr.py IN.otf OUT.ttf

The result is renamed, so that the test font does not carry the name of the font it was made from."""

import sys
import time

import fontforge

start = time.time()
font = fontforge.open(sys.argv[1])
if font.is_cid:
    font.cidFlatten()
glyphs = list(font.glyphs())
hinted = sum(1 for glyph in glyphs if glyph.hhints or glyph.vhints)
font.is_quadratic = True
font.selection.all()
font.autoInstr()
instructed = sum(1 for glyph in font.glyphs() if glyph.ttinstrs)
font.fontname = "HintTransferTest-Regular"
font.familyname = "Hint Transfer Test"
font.fullname = "Hint Transfer Test Regular"
font.generate(sys.argv[2], flags=("opentype", "no-mac-names"))
print(f"{len(glyphs)} glyphs, {hinted} with stem hints, {instructed} with instructions, {time.time() - start:.1f} s")
