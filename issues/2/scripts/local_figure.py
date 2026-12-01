"""Show where an emboldened glyph strays from the ideal one.

usage: local_figure.py OUT.png LABEL_FONT.ttf REGULAR.ttf:BOLD.ttf:AMOUNT:CHARS ...

Grey: regular glyph. Light grey: emboldened glyph. Red: inside the ideal outline but without ink. Blue: ink outside
the ideal outline. Only differences of more than 2 units from the ideal outline are coloured. The box marks the
worst place, enlarged on the right."""

import sys

import freetype
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

FLAGS = freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER
SIZE, ORIGIN, WIN, TOLERANCE = 1300, (150, 1050), 160, 2


def ink(path, char):
    face = freetype.Face(path)
    face.set_pixel_sizes(0, 1000)
    face.load_char(char, FLAGS)
    b = face.glyph.bitmap
    canvas = np.zeros((SIZE, SIZE), dtype=bool)
    pixels = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width] >= 128
    top, left = ORIGIN[1] - face.glyph.bitmap_top, ORIGIN[0] + face.glyph.bitmap_left
    canvas[top : top + b.rows, left : left + b.width] = pixels
    return canvas


def tile(regular, bold, amount, char, font):
    thin, thick = ink(regular, char), ink(bold, char)
    signed = ndimage.distance_transform_edt(~thin) - 0.5 - amount / 2
    missing, extra = ~thick & (signed < -TOLERANCE), thick & (signed > TOLERANCE)
    image = np.full((SIZE, SIZE, 3), 255, dtype=np.uint8)
    image[thick] = (200, 200, 200)
    image[thin & thick] = (110, 110, 110)
    image[missing] = (215, 40, 40)
    image[extra] = (30, 90, 220)
    depth = np.where(missing, -signed, 0) + np.where(extra, signed, 0)
    y, x = np.unravel_index(depth.argmax(), depth.shape)
    y0, x0 = int(np.clip(y - WIN // 2, 0, SIZE - WIN)), int(np.clip(x - WIN // 2, 0, SIZE - WIN))
    whole = Image.fromarray(image).resize((420, 420), Image.LANCZOS)
    scale = 420 / SIZE
    ImageDraw.Draw(whole).rectangle([x0 * scale, y0 * scale, (x0 + WIN) * scale, (y0 + WIN) * scale], outline="black")
    zoom = Image.fromarray(image[y0 : y0 + WIN, x0 : x0 + WIN]).resize((420, 420), Image.NEAREST)
    out = Image.new("RGB", (860, 470), "white")
    out.paste(whole, (0, 46))
    out.paste(zoom, (436, 46))
    text = f"{char}  missing {-signed[missing].min() if missing.any() else 0:.0f}, extra {signed[extra].max() if extra.any() else 0:.0f} units"
    ImageDraw.Draw(out).text((8, 8), text, fill="black", font=font)
    return out


def main():
    font = ImageFont.truetype(sys.argv[2], 24)
    tiles = []
    for item in sys.argv[3:]:
        regular, bold, amount, chars = item.split(":")
        tiles += [tile(regular, bold, float(amount), char, font) for char in chars]
    columns = 2
    sheet = Image.new("RGB", (860 * columns + 20, 470 * -(-len(tiles) // columns)), "white")
    for i, t in enumerate(tiles):
        sheet.paste(t, ((860 + 20) * (i % columns), 470 * (i // columns)))
    sheet.save(sys.argv[1])


main()
