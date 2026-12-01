"""How far does an emboldened glyph stray from the ideal one, in font units, at its worst place?

usage: local_check.py REGULAR.ttf BOLD.ttf AMOUNT OUT.npz [--jobs N] [--gids GID,GID,...] [--scale N]

The ideal outline lies AMOUNT / 2 outside the regular outline. With one pixel per font unit (or N with --scale N),
the distance of every pixel to the regular ink gives its signed distance to that ideal outline. Where the bold ink
seems to go more than 1.5 units too far, the glyph is measured again four times finer, with the regular outline
counted as regular ink: an outline can have parts without area (a contour that runs out to a point and back), which
leave no ink but are emboldened like any other edge. build.py of Yinshui 0.140 holds the same measurement and
rejects glyphs that stray by more than 2 units. Saved per glyph:

  extra    how far outside the ideal outline the bold glyph has ink, at most
  missing  how far inside the ideal outline the bold glyph lacks ink, at most (AMOUNT / 2 or more: ink of the
           regular glyph itself is not covered)
  point    how far outside the ideal outline a point of the bold contours lies, at most (finds spikes without area)
  extra area, missing area
           square units of ink more than 2 units outside, and of gaps more than 2 units inside the ideal outline
           (tells a pinhole from a missing part)

Both fonts must have the same glyph order and 1000 units per em."""

import ctypes
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import freetype
import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

FLAGS = freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER
MARGIN, DEEP, FLATNESS = 64, 2, 0.1
# Units of extra ink above which a glyph is measured again, FINE times finer; below any sensible limit.
RECHECK, FINE = 1.5, 4
# One thread: the caller decides how many processes run.
cv2.setNumThreads(1)


def ink(face, index):
    """Bitmap and the unit coordinates of its left and top edges."""
    face.load_glyph(index, FLAGS)
    raw = face.glyph.bitmap._FT_Bitmap
    if not raw.rows or not raw.width:
        return None
    # Reading the buffer through freetype-py copies it byte by byte into a list, which takes far longer than
    # everything else here.
    buffer = np.ctypeslib.as_array(ctypes.cast(raw.buffer, ctypes.POINTER(ctypes.c_ubyte)), (raw.rows, raw.pitch))
    return buffer[:, : raw.width] >= 128, face.glyph.bitmap_left, face.glyph.bitmap_top


def contour_points(glyf, name):
    coords, ends, flags = glyf[name].getCoordinates(glyf)
    points, start = [], 0
    for end in ends:
        n = end - start + 1
        for i in range(n):
            a, b = start + i, start + (i + 1) % n
            if flags[a] & 1:
                points.append(coords[a])
            elif not flags[b] & 1:
                points.append(((coords[a][0] + coords[b][0]) / 2, (coords[a][1] + coords[b][1]) / 2))
        start = end + 1
    return np.array(points, dtype=float).reshape(-1, 2)


class FlattenPen(BasePen):
    """Collects the contours as polylines that are at most FLATNESS units off the curves."""

    def __init__(self, glyph_set):
        super().__init__(glyph_set)
        self.contours = []

    def _moveTo(self, pt):
        self.contours.append([pt])

    def _lineTo(self, pt):
        self.contours[-1].append(pt)

    def _qCurveToOne(self, control, end):
        start = self.contours[-1][-1]
        bend = math.hypot(start[0] - 2 * control[0] + end[0], start[1] - 2 * control[1] + end[1])
        steps = max(1, math.ceil(math.sqrt(bend / (4 * FLATNESS))))
        for i in range(1, steps + 1):
            t = i / steps
            a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
            self.contours[-1].append(
                (a * start[0] + b * control[0] + c * end[0], a * start[1] + b * control[1] + c * end[1])
            )


def exact(distance):
    # The distance between two pixel centres is the root of a whole number. OpenCV returns it as a 32-bit float
    # whose last bit varies from run to run.
    return round(float(distance) ** 2) ** 0.5


def measure(fonts, faces, glyph_set, order, index, radius, scale, with_outline):
    """One row for one glyph, or None if the regular glyph has no ink. The faces must be set to this scale."""
    margin = (int(radius) + MARGIN) * scale
    thin = ink(faces[0], index)
    if thin is None:
        return None
    thick = ink(faces[1], index)
    points = contour_points(fonts[1]["glyf"], order[index]) * scale
    if thick is None or not len(points):
        return (index, 0, radius, 0, 0, thin[0].sum() / scale**2)
    # The canvas is the regular ink with a margin. Whatever the bold glyph has beyond it is at least that far
    # from the regular ink; the canvas does not grow with it, so a long spike costs no memory.
    x0, x1 = thin[1] - margin, thin[1] + thin[0].shape[1] + margin
    y0, y1 = thin[2] - thin[0].shape[0] - margin, thin[2] + margin
    left, right = min(thick[1], points[:, 0].min()), max(thick[1] + thick[0].shape[1], points[:, 0].max())
    bottom, top = min(thick[2] - thick[0].shape[0], points[:, 1].min()), max(thick[2], points[:, 1].max())
    beyond = max(x0 - left, right - x1, y0 - bottom, top - y1, 0)
    canvas = np.zeros((2, y1 - y0, x1 - x0), dtype=bool)
    for layer, (pixels, px, py) in enumerate((thin, thick)):
        rows_from, cols_from = max(y1 - py, 0), max(px - x0, 0)
        cut = pixels[max(py - y1, 0) :, max(x0 - px, 0) :][: y1 - y0 - rows_from, : x1 - x0 - cols_from]
        canvas[layer, rows_from : rows_from + cut.shape[0], cols_from : cols_from + cut.shape[1]] = cut
    ground = (~canvas[0]).astype(np.uint8)
    # Distance between pixel centres; the edge of the regular ink is half a pixel closer.
    distance = cv2.distanceTransform(ground, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    edge = 0.5 + radius * scale
    signed = distance - edge
    gaps = ~canvas[1] & (signed < 0)
    missing = edge - exact(distance[gaps].min()) if gaps.any() else 0
    areas = [0, (gaps & (signed < -DEEP * scale)).sum()]
    if with_outline:
        pen = FlattenPen(glyph_set)
        glyph_set[order[index]].draw(pen)
        for contour in pen.contours:
            line = np.floor(np.array(contour) * scale).astype(np.int32)
            line[:, 0], line[:, 1] = line[:, 0] - x0, y1 - 1 - line[:, 1]
            cv2.polylines(ground, [line], True, 0)
        distance = cv2.distanceTransform(ground, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    cols = np.clip(np.floor(points[:, 0]).astype(int) - x0, 0, x1 - x0 - 1)
    lines = np.clip(y1 - 1 - np.floor(points[:, 1]).astype(int), 0, y1 - y0 - 1)
    extra = max(exact(distance[canvas[1]].max()) - edge, 0) if canvas[1].any() else 0
    point = max(exact(distance[lines, cols].max()) - edge, 0)
    areas[0] = (canvas[1] & (distance - edge > DEEP * scale)).sum()
    if beyond:
        extra = point = max(extra, point, beyond + margin - radius * scale)
    return (index, extra / scale, missing / scale, point / scale, areas[0] / scale**2, areas[1] / scale**2)


def check(job):
    regular_path, bold_path, amount, scale, indices = job
    fonts = TTFont(regular_path, lazy=True), TTFont(bold_path, lazy=True)
    order, glyph_set = fonts[0].getGlyphOrder(), fonts[0].getGlyphSet()
    faces = freetype.Face(regular_path), freetype.Face(bold_path)
    fine = freetype.Face(regular_path), freetype.Face(bold_path)
    for face in faces:
        face.set_pixel_sizes(0, fonts[0]["head"].unitsPerEm * scale)
    for face in fine:
        face.set_pixel_sizes(0, fonts[0]["head"].unitsPerEm * scale * FINE)
    rows = []
    for index in indices:
        row = measure(fonts, faces, glyph_set, order, index, amount / 2, scale, False)
        if row is not None and max(row[1], row[3]) > RECHECK:
            # An outline can have parts without area (a contour that runs out to a point and back). They leave no
            # ink but are emboldened like any other edge, so ink around them is no defect: count the regular
            # outline as regular ink. A drawn line reaches up to a pixel beyond the outline, hence the finer scale.
            again = measure(fonts, fine, glyph_set, order, index, amount / 2, scale * FINE, True)
            row = (index, again[1], max(row[2], again[2]), again[3], again[4], max(row[5], again[5]))
        if row is not None:
            rows.append(row)
    return rows


def option(args, name, default):
    if name not in args:
        return default
    at = args.index(name)
    value = args[at + 1]
    del args[at : at + 2]
    return value


def main():
    args = sys.argv[1:]
    jobs = int(option(args, "--jobs", 1))
    gids = option(args, "--gids", None)
    scale = int(option(args, "--scale", 1))
    regular_path, bold_path, amount, out = args[0], args[1], float(args[2]), args[3]
    count = len(TTFont(regular_path, lazy=True).getGlyphOrder())
    indices = sorted(int(g) for g in gids.split(",")) if gids else list(range(count))
    # Small chunks in glyph order: the glyphs of a block are of similar size, so whole-block chunks finish unevenly.
    size = max(200 // scale**2, 1)
    chunks = [indices[at : at + size] for at in range(0, len(indices), size)]
    work = [(regular_path, bold_path, amount, scale, chunk) for chunk in chunks]
    if jobs > 1:
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            results = list(pool.map(check, work))
    else:
        results = [check(job) for job in work]
    data = np.array([row for rows in results for row in rows], dtype=float).reshape(-1, 6)
    np.savez(out, data=data)
    print(f"{bold_path.split('/')[-1]}: {len(data)} glyphs")
    for column, what in ((1, "extra"), (2, "missing"), (3, "point")):
        v = data[:, column]
        q = np.percentile(v, [50, 90, 99, 99.9])
        print(f"  {what:8s} median {q[0]:.1f}  90th {q[1]:.1f}  99th {q[2]:.1f}  99.9th {q[3]:.1f}  max {v.max():.1f}")


if __name__ == "__main__":
    main()
