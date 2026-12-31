"""Build local, searchable side-by-side candidate sheets and their coordinate index."""

import csv
import runpy
from pathlib import Path

D = Path("tmp/issue-8-proof")
q = runpy.run_path("quankai/candidates.py")
parts = q["load_ids"](Path("cache/ids.txt"))


def table(filename):
    with (D / filename).open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


rows = {r["字"]: r for r in table("scan.tsv")}
pc = {c: q["components"](c, parts) for c in rows}
ref = {r["字"]: r for r in table("grass-pairs.tsv") if int(r["差值"]) <= 200}
main = {c for c, r in rows.items() if r["类别"] in ["交集", "仅部件", "仅宋黑"] and r["范围"] != "兼容"}
assert len(main) == 7576 and sum(c in ref for c in main) == 1222
cang = {c for c, p in pc.items() if "倉" in p}
extra = cang - main
assert extra == set("䢢䤌賶") and len(cang) == 30
strong = "唠潆芜苁茎荆获蒌薮"
assert set(strong) == {c for c in ref if c in main and rows[c]["范围"] == "GB2312"}
assert all(rows[c]["类别"] == "仅部件" for c in strong)
# The display family is for ordering, never evidence that this is where SC and TC differ.
newtags = "倉兩風飠齒鬼兌爭馬鳥竹辶羽門糸示車韋糹金貝釒言魚穴糸"
family = {"倉": "倉", "飠": "食字旁", "辶": "走之底", "糹": "糸", "釒": "金"}
for c, r in rows.items():
    r["字族线索"] = "、".join(dict.fromkeys(family.get(k, k) for k in newtags if k in pc[c]))
    r["分离草头"] = "疑似" if c in ref else ""
    r["草头差值"] = ref[c]["差值"] if c in ref else ""
    r["补查"] = "倉" if c in cang else ""
    if c in extra:
        r["类别"] = "倉追加"
    if c in strong:
        r["备注"] = "放大核对：草字头分成左右两段"
    elif c in "劳荣药莲蓝荜":
        r["备注"] = "草头横画已经连通，仅作参照"
    elif c in "髅髌髋鹘":
        r["备注"] = "骨上框小空白已在左侧，不照搬原修订"
    elif c in "觞觯":
        r["备注"] = "角中竖已穿过末横"
    elif c in cang:
        r["备注"] = "核对人字头下面的横和点"
    elif c == "靀":
        r["备注"] = "旧表改雨点，蒙的草头另复查"
    elif c in ref:
        r["备注"] = "与已修草头的底本轮廓相似，待逐字复核"
    else:
        r["备注"] = ""
    r["页"] = r["行"] = r["列"] = ""


def order(c):
    r = rows[c]
    label = (r["部件"] or r["字族线索"] or r["外围线索"] or "龟").split("、")[0]
    return (
        strong.find(c) if c in strong else len(strong),
        c not in cang,
        c not in ref,
        label,
        ord(c) < 0x4E00,
        c,
    )


def save(file, cs):
    fields = [
        "字",
        "码位",
        "范围",
        "宋",
        "黑",
        "部件",
        "字族线索",
        "分离草头",
        "草头差值",
        "补查",
        "页",
        "行",
        "列",
        "备注",
        "外围线索",
        "匹配源",
        "类别",
    ]
    if file in ("coverage.tsv", "secondary.tsv"):
        fields = ["字", "码位", "范围", "宋", "黑", "字族线索", "外围线索", "匹配源", "类别"]
    with (D / file).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for c in cs:
            w.writerow({k: rows[c][k] for k in fields})


pre = r"""\documentclass{article}
\usepackage[a4paper,margin=0pt]{geometry}
\usepackage{xcolor}
\pagestyle{empty}\topskip=0pt\parindent=0pt\unitlength=1bp
\definecolor{ink}{HTML}{1D2832}\definecolor{song}{HTML}{245475}\definecolor{green}{HTML}{00685E}\definecolor{muted}{HTML}{52646C}\definecolor{line}{HTML}{C8D4D8}
\def\sk{[dist/YinshuiSong-Regular.ttf]}
\def\qk{[dist/YinshuiQuanKai-Regular.ttf]}
\font\smalltext="\sk" at 8bp
\font\bodytext="\sk" at 10bp
\font\labeltext="\sk" at 12bp
\font\titletext="\sk" at 18bp
\font\quan="\qk" at 33bp
\font\refsong="\sk" at 33bp
\font\largequan="\qk" at 56bp
\font\largesong="\sk" at 56bp
\newcommand\txt[5]{\put(#1,#2){\color{#3}\csname #4\endcsname #5}}
\newcommand\hr[1]{\put(21,#1){\color{line}\rule{553bp}{.45bp}}}
\newcommand\pairglyph[5]{\put(#1,#2){\makebox(0,0)[lb]{\color{ink}\quan #3\kern6bp\color{song}\refsong #3}}\put(#1,#5){\color{muted}\smalltext #4}}
\newcommand\bigpair[5]{\put(#1,#2){\makebox(0,0)[lb]{\color{ink}\largequan #3\kern7bp\color{song}\largesong #3}}\put(#1,#5){\color{muted}\smalltext #4}}
\begin{document}
"""


def command(name, *args):
    return "\\" + name + "".join("{" + str(v) + "}" for v in args) + "\n"


def text(x, y, content, color="muted", size="bodytext"):
    return command("txt", x, y, color, size, content)


def head(page, title, sub):
    return (
        ("\\newpage\n" if page > 1 else "")
        + r"\begin{picture}(595,841)"
        + "\n"
        + text(21, 808, "饮水全楷　／　新增候选　　2026.12.31", "green", "smalltext")
        + text(522, 808, "第 " + str(page) + " 页", "muted", "smalltext")
        + text(21, 779, title, "ink", "titletext")
        + text(21, 758, sub)
        + r"\hr{746}"
        + "\n"
    )


def foot(note):
    return r"\hr{45}" + "\n" + text(21, 25, note, "muted", "smalltext") + r"\end{picture}" + "\n"


def label(c):
    r = rows[c]
    k = {"11": "宋黑", "10": "仅宋", "01": "仅黑", "00": "同形"}[r["宋"] + r["黑"]]
    return f"{ord(c):04X}　{k}" + ("　草" if c in ref else "")


def render(c, x, y, large=False):
    return command("bigpair" if large else "pairglyph", x, y, c, label(c), y + (62 if large else 36))


def write_tex(filename, buf):
    (D / filename).write_text("".join(buf) + r"\end{document}" + "\n", encoding="utf-8")


sections = [
    ("仅部件　／　GB 2312", lambda r: r["类别"] == "仅部件" and r["范围"] == "GB2312"),
    ("交集　／　地区差异与原有部件", lambda r: r["类别"] == "交集"),
    ("仅部件　／　GB 2312 以外", lambda r: r["类别"] == "仅部件" and r["范围"] != "GB2312"),
    ("仅宋黑　／　原有部件清单以外", lambda r: r["类别"] == "仅宋黑"),
    ("追加　／　从倉部反查", lambda r: r["类别"] == "倉追加"),
]
ordered = []
pp = 0
tex = [pre]
for name, pick in sections:
    cs = sorted([c for c in main | extra if pick(rows[c])], key=order)
    ordered += cs
    first = pp + 1
    for offset in range(0, len(cs), 72):
        pp += 1
        page = cs[offset : offset + 72]
        tex.append(
            head(
                pp,
                name + "　　" + str(len(cs)) + " 字",
                "左：现行饮水全楷　　右：饮水宋体　　分组只表示筛查来源，不表示必须修改。",
            )
        )
        for n in range(1, 6):
            tex.append(rf"\put({21 + n * 92},55)" + r"{\color{line}\rule{.3bp}{684bp}}" + "\n")
        for n in range(1, 12):
            tex.append(command("hr", 739 - n * 57))
        for j, c in enumerate(page):
            row, col = divmod(j, 6)
            rows[c].update({"页": pp, "行": row + 1, "列": col + 1})
            tex.append(render(c, 31 + 92 * col, 693 - 57 * row))
        tex.append(
            foot(
                "码位后标出 Noto 宋、黑体的地区差异；同形表示两者各自的大陆、台湾字形编号都相同。草：疑似分离草头。"
            )
        )
    print(first, pp, name, len(cs))
assert len(ordered) == len(set(ordered)) == 7579
write_tex("candidates.tex", tex)
save("candidates.tsv", ordered)
save("gb2312.tsv", [c for c in ordered if rows[c]["范围"] == "GB2312"])
save("split-grass.tsv", [c for c in ordered if c in ref])
save("cang.tsv", [c for c in ordered if c in cang])
save("secondary.tsv", [c for c, r in rows.items() if r["类别"] == "外围" and r["范围"] != "兼容"])
save("coverage.tsv", [c for c, r in rows.items() if r["范围"] == "兼容" or "?" in r["宋"] + r["黑"]])
with (D / "groups.tsv").open("w", encoding="utf-8", newline="") as f:
    t = csv.writer(f, delimiter="\t", lineterminator="\n")
    t.writerow(["部件", "合计", "交集", "仅部件", "其中GB2312", "分离草头线索", "字表"])
    for name in dict.fromkeys(k for c in ordered for k in rows[c]["部件"].split("、") if k):
        cs = [c for c in ordered if name in rows[c]["部件"].split("、")]
        t.writerow(
            [
                name,
                len(cs),
                sum(rows[c]["类别"] == "交集" for c in cs),
                sum(rows[c]["类别"] == "仅部件" for c in cs),
                sum(rows[c]["范围"] == "GB2312" for c in cs),
                sum(c in ref for c in cs),
                "".join(cs),
            ]
        )

samples = [
    (
        "只靠部件反查发现的草字头",
        "GB 2312 内的九字。左边草头分作两段，右边是一横贯通。",
        [
            (strong[:4], "唠、潆看右上，芜、苁看上方。"),
            (strong[4:8], "注意看荆的左上，以及获、蒌的草头。"),
            ("薮劳荣药", "薮仍分开。劳、荣、药已连通，作反例。"),
            ("莲荜蓝鞯", "这四字虽能按部件检出，草头横画也已相连。"),
        ],
    ),
    (
        "两条路线都找到的字",
        "比较的是当前字体，不是修改前后。重点看草头、肉月、骨框和角部。",
        [
            ("夢葉華蘇", "横笔是否贯通。"),
            ("藥藝勸蘭", "勸的草头位于左半。"),
            ("腦臟膽膚", "看月内的两笔；臟另有草头。"),
            ("體髒觸觴", "看骨上框内折方向、角中竖是否穿过末横。"),
        ],
    ),
    (
        "同一个部件，不同的筛查结果",
        "下列十六字都没有被宋黑比对筛出。按字形分别判断，不按部件批量替换。",
        [
            ("髎骲䯆䯍", "骨上框内的小空白靠哪一边？"),
            ("髅髋髌鹘", "这四字的骨上框小空白已在左边。"),
            ("觘䚗觞觯", "前两字和后两字的角，中竖出头情况不同。"),
            ("蒁茣蓃䔺", "草头分离，还分别叠有术、吴、叟或隋。"),
        ],
    ),
    (
        "宋黑比对发现的新线索：倉",
        "人字头下，底本常写短横，饮水宋体作点。先看同一部件在不同位置的写法。",
        [
            ("倉創搶槍", "宋黑比对检出。"),
            ("滄艙瘡鶬", "核对左右结构。"),
            ("蒼濸篬賶", "蒼和濸也有草头；賶由倉部反查补入。"),
            ("䢢䤌靀濛", "前两字同样由倉部补入。靀是旧表字，和濛对照看蒙的草头。"),
        ],
    ),
]
tex = [pre]
sample_rows = []
for pp, (heading, sub, items) in enumerate(samples, 1):
    tex.append(head(pp, heading, sub))
    for i, (cs, note) in enumerate(items):
        assert len(cs) == 4
        y = 711 - 169 * i
        tex.append(text(21, y, note, "green", "labeltext"))
        for j, c in enumerate(cs):
            assert c in main | extra or c == "靀"
            tex.append(render(c, 28 + 138 * j, y - 99, True))
            sample_rows.append([c, pp, i + 1, j + 1, rows[c]["类别"], rows[c]["页"], note])
        if i != 3:
            tex.append(command("hr", y - 136))
    tex.append(
        foot(
            "每格左：饮水全楷，右：饮水宋体。码位后为 Noto 地区差异，草表示疑似分离草头。样例含反例及一个旧表字。"
        )
    )
write_tex("highlights.tex", tex)
with (D / "highlights.tsv").open("w", encoding="utf-8", newline="") as fp:
    t = csv.writer(fp, delimiter="\t", lineterminator="\n")
    t.writerow(["字", "页", "行", "列", "类别", "完整校样页", "看点"])
    t.writerows(sample_rows)
print("main", len(main), "extras", len(extra), "highlights", len(sample_rows))
