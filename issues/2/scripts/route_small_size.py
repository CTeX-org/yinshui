"""Does FreeType draw two emboldened fonts equally well at a small size?

usage: route_small_size.py FIRST.ttf SECOND.ttf FIRST.npz SECOND.npz

The npz files come from defects.py --save; glyphs that either font got wrong are left out. Every glyph is rendered
at 16 ppem and compared with its exact coverage, a 256 ppem render averaged over blocks of 16 by 16 pixels. Contours
that overlap can make the 16 ppem render darker than the coverage where they overlap."""

import sys

import freetype
import numpy as np

P, K = 16, 16
FLAGS = freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER


def render(face, index, ppem, scale):
    face.set_pixel_sizes(0, ppem)
    face.load_glyph(index, FLAGS)
    b = face.glyph.bitmap
    size = 3 * P * scale
    canvas = np.zeros((size, size), dtype=np.float32)
    if b.rows and b.width:
        px = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width]
        top, left = 2 * P * scale - face.glyph.bitmap_top, P * scale // 2 + face.glyph.bitmap_left
        canvas[top : top + b.rows, left : left + b.width] = px / 255
    return canvas


def main():
    paths = sys.argv[1:3]
    bad, indices = set(), []
    for path in sys.argv[3:5]:
        data = np.load(path)["data"]
        bad |= {int(row[0]) for row in data if row[1] + row[2] > 0.05}
        indices = [int(row[0]) for row in data]
    indices = [index for index in indices if index not in bad]
    print(f"{len(indices)} glyphs")
    for path in paths:
        face = freetype.Face(path)
        mean, worst = [], []
        for index in indices:
            low = render(face, index, P, 1)
            high = render(face, index, P * K, K) >= 0.5
            exact = high.reshape(3 * P, K, 3 * P, K).mean(axis=(1, 3))
            error = np.abs(low - exact)
            mean.append(error.sum() / max(exact.sum(), 1e-9))
            worst.append(error.max())
        print(
            f"  {path.split('/')[-1]}: mean error {np.mean(mean):.2%} of the ink; largest error of a pixel (black = 1): "
            f"median glyph {np.median(worst):.3f}, 99th percentile {np.percentile(worst, 99):.3f}"
        )


if __name__ == "__main__":
    main()
