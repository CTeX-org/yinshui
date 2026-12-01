"""Picture of the defects in FontForge's emboldened outlines.

usage: defect_figure.py LABEL_FONT OUT.png ROW...
       ROW is  kind|label|REGULAR.ttf|BOLD.ttf|chars
       kind is "fill" (glyphs at 300 ppem in the em box) or "spike" (a canvas three em wide and high)

Each glyph is drawn twice. Left: the regular glyph (dark grey) and what a round pen 40 units wide adds (blue),
the shape that fake bold paints. Right: FontForge's result, with ink beyond the round pen in orange and ink of
the round pen that is absent in red. In a "spike" row the grey square is the em box and the outline of the
emboldened glyph is traced in orange where it leaves it."""

import sys

import freetype
import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

AMOUNT = 40
GREY, BLUE, ORANGE, RED = (82, 81, 78), (42, 120, 214), (235, 104, 52), (208, 59, 59)
MUTED, RULE = "#52514e", "#e1e0d9"


def bitmap(face, char, ppem, size, origin):
    face.set_pixel_sizes(0, ppem)
    face.load_char(char, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER)
    canvas = np.zeros((size, size), dtype=bool)
    b = face.glyph.bitmap
    if not b.rows or not b.width:
        return canvas
    pixels = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width] >= 128
    top, left = origin[1] - face.glyph.bitmap_top, origin[0] + face.glyph.bitmap_left
    y0, x0, y1, x1 = max(top, 0), max(left, 0), min(top + b.rows, size), min(left + b.width, size)
    if y1 > y0 and x1 > x0:
        canvas[y0:y1, x0:x1] = pixels[y0 - top : y1 - top, x0 - left : x1 - left]
    return canvas


def disc(ppem):
    radius = AMOUNT / 2 / 1000 * ppem
    r = int(np.ceil(radius))
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    return xx * xx + yy * yy <= radius * radius


def pair(regular, bold, char, ppem, size, origin):
    thin = bitmap(regular, char, ppem, size, origin)
    thick = bitmap(bold, char, ppem, size, origin)
    pen = ndimage.binary_dilation(thin, structure=disc(ppem))
    left = np.full((size, size, 3), 255, dtype=np.uint8)
    left[pen] = BLUE
    left[thin] = GREY
    right = np.full((size, size, 3), 255, dtype=np.uint8)
    right[thick & pen] = BLUE
    right[thick & ~pen] = ORANGE
    right[pen & ~thick] = RED
    right[thin & thick] = GREY
    return left, right


def trace(image, font, char, ppem, origin):
    """Draw the outline of the glyph, so that a spike of zero area shows."""
    pen = DecomposingRecordingPen(font.getGlyphSet())
    font.getGlyphSet()[font.getBestCmap()[ord(char)]].draw(pen)
    draw = ImageDraw.Draw(image)
    scale = ppem / font["head"].unitsPerEm
    point = lambda p: (origin[0] + p[0] * scale, origin[1] - p[1] * scale)
    start = current = None
    for operator, args in pen.value:
        if operator == "moveTo":
            start = current = args[0]
        elif operator in ("lineTo", "qCurveTo", "curveTo"):
            draw.line([point(current), point(args[-1])], fill=ORANGE, width=2)
            current = args[-1]
        elif operator == "closePath" and current != start:
            draw.line([point(current), point(start)], fill=ORANGE, width=2)


def main():
    label_font = ImageFont.truetype(sys.argv[1], 15)
    out = sys.argv[2]
    rows = []
    for row in sys.argv[3:]:
        kind, label, regular_path, bold_path, chars = row.split("|")
        regular, bold = freetype.Face(regular_path), freetype.Face(bold_path)
        if kind == "fill":
            ppem, size, origin = 220, 250, (15, 205)
        else:
            ppem, size, origin = 82, 250, (84, 150)
        panels = []
        for char in chars:
            left, right = pair(regular, bold, char, ppem, size, origin)
            right = Image.fromarray(right)
            if kind == "spike":
                trace(right, TTFont(bold_path), char, ppem, origin)
                box = (origin[0], origin[1] - int(ppem * 0.88), origin[0] + ppem, origin[1] + int(ppem * 0.12))
                ImageDraw.Draw(right).rectangle(box, outline=(137, 135, 129))
                left = Image.fromarray(left)
                ImageDraw.Draw(left).rectangle(box, outline=(137, 135, 129))
            both = Image.new("RGB", (size * 2 + 6, size), "white")
            both.paste(left if isinstance(left, Image.Image) else Image.fromarray(left), (0, 0))
            both.paste(right, (size + 6, 0))
            ImageDraw.Draw(both).line([(size + 2, 20), (size + 2, size - 20)], fill=RULE)
            panels.append(both)
        strip = Image.new("RGB", (sum(p.width for p in panels) + 24 * (len(panels) - 1), size), "white")
        x = 0
        for p in panels:
            strip.paste(p, (x, 0))
            x += p.width + 24
        rows.append((label, strip))
    margin, label_h, gap = 16, 26, 14
    width = max(max(image.width, int(label_font.getlength(label)) + 1) for label, image in rows) + 2 * margin
    height = margin + sum(label_h + image.height + gap for _, image in rows) - gap + margin
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    y = margin
    for label, image in rows:
        draw.text((margin, y + 3), label, fill=MUTED, font=label_font)
        y += label_h
        canvas.paste(image, (margin, y))
        draw.rectangle((margin - 1, y - 1, margin + image.width, y + image.height), outline=RULE)
        y += image.height + gap
    canvas.save(out, optimize=True)
    print(out, canvas.size)


if __name__ == "__main__":
    main()
