"""Chart of results/pixels.txt and results/browsers.txt: how dark the strokes come out, per renderer and font.

usage: charts.py RESULTS_DIR OUT_DIR      then: rsvg-convert -z 2 -o hinting-renderers.png hinting-renderers.svg

The numbers are those of the Song test font, set with XeLaTeX and rendered at 96 dpi."""

import re
import sys
from pathlib import Path

SURFACE, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, AXIS = "#e1e0d9", "#c3c2b7"
C_NOW, C_TRIED = "#898781", "#2a78d6"
FONT = "'Yinshui Hei', 'Noto Sans CJK SC', 'Source Han Sans SC', sans-serif"
BAR = 14

ROWS = (
    ("none", "无 hinting（现状）", "no hinting (as released)"),
    ("chl", "Chlorophytum", ""),
    ("tta", "ttfautohint", ""),
    ("ffi", "FontForge 转换", "FontForge transfer"),
    ("cff", "思源 OTF", "Source Han OTF, CFF hints"),
)
PANELS = (
    ("poppler", "Poppler", "pdftoppm 默认设置；Cairo 后端和 MuPDF 的结论相同 / defaults; same findings with Cairo and MuPDF"),
    ("pdfium", "PDFium", "pypdfium2"),
    ("chromium", "Chromium 156", "内置阅读器截屏 / screenshot of the built-in viewer"),
    ("firefox", "Firefox 153 (pdf.js)", "内置阅读器截屏 / screenshot of the built-in viewer"),
    ("ghostscript", "Ghostscript 10.08", "默认设置 / defaults (GridFitTT=1)"),
    ("poppler-hinting", "Poppler，打开文字 hinting", "非默认设置 / text hinting on, not the default"),
)


def read(results):
    """{renderer: ({font: dark}, {font: differs from its reference})}"""
    data = {}
    for line in Path(results, "pixels.txt").read_text(encoding="utf-8").splitlines():
        fields = line.split()
        if fields[:2] != ["xelatex", "Song"] or fields[3] != "96":
            continue
        values = [float(v.rstrip("%")) for v in fields[4:]]
        differs = dict(zip(("gasp", "chl", "chlnf", "tta", "cff"), values[:5]))
        dark = dict(zip(("none", "chl", "tta", "ffi", "cff", "cff0"), values[5:11]))
        # What the instructions change: the Chlorophytum font with the overlap flag cleared again.
        data[fields[2]] = (dark, {"chl": differs["chlnf"], "tta": differs["tta"], "cff": differs["cff"]})
    for line in Path(results, "browsers.txt").read_text(encoding="utf-8").splitlines():
        name = line.split()[0]
        differs = {k: float(v) for k, v in re.findall(r"(\w+)\s+([\d.]+)%", line.split("dark:")[0])}
        dark = {k: float(v) for k, v in re.findall(r"(\w+)\s+([\d.]+)%", line.split("dark:")[1])}
        data[name] = (dark, differs)
    return data


class Svg:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.items = [f'<rect width="{width}" height="{height}" fill="{SURFACE}"/>']

    def text(self, x, y, s, size=13, fill=INK, anchor="start", weight="normal"):
        s = s.replace("&", "&amp;").replace("<", "&lt;")
        self.items.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{s}</text>'
        )

    def line(self, x1, y1, x2, y2, stroke=GRID):
        self.items.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}"/>')

    def bar(self, x0, y, x1, fill):
        r = min(4, x1 - x0)
        self.items.append(
            f'<path d="M{x0:.1f},{y:.1f} H{x1 - r:.1f} Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f} V{y + BAR - r:.1f} '
            f'Q{x1:.1f},{y + BAR:.1f} {x1 - r:.1f},{y + BAR:.1f} H{x0:.1f} Z" fill="{fill}"/>'
        )

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
                f'viewBox="0 0 {self.width} {self.height}">\n' + "\n".join(self.items) + "\n</svg>\n"
            )


def panel(svg, x, y, width, title, subtitle, dark, differs):
    svg.text(x, y, title, 14, INK, weight="bold")
    svg.text(x, y + 18, subtitle, 11.5, INK2)
    label_w, row_h, top = 150, 34, y + 34
    left, right = x + label_w, x + width - 118
    bottom = top + row_h * len(ROWS)
    scale = (right - left) / 80
    for tick in (0, 20, 40, 60, 80):
        tx = left + tick * scale
        svg.line(tx, top, tx, bottom, AXIS if tick == 0 else GRID)
        svg.text(tx, bottom + 15, f"{tick}%", 11, MUTED, "middle")
    for i, (key, zh, en) in enumerate(ROWS):
        cy = top + row_h * i + row_h / 2
        svg.text(x, cy + (0 if en else 4), zh, 12.5, INK)
        if en:
            svg.text(x, cy + 13, en, 10.5, MUTED)
        end = left + dark[key] * scale
        svg.bar(left, cy - BAR / 2, end, C_NOW if key == "none" else C_TRIED)
        label = f"{dark[key]:.1f}%"
        if differs.get(key) == 0:
            label += "  ＝ " + ("无 hinting" if key != "cff" else "去掉 hint")
        svg.text(end + 6, cy + 4, label, 12, INK2)


def main():
    results, out = sys.argv[1], sys.argv[2]
    data = read(results)
    width, panel_w, panel_h = 1180, 540, 258
    svg = Svg(width, 112 + panel_h * 3)
    svg.text(28, 34, "各渲染器下笔画有多“实”：深色像素在着墨像素中的占比", 17, INK, weight="bold")
    svg.text(28, 54, "How solid the strokes come out: share of the inked pixels darker than 75% grey", 13, INK2)
    svg.text(
        28,
        76,
        "宋体测试字体，XeLaTeX，96 dpi，6 到 14pt。＝ 表示与对照逐像素相同：hinting 数据没有被使用。",
        12,
        INK2,
    )
    svg.text(
        28,
        93,
        "Song test font, XeLaTeX, 96 dpi, 6 to 14pt. ＝ marks pixels identical to the reference: the hinting data is not used.",
        11.5,
        MUTED,
    )
    for i, (key, title, subtitle) in enumerate(PANELS):
        dark, differs = data[key]
        panel(svg, 28 + (i % 2) * (panel_w + 44), 132 + (i // 2) * panel_h, panel_w, title, subtitle, dark, differs)
    svg.save(f"{out}/hinting-renderers.svg")


if __name__ == "__main__":
    main()
