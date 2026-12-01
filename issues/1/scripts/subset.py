"""Cut a test subset out of a font: ASCII, CJK punctuation, the level 1 characters of GB 2312 and a few rarer ones.

usage: subset.py IN OUT [nohint]

Outlines and hinting are left as they are. With "nohint" the hinting is removed and the font is renamed; this
makes the copy of the Source Han OTF without its CFF hints, which must not keep the name of the original."""

import sys

from fontTools import subset
from fontTools.ttLib import TTFont

chars = set(range(0x20, 0x7F)) | {0x2014, 0x2026, 0x201C, 0x201D, 0x2018, 0x2019}
chars |= set(range(0x3000, 0x3020)) | set(range(0xFF01, 0xFF5F))
for high in range(0xB0, 0xD8):
    for low in range(0xA1, 0xFF):
        try:
            chars.add(ord(bytes([high, low]).decode("gb2312")))
        except UnicodeDecodeError:
            pass
chars |= {ord(c) for c in "書體鬱龜麤靐灩饢齉"}

remove_hinting = len(sys.argv) > 3
options = subset.Options()
options.layout_features = []
options.notdef_outline = True
options.name_IDs = ["*"]
options.hinting = not remove_hinting
options.glyph_names = False
font = TTFont(sys.argv[1])
subsetter = subset.Subsetter(options)
subsetter.populate(unicodes=chars)
subsetter.subset(font)

if remove_hinting:
    old = font["name"].getDebugName(6)
    new = "HintsRemovedTest-Regular"
    for record in font["name"].names:
        if record.nameID in (1, 3, 4, 6, 16, 17):
            text = {1: "Hints Removed Test", 4: "Hints Removed Test Regular", 16: "Hints Removed Test"}
            record.string = text.get(record.nameID, new if record.nameID in (3, 6) else "Regular")
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames[0] = new
        top = cff.topDictIndex[0]
        for key in ("FullName", "FamilyName"):
            if hasattr(top, key):
                setattr(top, key, "Hints Removed Test")
        for fd in getattr(top, "FDArray", []):
            fd.FontName = fd.FontName.replace(old, new)

font.save(sys.argv[2])
print(sys.argv[2], font["maxp"].numGlyphs, "glyphs")
