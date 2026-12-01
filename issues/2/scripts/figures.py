"""Assemble the comparison figures from the renderings written by render.py.

usage: figures.py LABEL_FONT OUT_DIR      run in the directory that holds png/

LABEL_FONT is a font file with hanzi for the labels, for example YinshuiHei-Regular.ttf."""

import sys

from PIL import Image, ImageDraw, ImageFont

MUTED, RULE = "#52514e", "#e1e0d9"
LABEL_H, GAP, MARGIN = 26, 10, 16
# Rows of text on the test pages, in PDF points from the top left corner: (top, height).
LINE = {"kai": (10.0, 14.5), "fang": (32.0, 14.5)}  # body-line.tex
TEXT = {"kai-regular": (10.5, 13.5), "kai": (48.8, 13.5), "fang": (131.3, 13.5)}  # body-text.tex, first lines
LEFT = 10.5
MODES = {
    "now": "现状 / as it is now",
    "code": "代码里的伪粗体 / fake bold in the macro layer",
    "file": "合成粗体的字体文件 / emboldened font file",
}
ENGINES = {
    "xelatex": "XeLaTeX",
    "lualatex": "LuaLaTeX",
    "pdflatex": "pdfLaTeX",
    "latex": "LaTeX + dvipdfmx",
    "uplatex": "upLaTeX + dvipdfmx",
}
RENDERERS = {"poppler": "Poppler", "pdfium": "PDFium", "mupdf": "MuPDF", "ghostscript": "Ghostscript"}


def crop(name, dpi, top, height, width, scale):
    image = Image.open(f"png/{name}-{dpi}.png").convert("RGB")
    px = dpi / 72
    box = (round(LEFT * px), round(top * px), round((LEFT + width) * px), round((top + height) * px))
    part = image.crop(box)
    return part.resize((part.width * scale, part.height * scale), Image.NEAREST) if scale != 1 else part


def figure(name, rows, label_font, out_dir):
    """rows: [(label, image)]"""
    width = max(max(image.width, int(label_font.getlength(label)) + 1) for label, image in rows) + 2 * MARGIN
    height = MARGIN + sum(LABEL_H + image.height + GAP for _, image in rows) - GAP + MARGIN
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    y = MARGIN
    for label, image in rows:
        draw.text((MARGIN, y + 3), label, fill=MUTED, font=label_font)
        y += LABEL_H
        canvas.paste(image, (MARGIN, y))
        draw.rectangle((MARGIN - 1, y - 1, MARGIN + image.width, y + image.height), outline=RULE)
        y += image.height + GAP
    canvas.save(f"{out_dir}/{name}.png", optimize=True)
    print(name, canvas.size)


def main():
    font = ImageFont.truetype(sys.argv[1], 15)
    out = sys.argv[2]

    # 1. The five ways of compiling at 600 dpi: bold Kai and bold Fangsong side by side.
    rows = []
    for engine, title in ENGINES.items():
        for mode in ("now", "code", "file"):
            if mode == "code" and engine not in ("xelatex", "lualatex"):
                continue
            kai = crop(f"line-{engine}-{mode}-mupdf", 600, *LINE["kai"], 112, 1)
            fang = crop(f"line-{engine}-{mode}-mupdf", 600, *LINE["fang"], 112, 1)
            both = Image.new("RGB", (kai.width + fang.width + 40, kai.height), "white")
            both.paste(kai, (0, 0))
            both.paste(fang, (kai.width + 40, 0))
            rows.append((f"{title}：{MODES[mode]}", both.resize((both.width // 2, both.height // 2), Image.LANCZOS)))
    figure("bold-engines", rows, font, out)

    # 2. On screen: 96 dpi, enlarged three times, XeLaTeX. PDF libraries first, then the two browsers.
    rows = [("常规体 / regular", crop("text-xelatex-now-poppler", 96, *TEXT["kai-regular"], 250, 3))]
    for renderer, title in RENDERERS.items():
        for mode in ("code", "file"):
            rows.append((f"{title}：{MODES[mode]}", crop(f"text-xelatex-{mode}-{renderer}", 96, *TEXT["kai"], 250, 3)))
    figure("bold-screen", rows, font, out)
    rows = []
    for browser, title in (("chromium", "Chromium 156"), ("firefox", "Firefox 153 (pdf.js)")):
        for mode in ("code", "file"):
            image = Image.open(f"png/{browser}-{mode}-page.png").convert("RGB")
            px = 96 / 72
            top, height = TEXT["kai"]
            box = (round(LEFT * px), round(top * px), round((LEFT + 250) * px), round((top + height) * px))
            part = image.crop(box)
            rows.append((f"{title}：{MODES[mode]}", part.resize((part.width * 3, part.height * 3), Image.NEAREST)))
    figure("bold-browsers", rows, font, out)

    # 3. In print: 600 dpi, XeLaTeX, Poppler's Cairo backend.
    rows = []
    for mode in ("code", "file"):
        for family, title in (("kai", "楷体 / Kai"), ("fang", "仿宋 / Fangsong")):
            image = crop(f"text-xelatex-{mode}-poppler-cairo", 600, *TEXT[family], 122, 1)
            rows.append((f"{title}：{MODES[mode]}", image))
    figure("bold-print", [rows[0], rows[2], rows[1], rows[3]], font, out)


if __name__ == "__main__":
    main()
