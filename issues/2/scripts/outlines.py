"""Compare weights of the same characters at a large size: one row per font, black on white.

usage: outlines.py OUT.png LABEL_FONT TEXT LABEL=FONT.ttf ...

Every font is rasterised with FreeType at 150 ppem, without hinting."""

import sys

import freetype
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PPEM = 150
MUTED, RULE = "#52514e", "#e1e0d9"
LABEL_H, GAP, MARGIN = 26, 10, 16


def line(path, text):
    face = freetype.Face(path)
    face.set_pixel_sizes(0, PPEM)
    height = int(PPEM * 1.24)
    canvas = np.zeros((height, PPEM * len(text) + 8), dtype=np.uint8)
    x, baseline = 4, int(PPEM * 1.0)
    for char in text:
        face.load_char(char, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER)
        b = face.glyph.bitmap
        if b.rows and b.width:
            pixels = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width]
            top, left = baseline - face.glyph.bitmap_top, x + face.glyph.bitmap_left
            y0, x0 = max(top, 0), max(left, 0)
            y1, x1 = min(top + b.rows, canvas.shape[0]), min(left + b.width, canvas.shape[1])
            target = canvas[y0:y1, x0:x1]
            np.maximum(target, pixels[y0 - top : y1 - top, x0 - left : x1 - left], out=target)
        x += PPEM
    return Image.fromarray(255 - canvas).convert("RGB")


out, label_font, text = sys.argv[1], ImageFont.truetype(sys.argv[2], 15), sys.argv[3]
rows = []
for item in sys.argv[4:]:
    label, path = item.split("=")
    rows.append((label, line(path, text)))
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
canvas.save(out, optimize=True)
print(out, canvas.size)
