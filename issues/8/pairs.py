"""Rank split grass pairs by comparison to known left/right contours."""

import csv
import itertools
import runpy
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

D = Path("tmp/issue-8-proof")
M = runpy.run_path("quankai/mainland.py")
f = TTFont("cache/TW-Kai-11512.1.ttf")
cmap = f.getBestCmap()


def paths(c):
    return M["contours"](f, cmap[ord(c)])


def bounds(p):
    return M["bounds"](p)


with open("quankai/grass.tsv", encoding="utf-8") as fp:
    training = {r["char"]: r["remove"] for r in csv.DictReader(fp, delimiter="\t")}
with (D / "scan.tsv").open(encoding="utf-8") as fp:
    rows = {r["字"]: r for r in csv.DictReader(fp, delimiter="\t")}


class Poly(BasePen):
    def __init__(self):
        super().__init__(None)
        self.pts = []

    def _moveTo(self, q):
        self.pts.append(q)

    _lineTo = _moveTo

    def _qCurveToOne(self, b, c):
        a = self.pts[-1]
        for t in (0.25, 0.5, 0.75, 1):
            self.pts.append(
                tuple(x * (1 - t) ** 2 + 2 * y * (1 - t) * t + z * t * t for x, y, z in zip(a, b, c))
            )


def mask(p):
    x, y, r, t = bounds(p)
    pen = Poly()
    start = next((i for i, v in enumerate(p) if v[2]), None)
    if start is None:
        return 0
    q = p[start:] + p[: start + 1]
    pen.moveTo(q[0][:2])
    seg = []
    for a, b, flag in q[1:]:
        seg.append((a, b))
        if flag:
            pen.qCurveTo(*seg)
            seg = []
    im = Image.new("1", (32, 32))
    ImageDraw.Draw(im).polygon([(31 * (a - x) / (r - x), 31 * (b - y) / (t - y)) for a, b in pen.pts], fill=1)
    return int.from_bytes(im.tobytes(), "big")


train = []
for c, indices in training.items():
    outline = paths(c)
    ps = sorted([outline[i] for i in map(int, indices.split(",")) if len(outline[i]) > 8], key=bounds)
    if len(ps) == 2:
        train.append((c, *[mask(p) for p in ps]))


def check(c):
    opts = []
    for i, p in enumerate(paths(c)):
        if not (30 <= len(p) <= 124):
            continue
        x, y, r, t = bounds(p)
        if 116 <= r - x <= 407 and 112 <= t - y <= 350 and t > 409 and y >= 155:
            opts.append((x, y, r, t, i, p))
    best = (1e9,)
    for v, vv in itertools.combinations(sorted(opts), 2):
        x, y, r, t, i, p = v
        a, b, u, h, j, q = vv
        if not (
            5 <= a - r <= 151
            and 8 <= h - t <= 85
            and -46 <= b - y <= 68
            and 0.69 < (r - x) / (u - a) < 1.16
            and 0.62 < (t - y) / (h - b) < 1.16
        ):
            continue
        one, two = mask(p), mask(q)
        if not (170 <= one.bit_count() <= 524 and 165 <= two.bit_count() <= 503):
            continue
        distance, near = min(
            ((left ^ one).bit_count() + (rr ^ two).bit_count(), char) for char, left, rr in train if char != c
        )
        best = min(best, (distance, near, i, j, a - r))
    return best


results = {}
for c, r in rows.items():
    if "草字头" in r["部件"]:
        score = check(c)
        if score[0] < 1e9:
            results[c] = score
print("Reference pairs:", len(train), "matched:", len(results.keys() & training.keys()))
with (D / "grass-pairs.tsv").open("w", encoding="utf-8", newline="") as fp:
    wr = csv.writer(fp, delimiter="\t", lineterminator="\n")
    wr.writerow(["字", "码位", "类别", "范围", "差值", "近似底本字", "左轮廓", "右轮廓", "框间距"])
    for c, (d, near, i, j, gap) in sorted(results.items(), key=lambda p: p[1]):
        r = rows[c]
        if c in training:
            continue
        wr.writerow([c, r["码位"], r["类别"], r["范围"], d, near, i, j, gap])
f.close()
