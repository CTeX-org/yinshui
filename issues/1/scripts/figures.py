"""Assemble the figures: the first 10pt line of the test page at 96 dpi, enlarged four times, one row per font.

usage: figures.py LABEL_FONT OUT_DIR      (run in work/ after render.py, browsers.sh and ft_modes.py --save png)

LABEL_FONT is a font file with hanzi for the row labels, for example YinshuiHei-Regular.ttf."""

import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCALE = 4
# The line, in PDF points from the top left corner of the page.
LEFT, TOP, WIDTH, HEIGHT = 20.6, 157.6, 187.5, 14.6
DPI = 96
INK, MUTED, RULE = "#0b0b0b", "#52514e", "#e1e0d9"
LABEL_H, GAP, MARGIN = 26, 10, 16

FONTS = {
    "none": "TrueType，无 hinting（现状） / TrueType, no hinting (as released)",
    "chl": "TrueType + Chlorophytum",
    "tta": "TrueType + ttfautohint",
    "ffi": "TrueType，FontForge 由 CFF hint 生成指令 / instructions made by FontForge from the CFF hints",
    "cff": "思源 OTF，带 CFF hint / Source Han OTF with its CFF hints",
    "cff0": "思源 OTF，去掉 CFF hint / Source Han OTF, CFF hints removed",
}


def page_origin(image):
    """Top left corner of the page inside a browser screenshot: the block that is mostly pure white."""
    grey = np.asarray(image.convert("L"), dtype=np.float64)
    columns = np.nonzero((grey >= 254).mean(axis=0) > 0.4)[0]
    rows = np.nonzero((grey[:, columns.min() : columns.max() + 1] >= 254).mean(axis=1) > 0.5)[0]
    return int(columns.min()), int(rows.min())


def crop(path, browser=False):
    image = Image.open(path).convert("RGB")
    x0, y0 = page_origin(image) if browser else (0, 0)
    px = DPI / 72
    box = (
        x0 + round(LEFT * px),
        y0 + round(TOP * px),
        x0 + round((LEFT + WIDTH) * px),
        y0 + round((TOP + HEIGHT) * px),
    )
    part = image.crop(box)
    return part.resize((part.width * SCALE, part.height * SCALE), Image.NEAREST)


def freetype_line(path):
    image = Image.open(path).convert("RGB")
    grey = np.asarray(image.convert("L"))
    rows = np.nonzero((grey < 250).any(axis=1))[0]
    part = image.crop((0, max(rows.min() - 2, 0), 250, min(rows.max() + 3, image.height)))
    return part.resize((part.width * SCALE, part.height * SCALE), Image.NEAREST)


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
    label_font = ImageFont.truetype(sys.argv[1], 15)
    out = sys.argv[2]

    def pdf(renderer, font):
        return crop(f"png/xelatex-Song-{font}-{renderer}-{DPI}.png")

    def rows(prefix, renderer, fonts, source=pdf):
        return [(f"{prefix}：{FONTS[font]}", source(renderer, font)) for font in fonts]

    figure("hinting-poppler", rows("Poppler", "poppler", ("none", "chl", "tta")), label_font, out)
    figure("hinting-pdfium", rows("PDFium", "pdfium", ("none", "chl", "tta", "cff")), label_font, out)
    figure(
        "hinting-ghostscript", rows("Ghostscript", "ghostscript", ("none", "chl", "tta", "ffi", "cff")), label_font, out
    )
    figure(
        "hinting-poppler-on",
        [(f"Poppler，hinting 关（默认） / off (default)：{FONTS['none']}", pdf("poppler", "none"))]
        + rows("Poppler，hinting 开 / on", "poppler-hinting", ("none", "chl", "tta", "ffi", "cff")),
        label_font,
        out,
    )

    def firefox(_, font):
        return crop(f"png/firefox-Song-{font}.png", browser=True)

    figure("hinting-firefox", rows("Firefox (pdf.js)", None, ("none", "chl", "cff", "cff0"), firefox), label_font, out)

    modes = (
        ("none", "no-hinting", "不做 hinting / no hinting"),
        ("none", "auto-hinter", "FreeType 的自动 hinting / FreeType's auto-hinter"),
        ("chl", "instructions-only", "执行 Chlorophytum 的指令 / the Chlorophytum instructions"),
        ("tta", "instructions-only", "执行 ttfautohint 的指令 / the ttfautohint instructions"),
        ("ffi", "instructions-only", "执行 FontForge 生成的指令 / the instructions made by FontForge"),
        ("cff", "default", "思源 OTF 的 CFF hint / the CFF hints of the Source Han OTF"),
    )
    figure(
        "hinting-freetype",
        [
            (f"FreeType，13 ppem：{label}", freetype_line(f"png/freetype-Song-{font}-{mode}-13.png"))
            for font, mode, label in modes
        ],
        label_font,
        out,
    )


if __name__ == "__main__":
    main()
