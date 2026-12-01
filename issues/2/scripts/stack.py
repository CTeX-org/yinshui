"""Stack pictures under labels.

usage: stack.py OUT.png LABEL_FONT SCALE LABEL=IMAGE.png ..."""

import sys

from PIL import Image, ImageDraw, ImageFont

MUTED, RULE = "#52514e", "#e1e0d9"
LABEL_H, GAP, MARGIN = 26, 10, 16

out, label_font, scale = sys.argv[1], ImageFont.truetype(sys.argv[2], 15), float(sys.argv[3])
rows = []
for item in sys.argv[4:]:
    label, path = item.split("=")
    image = Image.open(path).convert("RGB")
    rows.append((label, image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)))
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
