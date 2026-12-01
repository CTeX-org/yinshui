"""Report what hinting data survives in the font programs embedded in PDF files.

usage: embedded.py PDF..."""

import io
import sys

import pymupdf
from fontTools.cffLib import CFFFontSet
from fontTools.ttLib import TTFont

for path in sys.argv[1:]:
    document = pymupdf.open(path)
    seen = set()
    for page in document:
        for xref, _, kind, name, *_ in page.get_fonts(full=True):
            if xref in seen:
                continue
            seen.add(xref)
            _, extension, _, data = document.extract_font(xref)
            info = []
            if extension in ("ttf", "otf"):
                font = TTFont(io.BytesIO(data))
                for tag in ("fpgm", "prep"):
                    if tag in font:
                        info.append(f"{tag} {len(font[tag].program.getBytecode())} B")
                if "cvt " in font:
                    info.append(f"cvt {len(font['cvt '].values)} values")
                if "glyf" in font:
                    glyf = font["glyf"]
                    order = font.getGlyphOrder()
                    sizes = [len(glyf[n].program.getBytecode()) for n in order if getattr(glyf[n], "program", None)]
                    sizes = [size for size in sizes if size]
                    info.append(f"glyph programs: {len(sizes)} glyphs, {sum(sizes)} B")
            elif extension in ("cff", "cid"):
                fontset = CFFFontSet()
                fontset.decompile(io.BytesIO(data), None)
                strings = fontset[fontset.fontNames[0]].CharStrings
                hinted = 0
                for glyph in list(strings.keys()):
                    charstring = strings[glyph]
                    charstring.decompile()
                    hinted += any(t in ("hstem", "vstem", "hstemhm", "vstemhm") for t in charstring.program)
                info.append(f"CFF stem hints: {hinted} of {len(strings.keys())} glyphs")
            print(f"{path.split('/')[-1]:34s} {name.split('+')[-1][:30]:30s} {len(data):7d} B  " + "; ".join(info))
