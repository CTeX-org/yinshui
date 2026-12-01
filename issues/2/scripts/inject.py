"""Put known defects into an emboldened font, to measure how many of them a check finds.

usage: inject.py BOLD.ttf OUT.ttf OUT.tsv KIND COUNT SEED [SKIP_GID,...]

KIND is one of
  counter  delete one inner contour (a counter gets filled)
  part     delete one outer contour other than the largest (a part goes missing)
  spike    move one on-curve point outwards by 5 to 80 units
  notch    move one on-curve point inwards by 5 to 80 units
COUNT hanzi are picked at random. OUT.tsv lists glyph index and the size of the defect (square units of the
deleted contour, or units of the move)."""

import random
import sys

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont


def area(points):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2


def contours_of(glyph, glyf):
    coords, ends, flags = glyph.getCoordinates(glyf)
    out, start = [], 0
    for end in ends:
        out.append(([tuple(c) for c in coords[start : end + 1]], [f & 1 for f in flags[start : end + 1]]))
        start = end + 1
    return out


def rebuild(contours):
    pen = TTGlyphPen(None)
    for points, on in contours:
        first = next((i for i, f in enumerate(on) if f), None)
        if first is None:
            pen.qCurveTo(*points, None)  # a contour without on-curve points
            pen.closePath()
            continue
        points, on = points[first:] + points[:first], on[first:] + on[:first]
        pen.moveTo(points[0])
        run = []
        for point, flag in zip(points[1:], on[1:]):
            run.append(point)
            if flag:
                pen.qCurveTo(*run) if len(run) > 1 else pen.lineTo(point)
                run = []
        if run:
            pen.qCurveTo(*run, points[0])
        pen.closePath()
    return pen.glyph()


def inside(inner, outer):
    xs, ys = [p[0] for p in outer], [p[1] for p in outer]
    return all(min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys) for x, y in inner)


def main():
    source, out, table, kind, count, seed = sys.argv[1:7]
    skip = {int(g) for g in sys.argv[7].split(",")} if len(sys.argv) > 7 and sys.argv[7] else set()
    rng = random.Random(int(seed))
    font = TTFont(source)
    glyf, order = font["glyf"], font.getGlyphOrder()
    index = {name: i for i, name in enumerate(order)}
    hanzi = sorted({n for c, n in font.getBestCmap().items() if 0x4E00 <= c <= 0x9FFF and index[n] not in skip})
    rng.shuffle(hanzi)
    done = []
    for name in hanzi:
        if len(done) >= int(count):
            break
        contours = contours_of(glyf[name], glyf)
        areas = [area(points) for points, _ in contours]
        sign = 1 if max(areas, key=abs) > 0 else -1
        if kind in ("counter", "part"):
            if kind == "counter":
                choices = [i for i, a in enumerate(areas) if a * sign < 0]
            else:
                largest = max(range(len(areas)), key=lambda i: abs(areas[i]))
                choices = [
                    i
                    for i, a in enumerate(areas)
                    if a * sign > 0
                    and i != largest
                    and not any(j != i and inside(contours[j][0], contours[i][0]) for j in range(len(contours)))
                    and not any(j != i and inside(contours[i][0], contours[j][0]) for j in range(len(contours)))
                ]
            if not choices:
                continue
            pick = rng.choice(choices)
            size = abs(areas[pick])
            del contours[pick]
        else:
            pick = rng.randrange(len(contours))
            points, on = contours[pick]
            candidates = [i for i, f in enumerate(on) if f]
            if not candidates:
                continue
            i = rng.choice(candidates)
            before, after = points[i - 1], points[(i + 1) % len(points)]
            dx, dy = after[0] - before[0], after[1] - before[1]
            length = (dx * dx + dy * dy) ** 0.5
            if length < 1:
                continue
            size = rng.choice([5, 10, 20, 40, 80])
            # With the outer contour running clockwise (negative area), the outside is on the left.
            # A counter runs the other way, so its left side is the counter: the same rule holds.
            direction = (-1 if sign > 0 else 1) * (1 if kind == "spike" else -1)
            points[i] = (
                round(points[i][0] - direction * dy / length * size),
                round(points[i][1] + direction * dx / length * size),
            )
        advance = font["hmtx"][name][0]
        glyf[name] = rebuild(contours)
        glyf[name].recalcBounds(glyf)
        font["hmtx"][name] = (advance, glyf[name].xMin)
        done.append((index[name], size))
    font.save(out)
    with open(table, "w") as handle:
        for gid, size in done:
            handle.write(f"{gid}\t{size:.0f}\n")
    print(f"{out.split('/')[-1]}: {kind} in {len(done)} glyphs")


main()
