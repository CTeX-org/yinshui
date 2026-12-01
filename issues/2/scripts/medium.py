"""Apply the adjustment of Yinshui WenKai to another weight of LXGW WenKai GB Lite, as a designed reference.

usage: medium.py BUILD_PY SOURCE.ttf OUT.ttf

Uses the functions of build.py of CTeX-org/yinshui: the CJK glyphs are moved up and the ideographs and kana
scaled exactly as in YinshuiWenKai-Regular.ttf. The result is renamed, since the names of the source font are
reserved; it is a test font only."""

import importlib.util
import sys

from fontTools.ttLib import TTFont

spec = importlib.util.spec_from_file_location("build", sys.argv[1])
build = importlib.util.module_from_spec(spec)
sys.modules["build"] = build
spec.loader.exec_module(build)

font = TTFont(sys.argv[2])
reference = TTFont(sys.argv[2])
build.adjust_glyphs(font, build.glyph_classes(reference), build.WENKAI.adjustment)
font["post"].formatType = 3.0
font["post"].extraNames = []
font["post"].mapping = {}
names = {1: "Weight Reference Test", 2: "Regular", 3: "WeightReferenceTest-Medium", 4: "Weight Reference Test"}
names |= {6: "WeightReferenceTest-Medium", 16: "Weight Reference Test", 17: "Medium"}
for record in list(font["name"].names):
    if record.nameID in names:
        record.string = names[record.nameID]
    elif record.nameID in (18, 21, 22):
        font["name"].names.remove(record)
font.save(sys.argv[3])
print(sys.argv[3], "shift", build.WENKAI.adjustment.shift, "scale", build.WENKAI.adjustment.scale)
