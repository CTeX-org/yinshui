"""Mainland forms. Read only original TW-Kai contours, never an earlier edit."""

import re
from itertools import pairwise
from pathlib import Path

from fontTools.ttLib import TTFont

Point = tuple[int, int, int]  # x, y, on-curve
Contour = list[Point]
Outline = list[Contour]


def contours(font: TTFont, name: str) -> Outline:
    glyf = font["glyf"]
    coords, ends, flags = glyf[name].getCoordinates(glyf)
    return [
        [(*coords[i], flags[i] & 1) for i in range(prev + 1, end + 1)] for prev, end in pairwise([-1, *ends])
    ]


def snap(glyph):
    return [[(round(x), round(y), f) for x, y, f in p] for p in glyph]


def bounds(points):
    x, y, _ = zip(*points)
    return min(x), min(y), max(x), max(y)


def fit(points, target):
    left, bottom, right, top = bounds(points)
    x0, y0, x1, y1 = target
    return [
        (
            round(x0 + (x - left) * (x1 - x0) / (right - left)),
            round(y0 + (y - bottom) * (y1 - y0) / (top - bottom)),
            flag,
        )
        for x, y, flag in points
    ]


# Offsets at selected points on the donor outline. Interpolate between anchors
# to tuck the tips into spaces on either side of the stroke below.
GRASS_OFFSETS = {
    "芯": {
        0: (0, 0),
        4: (0, -6),
        5: (0, -5),
        7: (0, -6),
        9: (-4, 0),
        16: (-5, -4),
        21: (-4, -5),
        26: (0, -8),
        29: (0, 0),
        33: (-2, 6),
        37: (0, 0),
        43: (0, 6),
        45: (0, 6),
        48: (0, 0),
        52: (3, 5),
        56: (0, 7),
        60: (0, 0),
        65: (3, -6),
        70: (0, 0),
    },
    "慝": {
        0: (-3, 3),
        10: (0, 0),
        20: (1, 1),
        22: (2, 3),
        30: (0, 3),
        34: (0, 0),
        42: (2, -3),
        47: (0, 2),
        54: (-3, -3),
        58: (2, -3),
        63: (-3, 5),
        69: (-2, -3),
        74: (0, -3),
        79: (0, 0),
        82: (-2, 3),
        90: (0, 0),
        99: (2, 3),
        102: (-3, 3),
    },
    "薄": {
        0: (-24, -32),
        5: (-24, -50),
        6: (-21, -44),
        7: (-28, -42),
        13: (-19, -34),
        17: (-23, -35),
        19: (-30, -43),
        23: (6, -44),
        27: (6, -43),
        29: (6, -43),
        30: (0, -44),
        31: (-30, -44),
        32: (-39, -45),
        33: (-48, -48),
        34: (-64, -55),
        35: (-68, -60),
        37: (-65, -59),
        39: (-55, -55),
        41: (-31, -44),
        42: (-21, -47),
        43: (-24, -50),
        46: (-26, -78),
        49: (-27, -65),
        50: (-24, -50),
        54: (-10, -54),
        58: (-4, -54),
        64: (-24, -51),
        69: (-24, -32),
    },
    "藏": {
        0: (-17, -48),
        4: (-12, -38),
        12: (-6, -33),
        18: (-10, -38),
        22: (-17, -46),
        26: (7, -44),
        32: (7, -44),
        36: (7, -44),
        42: (-16, -45),
        43: (-22, -48),
        44: (-34, -57),
        45: (-43, -61),
        47: (-47, -61),
        49: (-46, -62),
        52: (-35, -57),
        54: (-17, -48),
        56: (-23, -51),
        58: (-25, -56),
        60: (-26, -76),
        63: (-25, -78),
        67: (-23, -68),
        69: (-25, -56),
        73: (-10, -59),
        79: (-5, -59),
        82: (-25, -56),
        89: (-24, -36),
        97: (-24, -40),
        99: (-25, -55),
        102: (-20, -50),
    },
}


def grass_head(char, donor, target):
    head = fit(donor, target)
    if char in GRASS_OFFSETS:
        offsets = GRASS_OFFSETS[char]
        for a, b in pairwise(offsets):
            for i in range(a, b + int(b == len(head) - 1)):
                t = (i - a) / (b - a)
                x, y, flag = head[i]
                ax, ay = offsets[a]
                bx, by = offsets[b]
                head[i] = (
                    round(x + ax * (1 - t) + bx * t),
                    round(y + ay * (1 - t) + by * t - (9 if char == "藏" else 0)),
                    flag,
                )
    return head


# Original contours, donor, donor indices, and target boxes for dot and rising stroke.
ICE = [
    ("均", (2, 3), "匀", (0, 1), (506, 257, 681, 359), (439, 66, 761, 224)),
    ("韵", (6, 7), "匀", (0, 1), (570, 325, 718, 420), (520, 124, 785, 288)),
    ("昀", (4, 5), "匀", (0, 1), (492, 292, 656, 389), (440, 69, 727, 240)),
    ("筠", (6, 7), "匀", (0, 1), (548, 162, 692, 254), (499, -8, 731, 131)),
    ("茨", (4, 5), "资", (3, 2), (160, 301, 302, 410), (101, 38, 331, 254)),
    ("羡", (1, 2), "资", (3, 2), (153, 169, 308, 278), (104, -52, 350, 137)),
    ("懿", (7, 8), "资", (3, 2), (490, 490, 580, 590), (460, 234, 568, 408)),
    ("恣", (0, 1), "资", (3, 2), (179, 521, 327, 634), (130, 271, 369, 471)),
    ("粢", (7, 8), "资", (3, 2), (223, 578, 366, 684), (170, 369, 400, 547)),
    ("趑", (1, 3), "资", (3, 2), (490, 449, 585, 560), (475, 196, 575, 382)),
    ("次", (1, 2), "决", (3, 4), (125, 417, 294, 554), (80, 39, 330, 331)),
    ("姿", (2, 3), "资", (3, 2), (192, 560, 333, 664), (141, 323, 373, 522)),
    ("咨", (0, 1), "资", (3, 2), (150, 513, 306, 631), (94, 207, 340, 453)),
    ("瓷", (1, 2), "资", (3, 2), (153, 562, 308, 671), (105, 310, 349, 519)),
]


# An open counter on the right, with two gently rising horizontal strokes.
def stroke(x, y, w, t):
    return [
        (x + u * w, y + t * v, b)
        for u, v, b in [
            (0, 0, 1),
            (0.29, 0.055, 0),
            (0.63, 0.40, 1),
            (0.75, 0.59, 0),
            (0.83, 0.55, 1),
            (0.95, 0.51, 0),
            (1, 0.055, 1),
            (1.04, -0.22, 0),
            (0.91, -0.35, 1),
            (0.68, -0.48, 0),
            (0.26, -0.77, 1),
            (0.13, -0.84, 0),
            (-0.02, -0.69, 1),
        ]
    ]


# Counter shapes follow the slope of the outside frame; keep the original brush outline.
def frame(left, d, r, t):
    def shape(a):
        return [(left + (r - left) * x, d + (t - d) * y + 0.135 * (r - left) * x, b) for x, y, b in a]

    return [
        shape(
            [
                (0.069, 0, 1),
                (0.42, -0.01, 1),
                (0.447, 0.28, 1),
                (0.461, 0.45, 0),
                (0.39, 0.45, 1),
                (0.31, 0.45, 0),
                (0.14, 0.41, 1),
                (0.09, 0.402, 0),
                (0.044, 0.43, 1),
            ]
        ),
        shape(
            [
                (0.61, 0, 1),
                (0.929, 0, 1),
                (1, 0.84, 1),
                (1.01, 0.98, 0),
                (0.94, 1, 1),
                (0.87, 1.01, 0),
                (0.72, 1, 1),
                (0, 0.984, 1),
                (0.032, 0.555, 1),
                (0.28, 0.582, 0),
                (0.451, 0.656, 1),
                (0.493, 0.668, 0),
                (0.535, 0.65, 1),
                (0.634, 0.61, 0),
                (0.69, 0.535, 1),
                (0.733, 0.485, 0),
                (0.694, 0.44, 1),
                (0.66, 0.408, 0),
                (0.647, 0.31, 1),
            ]
        ),
    ]


# Upper counters of the bone component. Indices refer to the original outline.
BONE = {
    "骸": ((5, 6), (255, 407, 421, 614)),
    "骱": ((5, 6), (202, 420, 361, 627)),
    "骰": ((3, 4), (218, 408, 385, 620)),
    "骷": ((3, 4), (232, 407, 398, 614)),
    "骶": ((4, 5), (212, 472, 359, 656)),
    "骺": ((6, 7), (242, 433, 373, 629)),
    "髁": ((6, 7), (206, 392, 372, 605)),
    "髀": ((6, 7), (217, 392, 381, 598)),
    "髂": ((4, 5), (187, 396, 344, 601)),
    "髑": ((10, 11), (223, 390, 393, 594)),
    "骨": ((3, 4), (360, 455, 606, 679)),
    "滑": ((1, 2), (482, 412, 702, 623)),
    "骼": ((7, 8), (211, 410, 376, 618)),
    "髓": ((8, 9), (195, 412, 349, 621)),
    "猾": ((2, 3), (552, 415, 752, 624)),
}


def section(points, first, last):
    """Follow the original contour, allowing the retained arc to wrap around."""
    return points[first : last + 1] if first <= last else points[first:] + points[: last + 1]


def moon_recipes():
    recipes = {}
    for row in Path(__file__).with_name("moon.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        char, *values = row.split()
        k, first, last, inner, start, end, extra, *geometry = map(int, values)
        recipes.setdefault(char, []).append((k, first, last, inner, start, end, extra, geometry))
    return recipes


def fix_moons(base, edits):
    # Splice both horizontals into the left stem before removing any contours.
    removed = set()
    for k, first, last, inner, start, end, extra, geometry in edits:
        outer, counter = base[k], base[inner]
        x, y, x2, y2, width, weight = geometry
        retained = section(outer, last, first)
        # Some open stems share a contour with the upper stroke, others have
        # no intervening arc at all. Never delete the containing contour.
        if start != end:
            retained += section(counter, start, end)
        if k != inner:
            removed.add(inner)
        base[k] = retained + stroke(x, y, width, weight) + stroke(x2, y2, width + 4, weight)
        if extra >= 0:
            removed.add(extra)
    return removed


# One step of a path in strokes.tsv: an arc of a contour, or a single point.
NUMBER = r"-?\d+(?:\.\d+)?"
STEP = re.compile(rf"(?:(\D)\.)?(?:(\d+)(?:/|$|(?=[@=])))?(?:(\d+):(\d+))?(?:([@=])({NUMBER}(?:,{NUMBER})+))?$")
POINT = re.compile(rf"({NUMBER}),({NUMBER})(\*?)$")


def stroke_recipes():
    """strokes.tsv covers GB 2312, extended.tsv the characters beyond it. Both use one syntax."""
    recipes = {}
    for name in ("strokes.tsv", "extended.tsv"):
        for row in Path(__file__).with_name(name).read_text(encoding="utf-8").splitlines()[1:]:
            char, contour, path = row.split("\t")
            recipes.setdefault(char, []).append((contour, path))
    return recipes


def trace(path, own, base, source):
    """Join original arcs, donor strokes and single points into one contour."""
    out = []
    for step in path.split():
        if m := POINT.match(step):
            out.append((float(m[1]), float(m[2]), int(not m[3])))
            continue
        m = STEP.match(step)
        if not m:
            raise ValueError(f"Bad step: {step}")
        donor, contour, first, last, op, values = m.groups()
        part = (source(donor) if donor else base)[own if contour is None else int(contour)]
        if first is not None:
            part = section(part, int(first), int(last))
        if op:
            values = tuple(map(float, values.split(",")))
            part = fit(part, values) if op == "=" else [(x + values[0], y + values[1], f) for x, y, f in part]
        out += part
    return out


def edit_strokes(base, rows, removed, suffix, source):
    original = list(base)
    for contour, path in rows:
        if path == "-":
            removed.add(int(contour))
        elif contour == "+":
            suffix.append(trace(path, None, original, source))
        else:
            base[int(contour)] = trace(path, int(contour), original, source)


# The foot of an upright left stroke of 月, taken from 贿: x from the left edge
# of a stroke 44 units wide, y from the bottom.
FOOT = [
    (44, 76, 1),
    (44, 32, 0),
    (37, 14, 1),
    (32, 0, 0),
    (21, 0, 1),
    (6, 0, 0),
    (-7, 25, 1),
    (-15, 46, 0),
    (-15, 55, 1),
    (-15, 76, 0),
]


def foot_recipes():
    recipes = {}
    for row in Path(__file__).with_name("feet.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        char, *values, inner = row.split("\t")
        points = [tuple(map(int, point.split(","))) for point in inner.split()]
        recipes.setdefault(char, []).append((*map(int, values), points))
    return recipes


def stand(glyph, x, y, width, bottom, inner):
    """Straighten the left stroke of 月 below (x, y) on its left edge and give it an upright foot.

    The points of the inner edge run from the underside of the lower bar to the top."""

    def edge(v):
        # As upright as the same stroke in 请 and 谓.
        return x + width + 0.012 * (v - y)

    for p in glyph:
        p[:] = [(edge(v), v, f) if (u, v) in inner else (u, v, f) for u, v, f in p]
    v = inner[0][1]
    start, end = (x, y, 1), (edge(v), v, 1)
    k = next(k for k, p in enumerate(glyph) if start in p and end in p)
    p = section(glyph[k], glyph[k].index(start), glyph[k].index(end))
    # The rounded end of the lower bar may reach past the new edge.
    while p[-2][0] < p[-1][0] + 4:
        del p[-2]
    scale = width / 44
    left = edge(bottom) - width
    rise = min(166 * scale, 0.6 * (y - bottom))
    foot = [(left + u * scale, bottom + v * scale, f) for u, v, f in FOOT]
    glyph[k] = p + foot + [(left - 3 * scale, bottom + rise, 1)]


def grass_recipes():
    rows = Path(__file__).with_name("grass.tsv").read_text(encoding="utf-8").splitlines()
    recipes = {}
    for row in rows[1:]:
        char, donor, ids, *target = row.split()
        if char in recipes:
            raise ValueError(f"Duplicate grass entry: {char}")
        recipes[char] = (donor, tuple(map(int, ids.split(","))), tuple(map(int, target)))
    return recipes


# Seven dots share a contour with the cover or the following component.
# Keep the inclusive interval (possibly wrapping) before inserting a separate dot.
RAIN_SHARED = {
    "繻": (0, 184, 148),
    "膤": (3, 45, 29),
    "颥": (0, 46, 29),
    "鹴": (0, 45, 26),
    "藿": (3, 43, 0),
    "霩": (0, 39, 0),
    "靇": (0, 39, 0),
}


def rain_recipes():
    recipes = {}
    for row in Path(__file__).with_name("rain.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        char, *fields = row.split()
        values = tuple(map(int, fields))
        indices, width, height = values[:4], values[4], values[5]
        centres = tuple(zip(values[6::2], values[7::2], strict=True))
        recipes.setdefault(char, []).append((indices, width, height, centres))
    return recipes


def rain_dots(char, base, recipes, dot, suffix):
    if char == "䰱":
        # Leave clearance between the two adjacent corners below the dots
        # at every rounding stage. Keep the inner counters in place.
        for i, inset in enumerate((2, 6, 9, 11, 11, 11, 9, 6), start=43):
            x, y, flag = base[5][i]
            base[5][i] = (x - inset, y, flag)
    if char in RAIN_SHARED:
        k, start, end = RAIN_SHARED[char]
        base[k] = section(base[k], start, end)
    for indices, width, height, centres in recipes:
        # One brush shape for all four positions, in column order.
        shape = fit(dot, (0, 0, width, height))
        for index, (x, y) in zip(indices, centres, strict=True):
            stroke = [(x + u - width // 2, y + v - height // 2, flag) for u, v, flag in shape]
            if index == -1:
                suffix.append(stroke)
            else:
                base[index] = stroke


# Index of the outside contour, interval below the bottom crossbar,
# stem centre, stem width and tip. Use shorter tails above another component.
HORN = {
    "触": (3, 130, 131, 320, 36, 28),
    "角": (0, 160, 164, 535, 51, -122),
    "解": (0, 132, 133, 298, 36, 53),
    "确": (2, 150, 154, 708, 46, -101),
    "蟹": (2, 197, 200, 299, 32, 237),
    "懈": (0, 160, 163, 459, 31, 24),
    "嘴": (2, 192, 195, 582, 40, -114),
    "獬": (0, 142, 146, 494, 35, 74),
    "廨": (1, 204, 205, 446, 34, 12),
    "邂": (1, 83, 84, 460, 31, 120),
    "桷": (0, 91, 94, 712, 42, -94),
    "槲": (2, 131, 134, 494, 35, 48),
    "觳": (0, 155, 159, 288, 39, -35),
    "斛": (0, 136, 141, 311, 39, 25),
    "觖": (0, 209, 213, 315, 38, 39),
    "觚": (0, 4, 8, 284, 37, 42),
    "觜": (1, 187, 190, 495, 44, -118),
    "觥": (1, 2, 6, 293, 38, 30),
    "觫": (3, 205, 210, 284, 37, 38),
}


def extend_stem(base, k, start, end, cx, width, tip):
    p = base[k]
    x0, y0, _ = p[start]
    x1, y1, _ = p[end]

    def edge(x):
        return y0 + (y1 - y0) * (x - x0) / (x1 - x0)

    a, b = cx - width / 2, cx + width / 2
    base[k] = (
        p[: start + 1]
        + [
            (b, edge(b), 1),
            (b, tip + width * 0.93, 1),
            (b - 2, tip + width * 0.32, 0),
            (cx + 1, tip, 1),
            (a + 2, tip + width * 0.21, 0),
            (a, tip + width, 1),
            (a, edge(a), 1),
        ]
        + p[end:]
    )


# Join the two downstrokes with a gently rising top bar. The endpoints
# follow the winding of the existing strokes, so the join has no overlaps.
JI_LEGS = {
    "彪": (2, 37, 41, 1, 62, 70, 151, 156),
    "虎": (2, 38, 44, 1, 58, 66, 148, 159),
    "唬": (3, 21, 29, 4, 3, 14, 116, 119),
    "搋": (4, 32, 36, 3, 36, 46, 116, 119),
    "琥": (2, 26, 33, 3, 44, 54, 139, 139),
    "虢": (2, 26, 30, 3, 33, 44, 163, 164),
    "褫": (3, 21, 28, 4, 28, 39, 128, 128),
    "篪": (4, 27, 34, 5, 29, 36, 51, 53),
    "亮": (2, 26, 31, 5, 43, 52, 151, 164),
    "沿": (3, 26, 32, 6, 1, 12, 544, 598),
    "船": (6, 37, 44, 7, 3, 12, 522, 541),
    "㜫": (4, 8, 18, 5, 2, 9, 207, 215),
    "㵟": (3, 6, 13, 4, 26, 30, 213, 224),
    "䉠": (4, 3, 18, 5, 36, 0, 116, 124),
    "䥩": (0, 6, 14, 1, 27, 31, 237, 244),
    "嶶": (5, 4, 16, 6, 32, 37, 122, 129),
    "癓": (8, 22, 30, 9, 31, 42, 111, 123),
    "矀": (8, 8, 18, 9, 34, 0, 235, 239),
    "薇": (1, 24, 35, 7, 31, 42, 106, 120),
    "覹": (9, 34, 42, 11, 31, 41, 150, 156),
    "霺": (2, 22, 30, 4, 3, 11, 44, 47),
}


# Trim the tiny return inside the rising hook before joining the two legs.
JI_HOOKS = {
    "㵟": (1, 4, (533, 64, 1)),
    "䥩": (1, 4, (603, 75, 1)),
    "嶶": (3, 7, (514, 18, 1)),
}


def join_legs(char, base, left, a, b, right, c, d, lo, hi):
    p = section(base[left], b, a)
    if char in JI_HOOKS:
        start, resume, corner = JI_HOOKS[char]
        q = section(base[right], d, start - 1) + [corner] + section(base[right], resume, c)
    else:
        q = section(base[right], d, c)
    x, y, _ = p[-1]
    u, v, _ = q[0]
    # Ease the top edge into the fold. Round the inside corner separately
    # so the weight of the bar does not depend on the two original caps.
    l, r = p[0][0], q[-1][0]
    p[0] = (l, lo, 1)
    q[-1] = (r, hi - 9, 1)
    # Keep the handles on the downstrokes from curling into the bar.
    if not p[1][2]:
        p[1] = (p[1][0], min(p[1][1], (lo + p[2][1]) / 2), 0)
    if not q[-2][2]:
        q[-2] = (q[-2][0], min(q[-2][1], (hi - 9 + q[-3][1]) / 2), 0)
    base[left] = (
        p
        + [((x + u) / 2, y + (v - y) * 0.22, 0)]
        + q
        + [(r, hi, 0), (r - 10, hi, 1), ((l + r) / 2, (lo + hi) / 2, 0)]
    )
    return right


# Join the vertical of 由 to the horizontal immediately above it. Each row
# gives the cuts in the long bar and the frame, the original heights at the four
# junctions (bar left/right, frame left/right), then the two upper
# counters (contour, first and last points to retain, new corner x and y).
YELLOW = {
    "黄": ((0, 20, 22), (2, 14, 16), (394, 400, 332, 341), (5, 6, 0, 482, 299), (6, 8, 26, 535, 306)),
    "磺": ((2, 32, 0), (4, 0, 3), (335, 340, 275, 282), (5, 11, 6, 645, 249), (8, 9, 27, 697, 257)),
    "簧": ((12, 35, 38), (3, 34, 38), (287, 289, 236, 242), (4, 7, 1, 467, 211), (6, 6, 24, 518, 216)),
    "潢": ((0, 5, 7), (4, 27, 31), (351, 356, 289, 297), (5, 0, 2, 583, 261), (7, 10, 26, 633, 265)),
    "璜": ((1, 35, 0), (5, 39, 42), (339, 345, 270, 278), (6, 9, 3, 596, 243), (8, 6, 21, 646, 251)),
    "癀": ((0, 22, 26), (1, 0, 2), (294, 298, 255, 261), (4, 7, 0, 594, 225), (5, 8, 25, 641, 230)),
    "蟥": ((11, 31, 34), (2, 30, 34), (350, 356, 282, 290), (5, 12, 5, 619, 253), (6, 8, 31, 667, 259)),
    "横": ((1, 20, 24), (3, 37, 39), (412, 418, 346, 354), (6, 5, 0, 642, 316), (7, 10, 27, 689, 322)),
}


# Retain both starts and the crossbar of 廿. Extend the stems down to the
# long bar, replacing the short base of 廿. Cuts on the bar, outer and inner
# arcs of the head, four feet from left to right, offsets of the two starts
# within the retained arc, then the drops of the crossbar and the tips.
YELLOW_HEAD = {
    "磺": ((12, 16), (9, 67, 47), (0, 1), (593, 632, 711, 749), (13, 40, 41, 67), 80, 70),
    "簧": ((5, 9), (1, 96, 75), (0, 7), (407, 443, 540, 578), (28, 48, 53, 80), 43, 20),
    "潢": ((31, 36), (2, 88, 69), (2, 3), (520, 559, 640, 679), (14, 36, 37, 64), 75, 65),
    "璜": ((14, 16), (3, 88, 68), (7, 0), (535, 572, 663, 702), (16, 37, 38, 68), 75, 65),
    "癀": ((4, 8), (8, 26, 2), (0, 2), (545, 578, 650, 684), (14, 35, 39, 61), 51, 33),
    "蟥": ((5, 8), (0, 0, 99), (6, 0), (570, 609, 688, 727), (23, 49, 54, 79), 85, 74),
}


def yellow(char, base, removed):
    (k, a, b), (j, c, d), heights, left, right = YELLOW[char]
    bar, frame = base[k], base[j]
    if char == "横":
        # The head already connects to the long bar. Lower its crossbar
        # and both tips together without disturbing the feet of the stems.
        for n in (*range(40, len(bar)), 0, 1, 2):
            x, y, flag = bar[n]
            bar[n] = (x, y - 17, flag)
        base[2] = [(x, y - (17 if n in (2, 3, 4) else 0), flag) for n, (x, y, flag) in enumerate(base[2])]

    def edge(path, start, end, x):
        x0, y0, _ = path[start]
        x1, y1, _ = path[end]
        return x, y0 + (x - x0) * (y1 - y0) / (x1 - x0), 1

    if char in YELLOW_HEAD:
        (u, v), (i, first, last), inner, feet, starts, drop, tip_drop = YELLOW_HEAD[char]
        head = section(base[i], first, last)
        counter = section(base[i + 1], *inner)
        # Keep the narrow opening in proportion to standalone 黄. Move the
        # tips with the bar, preserving the top of each brush stroke.
        lowered = [(x, y - drop, f) for x, y, f in head]
        for start, end in (starts[:2], starts[2:]):
            low = max(head[start][1], head[end][1])
            high = max(y for _, y, _ in head[start : end + 1]) - 40
            for n in range(start + 1, end):
                x, y, f = head[n]
                delta = tip_drop + (drop - tip_drop) * min(1, max(0, (high - y) / (high - low)))
                lowered[n] = (x, y - delta, f)

        outer_l, inner_l, inner_r, outer_r = (edge(bar, u, v, x) for x in feet)
        top = section(bar, b, u) + [outer_l] + lowered + [outer_r] + section(bar, v, a)
        base[i + 1] = [(x, y - drop, f) for x, y, f in counter] + [inner_l, inner_r]
        removed.add(i)
    else:
        top = section(bar, b, a)

    # The stem starts against the underside of the bar as in 黉. A short
    # turn on the right flows into the shaft; remove the old cap on both
    # sides inside 田 and taper towards the original bottom corners.
    for counter, end, lean in ((left, -1, 2), (right, 0, 1)):
        i, first, last, x, y = counter
        arc = section(base[i], first, last)
        arc[end] = (x + lean, arc[end][1], 1)
        base[i] = arc + [(x, y, 1)]
    lx, rx = left[3] - 2, right[3] - 2
    lo, hi, bl, br = heights
    depth = hi - br
    base[k] = (
        top
        + [(rx - 8, hi, 1), (rx + 7, hi - depth * 0.20, 0), (rx + 5, hi - depth * 0.40, 1)]
        + [(rx + 1, hi - depth * 0.7, 0), (rx, br, 1)]
        + section(frame, d, c)
        + [(lx, bl, 1), (lx - 1, lo - depth * 0.35, 0), (lx - 7, lo, 1)]
    )
    removed.add(j)


# Turn a nearly horizontal head stroke into a left-falling stroke. Keep the
# two junctions of the vertical fixed; only change the stroke between them.
FALLING = {
    "舌": (0, 145, 0, 125),
    "甜": (3, 113, 0, 101),
    "恬": (0, 135, 0, 119),
    "舔": (0, 106, 0, 94),
    "憩": (0, 0, 44, 92),
    "舐": (0, 106, 145, 98),
    "壬": (0, 157, 0, 128),
    "任": (1, 103, 147, 123),
    "妊": (2, 95, 129, 114, 1.94),
    "荏": (3, 6, 47, 78),
    "衽": (1, 34, 82, 103),
    "岙": (0, 74, 100, 116, 2.6),
}


def falling_head(base, index, start, end, height, ratio=2.65):
    p = base[index]
    x, y, _ = p[start]
    u, v, _ = p[end]
    width = round((u - x) * (ratio))
    base[index] = section(p, end, start) + [
        (x - width * 0.74, y - height * 0.4, 0),
        (x - width, y - height * 0.4, 1),
        (x - width * 1.12, y - height * 0.35, 0),
        (x - width * 0.83, y - height * 0.18, 1),
        (u + width * 0.48, v + height * 0.48, 0),
        (u + width * 0.55, v + height * 0.94, 1),
        (u + width * 0.59, v + height * 1.12, 0),
        (u + width * 0.88, v + height * 0.79, 1),
        (u + width * 1.15, v + height * 0.47, 0),
        (u + width * 0.90, v + height * 0.39, 1),
        (u + width * 0.35, v + height * 0.12, 0),
    ]


# Preserve both diagonals and redraw just the top of 人 in compounds.
PERSON_CAP = {
    "栓": (60, 32, [(560, 599, 0), (553, 628, 1), (551, 654, 0), (614, 619, 1), (647, 601, 0), (618, 581, 1)]),
    "拴": (22, 75, [(577, 552, 0), (572, 600, 1), (572, 628, 0), (627, 596, 1), (667, 577, 0), (642, 557, 1)]),
    "荃": (24, 84, [(437, 466, 0), (433, 495, 1), (433, 534, 0), (499, 489, 1), (514, 483, 0), (502, 472, 1)]),
    "筌": (14, 70, [(434, 413, 0), (431, 445, 1), (432, 474, 0), (504, 441, 1), (529, 429, 0), (514, 411, 1)]),
}
PERSON = {"全": 0, "栓": 0, "拴": 0, "荃": 3, "筌": 5}


# Fit each component as one outline, including all of its counters.
# Values are original contour indices, donor, donor contour count and destination.
COMPONENTS = {
    "碌": ((0, 1, 4, 5, 6, 7), "录", 5, (415, -146, 966, 758)),
    "逯": ((0, 1, 3, 4, 6, 7), "录", 5, (374, 2, 899, 727)),
    "拐": (range(3), "另", 2, (423, -137, 951, 626)),
    "厩": ((0, 1, 2, 3, 5, 6), "既", 5, (292, -82, 968, 573)),
    "丽": ((0, 5), "一", 1, (148, 537, 928, 658)),
    # 荊 already has 开 with continuous bars, at nearly the same size.
    "荆": ((1, 4), "荊", 2, (105, -113, 627, 438)),
}

# Replace the projecting top bar of 敢 with a folded stroke. Retain both
# original junctions on the long horizontal immediately below it.
FOLD = {
    "敢": (0, 99, 4, 155, 659),
    "憨": (0, 95, 138, 210, 706),
    "撖": (0, 46, 98, 352, 619),
    "澉": (0, 0, 36, 304, 648),
    "橄": (2, 104, 12, 331, 616),
    "瞰": (4, 21, 69, 333, 638),
}


def fold(base, k, a, b, left, top):
    p = base[k]
    x = p[a][0]
    r = p[b][0]
    t = r - x
    base[k] = section(p, b, a) + [
        (x + 14, top - t - 9, 1),
        (left + 48, top - t - 29, 1),
        (left + 22, top - t - 31, 0),
        (left, top - t + 1, 1),
        (left - 5, top - t + 10, 0),
        (left + 18, top - t + 11, 1),
        (x - 42, top - 25, 0),
        (r + 5, top, 1),
        (r + 24, top + 8, 0),
        (r + 64, top - 32, 1),
        (r + 69, top - 41, 0),
        (r + 50, top - 52, 1),
        (r + 29, top - 68, 0),
    ]


# Copy the two arms of the same glyph's middle bar. Each recipe gives the
# contour, middle-bar arcs, left/right rise, extra reach at each end and
# four stem junctions in the original outline. The last index anchors TAILS.
BARS = {
    "丰": (0, (34, 63), (152, 174), 174, 178, 32, 64, 86, 119, 151),
    "害": (0, (86, 101), (20, 41), 114, 116, -12, 102, 119, 0, 19),
    "割": (0, (1, 17), (79, 94), 107, 110, 12, 18, 35, 58, 78),
    "豁": (1, (0, 13), (79, 95), 92, 95, 9, 14, 29, 54, 78),
    "瞎": (4, (0, 17), (74, 91), 105, 110, 12, 18, 33, 56, 73),
    "耒": (0, (86, 112), (193, 221), 130, 134, 24, 113, 133, 164, 192),
    "耙": (0, (90, 109), (187, 206), 118, 120, 15, 110, 126, 161, 186),
    "耕": (0, (88, 111), (189, 211), 121, 123, 16, 112, 128, 161, 188),
    "耗": (0, (88, 109), (185, 201), 118, 120, 14, 110, 127, 160, 184),
    "耘": (0, (106, 128), (207, 229), 126, 128, 14, 129, 146, 182, 206),
    "耔": (1, (62, 82), (158, 182), 117, 119, 13, 83, 99, 131, 157),
    "耖": (0, (112, 134), (211, 231), 114, 117, 13, 135, 153, 184, 210),
    "耜": (0, (92, 113), (191, 213), 130, 132, 12, 114, 130, 164, 190),
    "耦": (5, (86, 105), (184, 202), 119, 120, 11, 106, 125, 156, 183),
    "耩": (7, (79, 99), (172, 190), 116, 118, 13, 100, 117, 145, 171),
    "耨": (2, (86, 106), (184, 201), 115, 116, 11, 107, 122, 156, 183),
    "耠": (4, (157, 172), (49, 65), 106, 108, 13, 175, 4, 26, 44),
    "耥": (5, (156, 171), (51, 65), 114, 116, 13, 174, 4, 27, 44),
    "耱": (2, (165, 180), (56, 72), 117, 119, 13, 184, 4, 27, 44),
    "耪": (3, (87, 104), (184, 203), 108, 110, 10, 105, 121, 155, 183),
    "籍": (0, (1, 29), (103, 119), 87, 88, 9, 30, 52, 73, 101),
    "藉": (0, (208, 226), (59, 76), 91, 92, 9, 227, 0, 31, 58),
    "藕": (7, (195, 213), (58, 76), 86, 88, 9, 214, 0, 31, 57),
    "邦": (0, (29, 57), (141, 162), 142, 144, 14, 61, 80, 110, 137),
    "帮": (0, (38, 55), (105, 121), 104, 106, 12, 58, 69, 87, 104),
    "梆": (1, (0, 16), (95, 112), 132, 135, -4, 19, 35, 68, 92),
    "蚌": (0, (25, 48), (135, 158), 138, 140, 12, 49, 66, 102, 134),
}


def bar_arm(arc, x0, x1, tip, y0, y1):
    """Fit the two junctions and tip of a brush stroke by an affine map."""
    start, low, _ = arc[0]
    end, high, _ = arc[-1]
    extreme = min if tip < x0 else max
    far = extreme(x for x, _, _ in arc)
    scale = (tip - (x0 + x1) / 2) / (far - (start + end) / 2)
    result = []
    for x, y, flag in arc:
        t = (y - low) / (high - low)
        anchor = start + (end - start) * t
        target = x0 + (x1 - x0) * t
        result.append((target + (x - anchor) * scale, y0 + (y1 - y0) * t, flag))
    return result


def horizontal_head(base, index, left, right, rise_l, rise_r, extra, a, b, c, d):
    p = base[index]
    lo = section(p, *left)
    hi = section(p, *right)
    bottom_l = lo[0][1] + rise_l
    bottom_r = hi[-1][1] + rise_r
    top_l = bottom_l + 0.96 * (lo[-1][1] - lo[0][1])
    top_r = bottom_r + 0.96 * (hi[0][1] - hi[-1][1])
    west = bar_arm(lo, p[a][0], p[b][0], bounds(lo)[0] - extra, bottom_l, top_l)
    east = bar_arm(hi, p[c][0], p[d][0], bounds(hi)[2] + extra, top_r, bottom_r)

    # Taper each junction adjustment to zero at the tip of the stem.
    stem = section(p, b, c)
    peak = max(range(len(stem)), key=lambda i: stem[i][1])
    top = stem[peak][1]
    for i, (x, y, flag) in enumerate(stem):
        old, new = (p[b][1], top_l) if i < peak else (p[c][1], top_r)
        stem[i] = x, y + (new - old) * (top - y) / (top - old), flag
    # Start at d so that the indices of the lower crossbar stay unchanged.
    base[index] = east[-1:] + section(p, d, a)[1:-1] + west + stem[1:-1] + east[:-1]


# Separate the dot from the long falling stroke and reverse its direction.
BLADE = {
    "刃": (0, 26, (188, 182, 316, 418)),
    "仞": (1, 26, (397, 163, 502, 357)),
    "忍": (0, 22, (191, 340, 288, 498)),
}


# The second and third bars of 敖 are either separate or joined through
# the original dot. Continue the local stem without scaling any of the bars.
# Upper contour, arc before/after the stem, lower contour and arc to keep,
# then the two edges of the join in clockwise order.
AO = {
    "敖": (0, 107, 104, 1, 21, 161, (352, 371), (336, 269), (298, 260), (306, 364)),
    "傲": (2, 76, 70, 1, 40, 13, (465, 392), (456, 291), (410, 280), (420, 385)),
    "嗷": (3, 20, 16, 2, 38, 13, (462, 373), (448, 260), (404, 252), (419, 365)),
    "遨": (0, 18, 16, 2, 46, 22, (502, 435), (492, 346), (451, 337), (459, 429)),
    "螯": (0, 102, 98, 2, 127, 106, (384, 535), (376, 464), (333, 454), (337, 530)),
    "熬": (0, 9, 95, 0, 110, 242, (410, 452), (400, 364), (352, 354), (358, 442)),
    "獒": (2, 21, 111, 2, 120, 16, (368, 540), (361, 480), (321, 473), (326, 532)),
    "鏊": (1, 155, 257, 1, 2, 145, (381, 584), (374, 541), (327, 532), (333, 575)),
    "聱": (0, 326, 21, 0, 36, 319, (389, 582), (379, 524), (340, 517), (348, 575)),
}


def ao(base, k, a, b, j, c, d, upper_right, lower_right, lower_left, upper_left):
    base[k] = (
        section(base[k], a, b)
        + [(*upper_right, 1), (*lower_right, 1)]
        + section(base[j], c, d)
        + [(*lower_left, 1), (*upper_left, 1)]
    )
    return {j} if k != j else set()


# Retain the original frame and hook of 内. The old 入 has its right leg
# attached to the frame in most glyphs. Open the counters it encloses.
# Frame and right counter arcs, head of 人, feet, optional left counter
# (index, last point, return to frame). Open frames reuse the frame index.
INNER = {
    "㐻": ((0, 80, 100, 26, 8), (2, 4, 13), (678, 706, 461), (518, 183, 840, 201), (1, 0, 41)),
    "㕯": ((2, 108, 127, 29, 62), (3, 9, 2), (713, 537, 563), (322, 319, 696, 338)),
    "㘨": ((1, 100, 121, 25, 55), (2, 0, 9), (672, 691, 476), (537, 190, 817, 211)),
    "㨅": ((0, 77, 93, 25, 14), (1, 0, 10), (445, 689, 337), (546, 107, 799, 119), (2, 0, 43)),
    "㨥": ((5, 75, 96, 26, 9), (7, 8, 17), (697, 790, 459), (665, 192, 854, 214), (6, 0, 39)),
    "㶧": ((0, 86, 105, 26, 13), (1, 0, 12), (672, 674, 462), (545, 182, 809, 205), (2, 0, 47)),
    "䄲": ((0, 55, 73, 113, 9), (0, 114, 124), (655, 702, 447), (563, 156, 850, 183)),
    "䈫": ((4, 51, 70, 108, 10), (5, 0, 9), (474, 686, 339), (549, 108, 787, 129)),
    "䟜": ((2, 52, 74, 116, 10), (2, 117, 127), (649, 701, 463), (578, 178, 835, 202)),
    "䪏": ((0, 80, 97, 27, 10), (1, 0, 10), (687, 733, 459), (596, 177, 847, 199), (2, 15, 43)),
    "妠": ((2, 0, 22, 83, 11), (4, 0, 10), (632, 716, 442), (571, 149, 827, 173), (3, 12, 102)),
    "抐": ((1, 97, 121, 0, 53), (1, 1, 11), (688, 689, 458), (553, 191, 820, 216)),
    "汭": ((0, 49, 86, 146, 0), (1, 10, 0), (655, 652, 452), (467, 165, 801, 188)),
    "焫": ((2, 37, 53, 92, 133), (3, 0, 9), (471, 698, 372), (555, 114, 823, 138)),
    "笍": ((0, 96, 115, 27, 53), (1, 0, 12), (458, 547, 351), (376, 89, 686, 107)),
    "納": ((1, 0, 22, 86, 122), (2, 0, 9), (617, 694, 436), (546, 144, 809, 166)),
    "肭": ((0, 0, 25, 83, 9), (2, 9, 0), (664, 708, 463), (564, 160, 818, 186), (1, 12, 109)),
    "蒳": ((6, 59, 77, 117, 14), (7, 0, 10), (480, 670, 346), (557, 112, 772, 132)),
    "蜹": ((5, 52, 71, 110, 10), (6, 0, 11), (458, 693, 363), (596, 115, 799, 139)),
    "訥": ((0, 0, 25, 87, 9), (2, 0, 11), (625, 711, 441), (562, 150, 823, 173), (1, 12, 110)),
    "豽": ((0, 54, 78, 136, 3), (2, 11, 0), (595, 704, 419), (561, 130, 821, 155), (1, 6, 8)),
    "軜": ((5, 0, 26, 91, 9), (7, 0, 10), (618, 736, 433), (587, 143, 846, 165), (6, 12, 114)),
    "鈉": ((0, 59, 92, 155, 3), (2, 10, 0), (626, 726, 444), (580, 151, 834, 176), (1, 5, 9)),
    "靹": ((0, 80, 100, 26, 12), (2, 0, 9), (659, 729, 465), (585, 180, 846, 202), (1, 0, 42)),
    "魶": ((5, 0, 25, 79, 8), (7, 0, 10), (615, 715, 429), (570, 142, 819, 161), (6, 9, 95)),
    "芮": ((0, 0, 23, 89, 128), (1, 0, 10), (449, 503, 343), (301, 101, 681, 120)),
    "衲": ((0, 50, 81, 142, 180), (1, 11, 0), (627, 723, 436), (567, 153, 833, 180)),
    "枘": ((1, 0, 28, 104, 144), (2, 0, 12), (632, 706, 446), (555, 155, 826, 173)),
    "蚋": ((3, 0, 26, 86, 9), (5, 0, 10), (620, 717, 433), (558, 152, 837, 175), (4, 12, 108)),
}


def inner(base, frame, counter, head, feet, extra=None):
    k, a, b, c, d = frame
    j, start, end = counter
    top, u, v = head
    l, low, r, tip = feet
    p = base[k]
    removed = {j} if j != k else set()
    if extra is not None:
        index, last, resume = extra
        closing = section(base[index], d, last) + section(p, resume, a)
        removed.add(index)
    else:
        closing = section(p, d, a)
    # Continue the two edges of 人 through the bar, instead of inheriting
    # the off-centre crown of 入. Interpolate on the original bar edges.
    inside = section(base[j], start, end)
    left, right = closing[0][0], inside[-1][0]

    def at(target):
        x1, y1, _ = p[a]
        x2, y2, _ = p[b]
        return (target, y1 + (target - x1) * (y2 - y1) / (x2 - x1), 1)

    closing[-1], p[b] = at(left + 2), at(right + 2)
    # Shorten the crown between the bar and an overlying radical.
    rise = min(1, (top - p[b][1]) / 74)
    # Steeper left strokes need a narrower turn at the tip.
    turn = min(1, max(0, (151 - (u - l)) / 22))
    base[k] = (
        section(p, b, c)
        + inside
        + [
            (u - 1, v - 48, 0),
            (u - 15, v - 81, 1),
            (r - 4, tip + 84, 0),
            (r, tip + 28, 1),
            (r + 4, tip - 15, 0),
            (r - 19, tip, 1),
            (r - 42, tip + 18, 0),
            (u - 24, v - 105, 1),
            (u - 51 + 4 * turn, v - 178 - 13 * turn, 0),
            (l + 24 - 8 * turn, low + 9 + 4 * turn, 1),
            (l - 14 + 4 * turn, low - 13 - 3 * turn, 0),
            (l + 9 - 5 * turn, low + 13 - 3 * turn, 1),
            (u - 74, v - 138, 0),
            (closing[0][0], closing[0][1] - 4, 0),
        ]
        + closing
        + [
            (left + 7, top - 54 * rise, 0),
            (left - 12, top - 15, 1),
            (left - 20, top + 1, 0),
            (left, top, 1),
            (right + 32 * rise, top - 12, 0),
            (right + 19 * rise, top - 37 * rise, 1),
            (right + 3 * rise, top - 66 * rise, 0),
        ]
    )
    return removed


# The vertical, crossbar and high dot in 术 belong to the recipient. Draw
# the two diagonal strokes from the shoulders of that crossbar to its feet.
WOOD = {
    "述": (0, 0, 31, (2, 3), 338, 83, 898, 109),
    "沭": (0, 0, 33, (1, 2), 287, -28, 939, 2),
    "怵": (1, 47, 74, (0, 2), 331, -38, 969, -7),
    "秫": (1, 60, 96, (3, 4), 394, -41, 990, -18),
}


def wood(base, k, a, b, drop, l, low, r, tip):
    p = base[k]
    x, y, _ = p[b]
    u, v, _ = p[a]
    stem = section(p, a, b)
    stem[0] = (u - 1, v - 90, 1)
    stem[-1] = (x - 2, y - 92, 1)
    base[k] = (
        stem
        + [
            (x - (x - l) * 0.47, low + 54, 0),
            (l + 18, low, 1),
            (l - 13, low - 13, 0),
            (l + 3, low + 8, 1),
            (x - 76, y - 157, 0),
            (x - 34, y - 6, 1),
        ]
        + section(p, (b + 3) % len(p), (a - 1) % len(p))
        + [
            (u + 13, v + 2, 1),
            (r - 146, tip + 88, 0),
            (r - 8, tip + 23, 1),
            (r + 15, tip + 9, 0),
            (r - 7, tip + 4, 1),
            (r - 90, tip - 4, 0),
            (r - 111, tip + 5, 1),
            (r - 137, tip + 13, 0),
        ]
    )
    return drop


# Replace only 厶 above 虫 with a mouth. Keep the local stem through 虫.
STRONG = {"襁": (1, 129, 32, 449, 686), "糨": (2, 31, 163, 421, 679)}


def strong(base, k, a, b, y, t):
    p = base[k]
    base[k] = section(p, a, b) + [
        (688, y - 6, 1),
        (679, y - 23, 0),
        (673, y - 22, 1),
        (665, y - 17, 0),
        (668, y + 46, 1),
        (651, t - 72, 0),
        (635, t - 39, 1),
        (630, t - 22, 0),
        (651, t - 21, 1),
        (669, t - 23, 0),
        (691, t - 34, 1),
        (824, t - 10, 1),
        (851, t + 4, 0),
        (868, t - 4, 1),
        (937, t - 44, 0),
        (930, t - 60, 1),
        (910, t - 85, 0),
        (876, y + 51, 1),
        (919, y + 18, 0),
        (878, y + 15, 1),
    ]
    return [(710, y + 32, 1), (820, y + 49, 1), (843, t - 54, 0), (824, t - 54, 1), (699, t - 72, 1)]


# On each side of the central stem, splice the existing lower stroke of 臼
# into the stem. Indices are local to each glyph; preserve its original 又.
# stem, four stem anchors, left and right contours with bar endpoints,
# and the lower corners and thickness of the two joins.
SOU = {
    "叟": (0, (22, 25, 60, 63), (2, 34, 21), (3, 100, 80), (415, 310, 467, 314, 36)),
    "嫂": (0, (4, 7, 40, 44), (4, 43, 24), (5, 92, 74), (626, 290, 674, 295, 39)),
    "瘦": (2, (20, 24, 54, 59), (4, 35, 19), (5, 104, 83), (564, 218, 607, 222, 32)),
    "搜": (0, (28, 33, 60, 66), (2, 28, 15), (3, 97, 78), (604, 272, 651, 279, 39)),
    "艘": (0, (4, 9, 41, 45), (5, 36, 19), (6, 106, 86), (624, 248, 672, 252, 38)),
    "嗖": (0, (103, 106, 140, 144), (4, 37, 20), (5, 107, 84), (546, 293, 598, 298, 38)),
    "溲": (0, (4, 7, 38, 43), (2, 14, 1), (3, 104, 86), (564, 297, 611, 300, 38)),
    "瞍": (8, (15, 20, 1, 5), (2, 15, 1), (3, 68, 53), (561, 300, 612, 306, 39)),
    "螋": (4, (104, 106, 29, 31), (6, 66, 55), (3, 39, 24), (605, 342, 653, 348, 38)),
}


def sou(base, k, anchors, left, right, geometry):
    a, b, c, d = anchors
    i, l, r = left
    j, u, v = right
    x, y, X, Y, t = geometry
    p = base[k]
    base[k] = (
        section(p, d, a)
        + [(x, y, 1)]
        + section(base[i], l, r)
        + [(x, y + t, 1)]
        + section(p, b, c)
        + [(X, Y + t, 1)]
        + section(base[j], u, v)
        + [(X, Y, 1)]
    )
    return i, j


# First sloping stroke of 反. Raise its right end but retain its connection to the stem.
REVERSE = {
    "反": (0, 139, 0),
    "板": (0, 0, 35),
    "扳": (0, 0, 43),
    "版": (1, 0, 31),
    "返": (1, 0, 35),
    "叛": (2, 118, 0),
    "阪": (0, 0, 33),
    "坂": (1, 47, 67),
    "畈": (0, 0, 41),
    "皈": (3, 138, 0),
    "舨": (4, 0, 35),
}


def first_slash(base, k, a, b):
    p = base[k]
    left, _, r, _ = bounds(section(p, a, b))
    w = r - left
    for i in list(range(a, b + 1)) if a < b else [*range(a, len(p)), *range(b + 1)]:
        x, y, on = p[i]
        # Preserve stroke thickness at the attached end.
        t = max(0, (x - left) / w - 0.18) / 0.82
        p[i] = (x, y + round(t * t * 55), on)


# For 呈 and its compounds, fit the middle bar to the top of 王. Record
# the two donor arcs, the bowl outline, its drop and the lift of the stem.
KING = {
    "呈": (0, 21, 65, 267, 708, (1, 16), (76, 101), 1, 15, 13),
    "程": (1, 19, 56, 487, 850, (0, 15), (68, 88), 2, 6, 9),
    "裎": (1, 0, 41, 503, 836, (128, 142), (54, 73), 3, 10, 11),
    "郢": (0, 28, 72, 148, 488, (1, 23), (82, 101), 2, 7, 6),
    "酲": (8, 24, 61, 519, 849, (0, 18), (72, 90), 6, 10, 7),
    "埕": (0, 101, 148, 449, 840, (64, 95), (161, 0), 1, 38, 9),
    "逞": (1, 5, 42, 459, 756, (121, 0), (52, 68), 2, 5, 11),
    "望": (4, 22, 71, 286, 718),
}


def king(base, k, a, b, left, right, west=None, east=None, bowl=None, drop=0, lift=0):
    p = base[k]
    if bowl is not None:
        for i in (bowl, bowl + 1):
            base[i] = [(x, y - drop, flag) for x, y, flag in base[i]]

        # Extend both sides of the stem from the unchanged middle bar.
        lo = section(p, *west)
        hi = section(p, *east)
        for foot, head, step in ((west[1], a, 1), (east[0], b, -1)):
            y0, y1 = p[foot][1], p[head][1]
            for j in range((head - foot) * step % len(p) + 1):
                i = (foot + j * step) % len(p)
                x, y, flag = p[i]
                p[i] = x, y + lift * (y - y0) / (y1 - y0), flag
        x, y, _ = p[a]
        u, v, _ = p[b]
        top_l = y + 0.94 * (lo[-1][1] - lo[0][1])
        top_r = v + 0.94 * (hi[0][1] - hi[-1][1])
        west_arm = bar_arm(lo, x, x, left, y, top_l)
        east_arm = bar_arm(hi, u, u, right, top_r, v)
        base[k] = section(p, b, a) + west_arm[1:] + east_arm[:-1]
        return
    # 望 has no bowl above 王.
    x, y, _ = p[a]
    u, v, _ = p[b]
    base[k] = section(p, b, a) + [
        (left + 62, y - 21, 1),
        (left + 28, y - 24, 0),
        (left, y + 2, 1),
        (left - 7, y + 12, 0),
        (left + 20, y + 15, 1),
        (x + 26, y + 36, 0),
        (right - 84, v + 45, 1),
        (right - 55, v + 53, 0),
        (right - 13, v + 29, 1),
        (right + 17, v + 10, 0),
        (right - 16, v + 6, 1),
        (u + 44, v + 5, 0),
    ]


# The final stroke of 丰 continues a little below the crossbar, above 口.
TAILS = {
    "割": (0, 117, 120, 372, 45, 123),
    "害": (0, 61, 65, 482, 49, 123),
    "豁": (1, 114, 118, 284, 39, 140),
    "瞎": (4, 117, 121, 611, 46, 119),
}


# Keep the left-falling stroke and the original dot of 犮. Join the
# start of 又 to its folded stroke, enclosing one new counter.
FRIEND = {
    "茇": (0, 64, 67, 71, 99, 595, 236, 42),
    "菝": (0, 86, 89, 93, 119, 706, 213, 37),
    "拔": (0, 89, 91, 102, 139, 735, 336, 46),
    "跋": (0, 217, 0, 7, 38, 744, 353, 46),
    "祓": (1, 74, 77, 83, 117, 747, 339, 44),
    "黻": (0, 89, 90, 94, 126, 761, 365, 40),
}


def friend(base, k, a, b, c, d, x, y, t):
    p = base[k]
    u, v, _ = p[a]
    base[k] = section(p, d, a) + [
        (x - 28, y - 7, 1),
        (x, y + 9, 0),
        (x + 19, y, 1),
        (x + 54, y - 14, 0),
        (x + 77, y - 40, 1),
        (x + 87, y - 49, 0),
        (x + 74, y - 62, 1),
    ]
    return section(p, b, c) + [(x - 4, y - t - 35, 0), (x + 1, y - t, 1), (u - 7, v - t, 1)]


# Remove the sloping head of 釆, leaving the original 米 and its enclosure.
RICE = {"懊": (2, 23, 68, 515), "噢": (3, 41, 83, 517), "燠": (0, 100, 4, 530), "澳": (6, 217, 244, 547)}


def rice(base, k, a, b, top):
    p = base[k]
    x = p[a][0]
    u = p[b][0]
    base[k] = section(p, b, a) + [
        (x - 8, top - 11, 0),
        (x - 4, top, 1),
        (x + 8, top + 8, 0),
        (u + 4, top - 16, 1),
        (u + 7, top - 21, 0),
    ]


# The interior of 囱 is appreciably heavier than a reduced standalone 夂.
# Keep the frame; these coordinates describe only its two crossing strokes.
WINDOW = [
    [
        (576, 166, 1),
        (545, 107, 0),
        (511, 69, 1),
        (572, 37, 0),
        (610, 5, 1),
        (627, -32, 0),
        (596, -42, 1),
        (578, -47, 0),
        (555, -23, 1),
        (486, 44, 1),
        (417, -23, 0),
        (345, -42, 1),
        (323, -44, 0),
        (342, -30, 1),
        (410, 8, 0),
        (459, 68, 1),
        (409, 124, 1),
        (357, 82, 0),
        (341, 85, 1),
        (336, 89, 0),
        (350, 103, 1),
        (411, 166, 0),
        (432, 221, 1),
        (435, 246, 0),
        (447, 245, 1),
        (489, 231, 0),
        (491, 218, 1),
        (493, 211, 0),
        (466, 183, 1),
        (516, 190, 0),
        (544, 201, 1),
        (561, 206, 0),
        (594, 181, 1),
        (604, 173, 0),
    ],
    [(482, 94, 1), (516, 144, 0), (520, 159, 1), (451, 153, 1), (427, 139, 1), (455, 122, 0)],
]


LOCAL_FORMS = set("望廒微异纛蜈魃瘟毒碡犟窗璁沉霻茎")


def local_form(char, base, removed, suffix, source):
    """Retain the glyph's own stroke weight at tight component boundaries."""
    if char in "窗璁":
        removed.add(0 if char == "窗" else 2)
        for part in WINDOW:
            if char == "窗":
                suffix.append([(x + 20, y * 0.91 + 16, b) for x, y, b in part])
            else:
                suffix.append([(x * 0.86 + 246, y * 0.85 + 310, b) for x, y, b in part])
    if char == "茎":
        # The lower part of 痉 has the same height, so move it without scaling.
        removed.update((0, 1, 2))
        suffix.extend([(x - 124, y + 4, b) for x, y, b in part] for part in source("痉")[3:])
    if char == "犟":
        base[1] = section(base[1], 81, 36) + [
            (527, 596, 1),
            (517, 581, 0),
            (500, 597, 1),
            (480, 637, 0),
            (461, 732, 1),
            (459, 751, 0),
            (510, 728, 1),
            (735, 760, 1),
            (762, 774, 0),
            (824, 723, 1),
            (828, 713, 0),
            (801, 694, 1),
            (779, 638, 1),
            (815, 606, 0),
            (756, 604, 1),
        ]
        suffix.append([(537, 634, 1), (717, 652, 1), (731, 716, 1), (527, 693, 1)])
    if char == "沉":
        base[4] = (
            section(base[4], 40, 21)
            + [(433, 372, 0), (492, 349, 1), (576, 359, 0), (628, 378, 1), (647, 384, 0), (691, 350, 1)]
            + section(base[5], 66, 40)
            + [(605, 329, 1), (506, 312, 1)]
        )
        removed.add(5)
    if char == "毒":
        base[0] = section(base[0], 94, 72)
        base[1] = section(base[1], 12, 0) + section(base[3], 0, 7)
        base[2] = section(base[2], 0, 13) + section(base[4], 11, 0)
        removed.update((3, 4))
        suffix.extend([fit(source("母")[0], box) for box in [(445, 208, 563, 296), (424, 67, 536, 135)]])
    if char == "碡":
        base[3] = section(base[3], 82, 70)
        base[4] = section(base[4], 0, 2) + section(base[5], 6, 10)
        base[7] = section(base[7], 12, 0) + section(base[6], 10, 0)
        removed.update((5, 6))
        suffix.extend([fit(source("母")[0], box) for box in [(621, 224, 719, 288), (598, 93, 698, 149)]])
    if char == "魃":
        # Join the folded bar of 又 to the left sweep. Keep the two
        # original diagonals and let the right-falling stroke start freely.
        sweep, legs = base[0], base[1]
        base[0] = (
            section(sweep, 6, 4)
            + [
                (736, 346, 0),
                (775, 362, 1),
                (788, 369, 0),
                (806, 359, 1),
                (845, 335, 0),
                (842, 328, 1),
                (834, 315, 0),
            ]
            + section(legs, 81, 50)
            + [(751, 245, 0), (766, 309, 1), (763, 315, 0), (750, 311, 1), (697, 296, 0), (660, 300, 1)]
        )
        removed.add(1)
    if char == "霻":
        # Open the six counters of 曲 without scaling its outer strokes.
        for i in range(10, 16):
            left, bottom, right, top = bounds(base[i])
            base[i] = fit(base[i], (left - 4, bottom - 3, right + 4, top + 3))
        base[5] = [(x, y + (159 - y) * 0.16, flag) for x, y, flag in base[5]]
        base[6] = [
            (x, y + (9 if 36 <= i <= 49 else -5 if 25 <= i <= 31 else 0), flag)
            for i, (x, y, flag) in enumerate(base[6])
        ]
        base[7] = fit(base[7], (417, -63, 586, 2))
        base[8] = fit(base[8], (392, 24, 626, 86))
    if char == "望":
        removed.update(range(3))
        # 亡 and 月 stand close together above 王.
        base[3] = [(x + 26, y + 19, flag) for x, y, flag in base[3]]
        # Scale 月 as one unit. Inset both counters and move the inner
        # edges of the hook and the sloping stem with them.
        for i, part in enumerate(source("月")):
            scaled = []
            for j, (x, y, flag) in enumerate(part):
                dx = dy = 0
                if i == 0:
                    if 51 <= j <= 68:
                        dx = -min(9, (j - 51) * 1.2, (68 - j) * 2)
                    elif 70 <= j <= 85:
                        dx = min(7, (j - 70) * 1.2, (85 - j) * 1.2)
                    if 62 <= j <= 77:
                        dy = -5
                else:
                    dx = max(-9, min(7, (590 - x) * 0.075))
                    dy = (6 if j <= 14 else -6) if i == 1 else (6 if j <= 10 else -6)
                scaled.append((449 + (x - 205) * 0.70 + dx, 277 + (y + 145) * 0.53 + dy, flag))
            # The two consecutive on-curve points at the top of the fold
            # collapse onto one grid point at this scale.
            if i == 0:
                del scaled[16]
            suffix.append(scaled)
    if char == "廒":
        # Preserve the individual proportions of the three sloping bars.
        base[0] = (
            section(base[0], 25, 21)
            + [(467, 317, 1), (458, 231, 1)]
            + section(base[2], 0, 150)
            + [(423, 309, 1)]
        )
        removed.add(2)
    if char == "异":
        # Close the upper left of 巳 without resizing the original hook.
        p = base[1]
        base[1] = (
            section(p, 9, 73)
            + [(272, 654, 1), (260, 704, 0), (274, 713, 1), (299, 715, 0), (339, 704, 1)]
            + section(p, 119, 8)
        )
        suffix.append([(331, 573, 1), (540, 604, 1)] + section(p, 88, 101) + [(332, 666, 1)])
    if char == "微":
        # Bridge the two original legs, including the rising right tip.
        base[0] = (
            section(base[0], 35, 18)
            + [
                (359, 212, 0),
                (376, 214, 1),
                (399, 214, 0),
                (418, 208, 1),
                (467, 213, 0),
                (491, 225, 1),
                (504, 233, 0),
                (526, 221, 1),
                (553, 207, 0),
                (554, 197, 1),
            ]
            + section(base[3], 44, 22)
            + [(494, 189, 1), (425, 177, 1)]
        )
        removed.add(3)
    if char == "纛":
        # Use the original wide crossbar and short sides. Two joined
        # counters leave room for the dots without stretching 母.
        base[5] = section(base[5], 74, 59)
        base[6] = [(404, 354, 1), (596, 379, 1), (615, 416, 1), (419, 398, 1)]
        base[7] = [(430, 431, 1), (620, 448, 1), (629, 497, 1), (444, 476, 1)]
        removed.update((8, 9))
        # Omit the tiny handles at the tip that coincide on this grid.
        for box in [(467, 446, 534, 473), (453, 374, 519, 396)]:
            dot = fit(source("母")[0], box)
            suffix.append([pt for i, pt in enumerate(dot) if i not in (4, 6, 20)])
    if char == "瘟":
        p = base[6]
        base[6] = [(502, 358, 1), (714, 384, 1)] + section(p, 16, 28) + section(p, 0, 3)
        suffix.append([(500, 324, 1)] + section(p, 4, 13) + [(715, 347, 1)])
    if char == "蜈":
        # Preserve the width of the original mouth and lower arms.
        base[3] = section(base[3], 116, 30) + [
            (535, 318, 1),
            (510, 316, 0),
            (481, 342, 1),
            (477, 352, 0),
            (497, 355, 1),
            (655, 370, 0),
            (768, 398, 1),
            (792, 402, 0),
            (830, 377, 1),
            (853, 355, 0),
            (823, 352, 1),
            (646, 337, 1),
            (682, 317, 0),
            (677, 295, 1),
            (665, 245, 0),
            (658, 216, 1),
        ]
        removed.add(4)


def slash(x, y, r, t):
    """One short left-falling stroke, with a full shoulder and a fine tip."""
    return [
        (r - 67, t - 6, 1),
        (r - 63, t + 11, 0),
        (r - 22, t - 10, 1),
        (r + 19, t - 36, 0),
        (r - 7, t - 52, 1),
        (x + 98, y + 10, 0),
        (x + 10, y, 1),
        (x - 12, y - 1, 0),
        (x + 2, y + 10, 1),
        (r - 85, t - 58, 0),
    ]


LOCAL_WEIGHT = set("齄虞珊跚聚鄹氯致")


def local_weight(char, base, removed, suffix):
    """Rebuild only the differing strokes on the original component grid."""
    if char in "珊跚":
        k = 1 if char == "珊" else 2
        p = base[k]
        # Open the top between the middle stems. The short descending
        # hook at the foot of the second stem mirrors the outer hook.
        if char == "珊":
            head = [
                (518, 573, 1),
                (548, 586, 0),
                (597, 546, 1),
                (608, 534, 0),
                (591, 510, 1),
                (583, 488, 0),
                (582, 322, 1),
                (653, 329, 1),
                (658, 517, 0),
                (627, 565, 1),
                (619, 589, 0),
                (648, 584, 1),
                (688, 571, 1),
            ]
            hook = [
                (581, 85, 1),
                (580, 16, 0),
                (553, -28, 1),
                (544, -42, 0),
                (530, -27, 1),
                (481, 49, 1),
                (479, 58, 0),
                (505, 44, 1),
                (531, 30, 0),
                (534, 63, 1),
            ]
            base[k] = p[:18] + head + p[21:129] + hook + p[144:]
        else:
            head = [
                (551, 635, 1),
                (578, 646, 0),
                (635, 608, 1),
                (650, 599, 0),
                (632, 569, 1),
                (624, 546, 0),
                (624, 363, 1),
                (695, 370, 1),
                (700, 568, 0),
                (667, 626, 1),
                (658, 649, 0),
                (683, 646, 1),
                (726, 632, 1),
            ]
            hook = [
                (624, 89, 1),
                (621, 29, 0),
                (600, -12, 1),
                (589, -31, 0),
                (574, -13, 1),
                (526, 50, 1),
                (522, 62, 0),
                (550, 48, 1),
                (572, 36, 0),
                (575, 60, 1),
            ]
            base[k] = p[:18] + head + p[23:137] + hook + p[152:]
        removed.add(k + 2)
    if char in "聚鄹":
        # Spread the first stroke beneath 取. Retain the original central
        # stem and let the two left strokes fan out towards the foot.
        if char == "聚":
            removed.update((0, 8))
            p = base[5]
            base[5] = (
                section(p, 10, 38)
                + [
                    (328, 218, 0),
                    (194, 217, 1),
                    (154, 218, 0),
                    (190, 229, 1),
                    (462, 280, 0),
                    (551, 328, 1),
                    (595, 354, 0),
                    (611, 341, 1),
                    (699, 296, 0),
                    (659, 289, 1),
                    (595, 281, 0),
                    (481, 252, 1),
                ]
                + section(p, 2, 9)
                + [
                    (505, 169, 1),
                    (526, 145, 0),
                    (556, 115, 1),
                    (657, 179, 0),
                    (684, 235, 1),
                    (693, 247, 0),
                    (720, 235, 1),
                    (776, 201, 0),
                    (751, 191, 1),
                    (678, 165, 0),
                    (576, 98, 1),
                    (697, -2, 0),
                    (926, -65, 1),
                    (960, -76, 0),
                    (921, -84, 1),
                    (773, -112, 0),
                    (735, -90, 1),
                    (644, -38, 0),
                    (502, 114, 1),
                ]
            )
            suffix.extend([slash(130, 62, 374, 196), slash(69, -101, 402, 93)])
        else:
            removed.add(5)
            p = base[4]
            base[4] = (
                section(p, 80, 114)
                + [
                    (250, 234, 0),
                    (159, 233, 1),
                    (135, 235, 0),
                    (162, 244, 1),
                    (355, 278, 0),
                    (478, 339, 1),
                    (493, 346, 0),
                    (523, 327, 1),
                    (568, 298, 0),
                    (541, 294, 1),
                    (482, 286, 0),
                    (398, 264, 1),
                ]
                + section(p, 1, 11)
                + [
                    (418, 128, 1),
                    (451, 113, 0),
                    (470, 103, 1),
                    (518, 160, 0),
                    (534, 216, 1),
                    (542, 233, 0),
                    (568, 216, 1),
                    (610, 184, 0),
                    (592, 172, 1),
                    (562, 156, 0),
                    (492, 91, 1),
                    (605, 34, 0),
                    (624, -26, 1),
                    (638, -82, 0),
                    (608, -72, 1),
                    (590, -68, 0),
                    (553, -20, 1),
                    (488, 46, 0),
                    (415, 89, 1),
                ]
            )
            suffix.extend([slash(121, 80, 316, 216), slash(81, -64, 334, 115)])
    if char == "氯":
        # Only the top of 录 differs; keep the water strokes and hook.
        base[1] = section(base[1], 78, 183) + [
            (365, 231, 1),
            (375, 288, 1),
            (238, 267, 1),
            (218, 262, 0),
            (193, 290, 1),
            (189, 296, 0),
            (211, 299, 1),
            (380, 324, 1),
            (389, 370, 1),
            (220, 348, 1),
            (199, 347, 0),
            (176, 372, 1),
            (173, 381, 0),
            (209, 382, 1),
            (379, 409, 1),
            (409, 423, 0),
            (449, 389, 1),
            (463, 375, 0),
            (449, 362, 1),
            (424, 333, 0),
            (408, 239, 1),
        ]
        removed.add(2)
    if char == "致":
        # Join the falling stroke to the horizontal of 攵 rather than
        # copying the standalone radical at a reduced width.
        p = base[1]
        base[1] = (
            section(p, 97, 21)
            + [(538, 364, 1)]
            + section(p, 37, 71)
            + [
                (776, 475, 0),
                (869, 509, 1),
                (906, 521, 0),
                (966, 478, 1),
                (985, 459, 0),
                (952, 455, 1),
                (793, 443, 1),
                (839, 421, 0),
                (822, 397, 1),
            ]
        )
        base[2] = section(base[2], 0, 14) + [(609, 416, 1)]
    if char == "齄":
        # Keep 木 and the upper two counters. Separate 日 from the foot.
        p = base[1]
        base[1] = (
            [(596, 32, 1)]
            + section(p, 2, 32)
            + [(836, 53, 1), (834, 37, 0), (813, 40, 1), (795, 45, 1), (636, 26, 1), (621, 14, 0), (607, 18, 1)]
        )
        # Open up the lower counter and taper the separate final horizontal.
        base[3] = [(x, y - 19 if i >= 4 else y, flag) for i, (x, y, flag) in enumerate(base[3])]
        base[2] = [
            (487, -36, 1),
            (662, -32, 0),
            (842, -9, 1),
            (872, -4, 0),
            (894, -15, 1),
            (954, -39, 0),
            (952, -53, 1),
            (950, -63, 0),
            (924, -61, 1),
            (741, -53, 0),
            (542, -78, 1),
            (514, -82, 0),
            (478, -52, 1),
            (462, -37, 0),
        ]
    if char == "虞":
        # Centre 口 over the stem of 天; translate its counter with it.
        for k in (2, 3):
            base[k] = [(x - 43, y, flag) for x, y, flag in base[k]]
        # Extend the original right arm from the central stroke of 天.
        p = base[0]
        base[0] = (
            p[:135]
            + [
                (624, 31, 1),
                (760, -65, 0),
                (905, -115, 1),
                (934, -130, 0),
                (893, -136, 1),
                (756, -149, 0),
                (722, -128, 1),
                (691, -115, 0),
                (562, 5, 1),
            ]
            + p[136:]
        )
        base[0] = section(base[0], 110, 29) + [
            (440, 110, 1),
            (420, 112, 0),
            (397, 135, 1),
            (397, 143, 0),
            (426, 143, 1),
            (595, 155, 0),
            (692, 175, 1),
            (718, 181, 0),
            (758, 151, 1),
            (772, 136, 0),
            (740, 137, 1),
            (566, 124, 1),
            (585, 110, 0),
            (572, 66, 1),
        ]
        removed.update((1, 4))


def mainland_forms(font: TTFont) -> dict[str, Outline]:
    """Return only the variants, separately from any output format or cmap."""
    cmap = font.getBestCmap()

    def source(char):
        return contours(font, cmap[ord(char)])

    edits = stroke_recipes()
    feet = foot_recipes()
    grass = grass_recipes()
    moons = moon_recipes()
    rain = rain_recipes()
    dot_template = source("雾")[4]
    ice = {row[0]: row[1:] for row in ICE}
    dots = {}
    for row in Path(__file__).with_name("dots.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        char, *values = row.split()
        dots[char] = tuple(map(int, values))
    forms = {}
    for char in sorted(
        edits.keys()
        | feet.keys()
        | grass.keys()
        | ice.keys()
        | moons.keys()
        | BONE.keys()
        | dots.keys()
        | rain.keys()
        | HORN.keys()
        | JI_LEGS.keys()
        | YELLOW.keys()
        | FALLING.keys()
        | PERSON.keys()
        | set("痊醛")
        | COMPONENTS.keys()
        | {"壳"}
        | LOCAL_FORMS
        | KING.keys()
        | RICE.keys()
        | FRIEND.keys()
        | FOLD.keys()
        | AO.keys()
        | INNER.keys()
        | WOOD.keys()
        | STRONG.keys()
        | LOCAL_WEIGHT
        | SOU.keys()
        | BARS.keys()
        | BLADE.keys()
        | REVERSE.keys()
    ):
        # All components address original contour indices, even when combined.
        base = source(char)
        removed = set()
        prefix = []
        suffix = []
        if char in edits:
            edit_strokes(base, edits[char], removed, suffix, source)
        if char in LOCAL_FORMS:
            local_form(char, base, removed, suffix, source)
        if char in RICE:
            rice(base, *RICE[char])
        if char in FRIEND:
            suffix.append(friend(base, *FRIEND[char]))
        if char in KING:
            king(base, *KING[char])
        if char in BLADE:
            index, start, target = BLADE[char]
            base[index] = base[index][start:]
            dot = source("户")[0]
            suffix.append(fit([(-x, y, f) for x, y, f in reversed(dot)], target))
        if char in BARS:
            horizontal_head(base, *BARS[char])
            if char in TAILS:
                k, a, b, x, w, y = TAILS[char]
                offset = BARS[char][-1]
                extend_stem(base, k, a - offset, b - offset, x, w, y)
        if char in AO:
            removed.update(ao(base, *AO[char]))
            if char == "敖":
                # Keep the existing contour order for the standalone form.
                suffix.append(base[0])
                removed.add(0)
        if char in INNER:
            removed.update(inner(base, *INNER[char]))
        if char in WOOD:
            removed.update(wood(base, *WOOD[char]))
        if char in STRONG:
            suffix.append(strong(base, *STRONG[char]))
        if char in LOCAL_WEIGHT:
            local_weight(char, base, removed, suffix)
        if char == "壳":
            removed.add(0)
            base[1] = fit(base[1], (217, -98, 865, 320))
        if char in FOLD:
            fold(base, *FOLD[char])
        if char in SOU:
            removed.update(sou(base, *SOU[char]))
        if char in COMPONENTS:
            indices, template, count, target = COMPONENTS[char]
            donor = source(template)[:count]
            removed.update(indices)
            left, bottom, right, top = bounds(pt for contour in donor for pt in contour)
            x, y, X, Y = target
            for part in donor:
                suffix.append(
                    [
                        (
                            x + (u - left) * (X - x) / (right - left),
                            y + (v - bottom) * (Y - y) / (top - bottom),
                            flag,
                        )
                        for u, v, flag in part
                    ]
                )
        if char in REVERSE:
            first_slash(base, *REVERSE[char])
        if char in FALLING:
            falling_head(base, *FALLING[char])
        if char in YELLOW:
            yellow(char, base, removed)
        if char in PERSON:
            i = PERSON[char]
            if char in PERSON_CAP:
                start, end, cap = PERSON_CAP[char]
                base[i] = section(base[i], start, end) + cap
            else:
                base[i] = fit(source("合")[0], bounds(base[i]))
        if char == "痊":
            base[0] = (
                base[0][:145]
                + [
                    (558, 460, 0),
                    (550, 481, 0),
                    (560, 488, 1),
                    (580, 499, 0),
                    (625, 472, 0),
                    (640, 453, 1),
                    (639, 446, 0),
                ]
                + base[0][165:]
            )
        if char == "醛":
            base[1] = (
                base[1][:145]
                + [
                    (598, 440, 0),
                    (595, 455, 0),
                    (600, 467, 1),
                    (612, 479, 0),
                    (662, 450, 0),
                    (668, 437, 1),
                    (668, 428, 0),
                ]
                + base[1][160:]
            )
        if char in HORN:
            extend_stem(base, *HORN[char])
        if char in JI_LEGS:
            removed.add(join_legs(char, base, *JI_LEGS[char]))
        if char in rain:
            rain_dots(char, base, rain[char], dot_template, suffix)
        if char in dots:
            index, start, end, *target = dots[char]
            if start < 0:
                removed.add(index)
            else:
                base[index] = section(base[index], start, end)
            suffix.append(fit(source("户")[0], target))
        if char in grass:
            donor, indices, target = grass[char]
            removed.update(indices)
            # In these glyphs the right half shares a stroke with the body.
            if char == "蕶":
                base[0] = section(base[0], 80, 280)
            if char == "孽":
                base[1] = base[1][:60] + [(617, 609, 0)] + base[1][125:]
            if char == "蘩":
                base[0] = base[0][:143] + [(626, 598, 0)]
            # The head is the highest contour of the donor unless the table names another one.
            donor, _, index = donor.partition(".")
            strokes = source(donor)
            head = strokes[int(index)] if index else max(strokes, key=lambda p: bounds(p)[3])
            prefix.append(grass_head(char, head, target))
        if char in ice:
            indices, donor, (dot, rise), hi, lo = ice[char]
            removed.update(indices)
            strokes = source(donor)
            suffix.extend([fit(strokes[dot], hi), fit(strokes[rise], lo)])
        if char in moons:
            removed.update(fix_moons(base, moons[char]))
        if char in BONE:
            holes, fr = BONE[char]
            removed.update(holes)
            suffix.extend(frame(*fr))
        if not removed.issubset(range(len(base))):
            raise ValueError(f"Bad contour index for {char}")
        glyph = snap(prefix + [p for i, p in enumerate(base) if i not in removed] + suffix)
        for leg in feet.get(char, ()):
            stand(glyph, *leg)
        forms[char] = snap(glyph)
    return forms
