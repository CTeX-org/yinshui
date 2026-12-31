"""Find unrevised, unreviewed code points in the pinned source; run from the repo root."""

import collections
import csv
import hashlib
import re
import runpy
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTCollection, TTFont

if not __debug__:
    raise SystemExit("Run without -O to enable the input and repertoire checks.")
out = Path("tmp/issue-8-proof")
cache = Path("cache")
ids = cache / "ids.txt"
source = cache / "TW-Kai-11512.1.ttf"
fonts = [cache / f"Noto{style}CJK-Regular.ttc" for style in ("Serif", "Sans")]
expected = [
    "bfc70a8c09f9f5616ebf0543bd6681e67314e9f7ae2307e5ae8c6f15bdc5c6a6",
    "535a4061443e1cc2ef9cb714653d536076aa73d239a391bf8b43d142a99b4724",
    "93069d8e9e45d515cc421c971a79e6a5777704b348e36a9ef86578bf58adef77",
    "b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a",
]
for path, digest in zip([ids, source, *fonts], expected, strict=True):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected SHA-256 for {path}")
q = runpy.run_path("quankai/candidates.py")
gb = set(q["hanzi"]())
parts = q["load_ids"](ids)
with open("quankai/review.tsv", encoding="utf8") as f:
    old = {r["char"]: r for r in csv.DictReader(f, delimiter="\t")}
with TTFont(source, lazy=True) as tw:
    codes = tw.getBestCmap()
    uni = {chr(u) for u in codes if unicodedata.name(chr(u), "").startswith("CJK UNIFIED IDEOGRAPH-")}
    compat = {
        chr(u) for u in codes if unicodedata.name(chr(u), "").startswith("CJK COMPATIBILITY IDEOGRAPH-")
    }
assert (len(uni), len(compat), len(gb), len(old), len(set(old) & uni)) == (27513, 7, 6763, 2608, 2606)
assert set(old) - uni == {"\u2ed7", "\u2fac"} and gb <= uni
allchars = uni | compat
rev = {c for c in old if old[c]["decision"] == "已修订"} & uni
assert len(rev) == 1101


def diff(path):
    with TTCollection(path, lazy=True) as collection:
        faces = {}
        for font in collection.fonts:
            name = font["name"].getDebugName(1)
            if "Mono" not in name and name.endswith((" SC", " TC")):
                tag = name.split()[-1]
                assert tag not in faces
                faces[tag] = font
        sc, tc = faces["SC"], faces["TC"]
        assert sc.reader.tables["CFF "].offset == tc.reader.tables["CFF "].offset
        a, b = sc.getBestCmap(), tc.getBestCmap()
        values = {}
        for c in allchars:
            u = ord(c)
            values[c] = (
                "?" if u not in a or u not in b else str(int(sc.getGlyphID(a[u]) != tc.getGlyphID(b[u])))
            )
        return values


s, h = map(diff, fonts)
flags = {c: s[c] + h[c] for c in allchars}
assert {c for c in gb if "1" in flags[c]} == {c for c, r in old.items() if "1" in r["serif"] + r["sans"]}
assert all(flags[c] == r["serif"] + r["sans"] for c, r in old.items() if c in gb)
assert collections.Counter(flags[c] for c in rev) == {"11": 950, "01": 1, "10": 6, "00": 144}
# Search for specific components only, not general strokes such as 人 or 口.
# Bare 月 is a weak clue unless another marker identifies the relevant family.
groups = {
    "草字头": "艹艹艹⺿",
    "肉月": "⺼",
    "骨": "骨",
    "角": "角",
    "雨": "雨⻗",
    "户": "户戶戸",
    "今": "今",
    "令": "令",
    "食": "食",
    "氐": "氐",
    "匀": "匀勻",
    "次": "次",
    "几字底": "虎亮微沉沿船冗𢼸𣁋",
    "黄": "黄",
    "内": "内內",
    "全": "全",
    "丰": "丰害𫲸",
    "耒": "耒",
    "舌": "舌",
    "壬": "壬",
    "呈": "呈",
    "望": "望",
    "反": "反",
    "敢": "敢",
    "叟": "叟",
    "敖": "敖𫠤",
    "刃": "刃",
    "羊下长撇": "差羞羌",
    "术": "术",
    "强": "强",
    "犮": "犮",
    "奥": "奥",
    "吴": "吴",
    "毒": "毒",
    "囱": "囱",
    "册": "册",
    "录": "录",
    "聚": "聚",
    "致": "致",
    "既": "既",
    "另": "另",
    "丽": "丽",
    "壳": "壳",
    "异": "异",
    "昷": "昷",
    "查": "查",
    "龙内月": "龍𦚏",
    "隋内月": "隋遀惰",
    "豚内月": "豚",
}
# Secondary, low-specificity matches are reported independently.
weak = {
    "普通月": "月",
    "食字旁": "飠𩙿",
    "羊其余": "羊",
    "其他几": "几",
    "母其余": "母",
    "黃": "黃",
    "吳": "吳",
    "奧": "奧",
    "強": "強",
    "冊": "冊",
    "彔": "彔",
    "朮": "朮",
    "旣": "旣既",
    "囪": "囪",
    "刄": "刄",
    "査": "査",
    "艸": "艸",
    "异体温字底": "𥁕",
}
raw = {}
for line in ids.read_text(encoding="utf-8").splitlines():
    if not line.startswith("U+"):
        continue
    _, c, *vv = line.split("\t")
    raw[c] = [v for v in vv if "[" not in v or re.search(r"\[[^\]]*[GT]", v)]
# Directly decomposed legs as in 鉛, rather than all instances of 儿.
legs = {
    c for c, vv in raw.items() if any("儿" in v for v in vv) and any("几" in v or "𠘧口" in v for v in vv)
}
print("alternative legs", len(legs), "".join(sorted(legs & uni)))


def match(c):
    pc = q["components"](c, parts)
    definite = {k: "".join(x for x in xs if x in pc) for k, xs in groups.items() if pc.intersection(xs)}
    loose = {k: "".join(x for x in xs if x in pc) for k, xs in weak.items() if pc.intersection(xs)}
    if pc & legs:
        definite["几字底"] = "".join(sorted(set(definite.get("几字底", "")) | (pc & legs)))
    if "内" in definite and ("丙" in pc or c in "內内吶呐" or "内" not in pc):
        loose["丙或单独內"] = definite.pop("内")
    if "月" in pc and ("⺼" in pc or "骨" in pc or "龍" in pc or c in "望惰" or pc.intersection("隋遀𦚏豚")):
        loose.pop("普通月", None)
    if "普通月" in loose and (0x8095 <= ord(c) <= 0x81DF or 0x43CD <= ord(c) <= 0x442F):
        definite["肉部月形"] = loose.pop("普通月")
    if "几字底" in definite:
        loose.pop("其他几", None)
    if "羊下长撇" in definite:
        loose.pop("羊其余", None)
    if "毒" in definite:
        loose.pop("母其余", None)
    return definite, loose


matches = {c: match(c) for c in allchars}
assert all(matches[c][0] for c in rev)
regional = {c for c in uni if "1" in flags[c]} - old.keys()
structural = {c for c in uni if matches[c][0]} - old.keys()
assert (len(regional), len(structural), len(regional & structural)) == (5781, 3616, 1821)
print("Noto:", len(regional), "components:", len(structural), "union:", len(regional | structural))
out.mkdir(parents=True, exist_ok=False)


def write(name, rows):
    with (out / name).open("w", encoding="utf8", newline="") as f:
        t = csv.writer(f, delimiter="\t", lineterminator="\n")
        t.writerows(rows)


def names(mapping):
    return "、".join(mapping)


def family(c):
    if c in compat:
        return "兼容"
    if c in gb:
        return "GB2312"
    if ord(c) < 0x4E00:
        return "扩展A"
    return "基本区其余"


def status(c):
    if c in old:
        return "旧表"
    a = "1" in flags[c]
    b = bool(matches[c][0])
    w = bool(matches[c][1])
    if a and b:
        return "交集"
    if a:
        return "仅宋黑"
    if b:
        return "仅部件" if flags[c] == "00" else "部件且比对不全"
    if w:
        return "外围"
    return "未命中"


def sortkey(c):
    return (
        ["交集", "仅部件", "部件且比对不全", "仅宋黑", "外围", "未命中", "旧表"].index(status(c)),
        next(iter(matches[c][0] or matches[c][1]), ""),
        ord(c),
    )


header = ["字", "码位", "范围", "宋", "黑", "部件", "外围线索", "匹配源", "旧表结论", "类别"]
rows = [header]
for c in sorted(allchars, key=sortkey):
    m, w = matches[c]
    rows.append(
        [
            c,
            f"U+{ord(c):04X}",
            family(c),
            *flags[c],
            names(m),
            names(w),
            "、".join(dict.fromkeys([*m.values(), *w.values()])),
            old.get(c, {}).get("decision", ""),
            status(c),
        ]
    )
write("scan.tsv", rows)
write(
    "families.tsv",
    [["类", "部件", "检索字符"]]
    + [["主要", k, v] for k, v in groups.items()]
    + [["外围", k, v] for k, v in weak.items()],
)
