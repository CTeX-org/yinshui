"""Rasterise a line of hanzi straight through FreeType, without a PDF, in each of its hinting modes.

usage: ft_modes.py [--save DIR] FONT...

With --save, also writes DIR/freetype-<font>-<mode>-13.png, the line at 13 ppem (about 10pt at 96 dpi).
Prints the share of the inked pixels that are darker than 75% grey ("dark", see render.py). "=" marks a
mode whose pixels equal those without hinting. The instructions are executed at the real size here, which
is what a renderer does if it applies TrueType hinting at all."""

import sys

import freetype
import numpy as np
from PIL import Image

TEXT = "前中后国回图圆田固围园永远的一二三量画曹直具真重事"
MODES = {
    "no hinting": freetype.FT_LOAD_NO_HINTING,
    "default": freetype.FT_LOAD_DEFAULT,
    "instructions only": freetype.FT_LOAD_NO_AUTOHINT,
    "auto-hinter": freetype.FT_LOAD_FORCE_AUTOHINT,
    "light": freetype.FT_LOAD_TARGET_LIGHT,
}


def line(face, ppem, flags):
    face.set_pixel_sizes(0, ppem)
    image = np.zeros((ppem * 2, ppem * len(TEXT) + 4), dtype=np.uint8)
    x, baseline = 2, int(ppem * 1.4)
    for char in TEXT:
        face.load_char(char, flags | freetype.FT_LOAD_RENDER)
        bitmap = face.glyph.bitmap
        if bitmap.rows and bitmap.width:
            pixels = np.array(bitmap.buffer, dtype=np.uint8).reshape(bitmap.rows, bitmap.pitch)[:, : bitmap.width]
            top, left = baseline - face.glyph.bitmap_top, x + face.glyph.bitmap_left
            target = image[top : top + bitmap.rows, left : left + bitmap.width]
            np.maximum(target, pixels, out=target)
        x += ppem
    return image


args = sys.argv[1:]
save = None
if args[0] == "--save":
    save, args = args[1], args[2:]
print("FreeType", ".".join(map(str, freetype.version())))
for path in args:
    face = freetype.Face(path)
    stem = path.split("/")[-1].rsplit(".", 1)[0]
    for ppem in (11, 13, 16, 20):
        row = f"{path.split('/')[-1]:14s} {ppem:2d} ppem  "
        plain = None
        for label, flags in MODES.items():
            image = line(face, ppem, flags)
            if plain is None:
                plain = image
            same = "=" if label != "no hinting" and np.array_equal(image, plain) else " "
            row += f"{label} {(image >= 191).sum() / (image > 15).sum() * 100:4.1f}%{same}  "
            if save and ppem == 13:
                Image.fromarray(255 - image).save(f"{save}/freetype-{stem}-{label.replace(' ', '-')}-13.png")
        print(row)
