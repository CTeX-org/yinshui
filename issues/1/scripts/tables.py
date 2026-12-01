"""Report the hinting data of font files.

usage: tables.py FONT...

TrueType: the size of fpgm, prep and cvt, the gasp table, and how many glyphs carry instructions.
CFF: how many glyphs carry stem hints."""

import sys

from fontTools.ttLib import TTFont

for path in sys.argv[1:]:
    font = TTFont(path, lazy=True)
    order = font.getGlyphOrder()
    info = [f"{len(order)} glyphs"]
    for tag in ("fpgm", "prep"):
        if tag in font:
            info.append(f"{tag} {len(font[tag].program.getBytecode())} B")
    if "cvt " in font:
        info.append(f"cvt {len(font['cvt '].values)} values")
    if "gasp" in font:
        info.append(f"gasp {dict(sorted(font['gasp'].gaspRange.items()))}")
    if "glyf" in font:
        glyf = font["glyf"]
        sizes = [len(glyf[name].program.getBytecode()) for name in order if getattr(glyf[name], "program", None)]
        sizes = [size for size in sizes if size]
        info.append(f"glyph programs: {len(sizes)} glyphs, {sum(sizes)} B")
    if "CFF " in font:
        strings = font["CFF "].cff.topDictIndex[0].CharStrings
        drawn = hinted = 0
        for name in order:
            charstring = strings[name]
            charstring.decompile()
            operators = {token for token in charstring.program if isinstance(token, str)}
            drawn += bool(operators - {"endchar"})
            hinted += bool(operators & {"hstem", "vstem", "hstemhm", "vstemhm"})
        info.append(f"CFF stem hints: {hinted} of {drawn} glyphs with an outline ({hinted / drawn * 100:.1f}%)")
    print(f"{path.split('/')[-1]}: " + "; ".join(info))
