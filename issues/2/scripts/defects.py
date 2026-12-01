"""Compare an emboldened font, glyph by glyph, with what a round pen would give.

usage: defects.py REGULAR.ttf BOLD.ttf AMOUNT [--ppem N] [--limit PERCENT] [--save FILE.npz]

Both fonts must have the same glyph order. Every glyph of REGULAR is rasterised at N ppem (default 400) and
dilated with a disc of diameter AMOUNT (in font units); that is the shape a round pen AMOUNT wide adds to the
outline, and what a PDF viewer paints for fake bold. The glyph of BOLD is rasterised the same way and the two
bitmaps are compared:

  missing  pixels the round pen inks and BOLD does not, as a share of the round-pen shape
  extra    pixels BOLD inks and the round pen does not, same base

Glyphs for which missing + extra exceeds PERCENT (default 5) are listed with their code point."""

import sys

import freetype
import numpy as np
from fontTools.ttLib import TTFont
from scipy import ndimage


def bitmap(face, index, ppem):
    size = ppem * 2  # canvas, with the origin at (ppem / 2, ppem * 1.4)
    face.load_glyph(index, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER)
    glyph = face.glyph
    canvas = np.zeros((size, size), dtype=bool)
    b = glyph.bitmap
    if not b.rows or not b.width:
        return canvas
    pixels = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width] >= 128
    top, left = int(ppem * 1.4) - glyph.bitmap_top, ppem // 2 + glyph.bitmap_left
    y0, x0 = max(top, 0), max(left, 0)
    y1, x1 = min(top + b.rows, size), min(left + b.width, size)
    if y1 > y0 and x1 > x0:
        canvas[y0:y1, x0:x1] = pixels[y0 - top : y1 - top, x0 - left : x1 - left]
    return canvas


def option(args, name, default):
    if name not in args:
        return default
    i = args.index(name)
    value = args[i + 1]
    del args[i : i + 2]
    return value


def main():
    args = sys.argv[1:]
    ppem = int(option(args, "--ppem", 400))
    limit = float(option(args, "--limit", 5))
    save = option(args, "--save", None)
    regular, bold, amount = freetype.Face(args[0]), freetype.Face(args[1]), float(args[2])
    assert regular.num_glyphs == bold.num_glyphs, (regular.num_glyphs, bold.num_glyphs)
    regular.set_pixel_sizes(0, ppem)
    bold.set_pixel_sizes(0, ppem)
    font = TTFont(args[0], lazy=True)
    codes = {}
    for code, name in font.getBestCmap().items():
        codes.setdefault(font.getGlyphID(name), code)
    radius = amount / 2 / regular.units_per_EM * ppem
    r = int(np.ceil(radius))
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    disc = xx * xx + yy * yy <= radius * radius
    rows = []
    for index in range(regular.num_glyphs):
        thin = bitmap(regular, index, ppem)
        if not thin.any():
            continue
        ys, xs = np.nonzero(thin)
        box = (slice(max(ys.min() - r - 2, 0), ys.max() + r + 3), slice(max(xs.min() - r - 2, 0), xs.max() + r + 3))
        reference = ndimage.binary_dilation(thin[box], structure=disc)
        thick = bitmap(bold, index, ppem)
        outside = thick.sum() - thick[box].sum()
        thick = thick[box]
        area = reference.sum()
        rows.append((index, (reference & ~thick).sum() / area, ((thick & ~reference).sum() + outside) / area))
    data = np.array(rows)
    missing, extra = data[:, 1] * 100, data[:, 2] * 100
    total = missing + extra
    print(f"{args[1].split('/')[-1]}: {len(data)} glyphs with ink, compared at {ppem} ppem")
    print(
        f"  missing: median {np.median(missing):.2f}%  95th {np.percentile(missing, 95):.2f}%  max {missing.max():.1f}%"
    )
    print(f"  extra:   median {np.median(extra):.2f}%  95th {np.percentile(extra, 95):.2f}%  max {extra.max():.1f}%")
    for step in (5, 10, 20):
        print(f"  glyphs differing by more than {step}%: {(total > step).sum()}")
    for i in np.argsort(-total):
        if total[i] <= limit:
            break
        index = int(data[i, 0])
        code = codes.get(index)
        label = f"U+{code:04X} {chr(code)}" if code else "no code point"
        print(f"    gid {index} ({label}): missing {missing[i]:.1f}%, extra {extra[i]:.1f}%")
    if save:
        np.savez(save, data=data)


if __name__ == "__main__":
    main()
