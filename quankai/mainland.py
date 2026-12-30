"""Mainland forms. Read only original TW-Kai contours, never an earlier edit."""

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
    head = fit(max(donor, key=lambda p: bounds(p)[3]), target)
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
    ("韵", (6, 7), "匀", (0, 1), (559, 331, 707, 426), (520, 124, 785, 288)),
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


def grass_recipes():
    rows = Path(__file__).with_name("grass.tsv").read_text(encoding="utf-8").splitlines()
    recipes = {}
    for row in rows[1:]:
        char, donor, ids, *target = row.split()
        if char in recipes:
            raise ValueError(f"Duplicate grass entry: {char}")
        recipes[char] = (donor, tuple(map(int, ids.split(","))), tuple(map(int, target)))
    return recipes


# Lower left and upper right dots of the rain component change direction.
RAIN = {
    "霸": (9, 10),
    "雹": (4, 5),
    "霍": (6, 7),
    "雷": (7, 8),
    "蕾": (6, 8),
    "擂": (7, 9),
    "霖": (4, 5),
    "零": (5, 6),
    "漏": (2, 4),
    "露": (8, 9),
    "霉": (8, 9),
    "霓": (3, 4),
    "懦": (3, 5),
    "糯": (4, 6),
    "霹": (7, 8),
    "蠕": (6, 7),
    "儒": (3, 5),
    "孺": (3, 5),
    "霜": (7, 8),
    "霞": (7, 8),
    "霄": (5, 6),
    "需": (3, 5),
    "雪": (3, 4),
    "雨": (1, 3),
    "震": (4, 5),
    "酃": (2, 3),
    "薷": (4, 7),
    "藿": (None, 9),
    "攉": (7, 8),
    "嚅": (4, 6),
    "嚯": (4, 5),
    "濡": (5, 7),
    "灞": (9, 7),
    "孀": (4, 10),
    "樗": (3, 5),
    "檑": (2, 4),
    "襦": (5, 6),
    "雩": (5, 6),
    "雯": (3, 4),
    "霆": (4, 5),
    "霈": (4, 5),
    "霏": (4, 5),
    "霎": (5, 6),
    "霪": (8, 9),
    "霰": (8, 9),
    "霾": (9, 10),
}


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
    "彪": (2, 37, 41, 1, 62, 70),
    "虎": (2, 38, 44, 1, 58, 66),
    "唬": (3, 21, 29, 4, 3, 14),
    "搋": (4, 32, 36, 3, 36, 46),
    "琥": (2, 26, 33, 3, 44, 54),
    "虢": (2, 26, 30, 3, 33, 44),
    "褫": (3, 21, 28, 4, 28, 39),
    "篪": (4, 27, 34, 5, 29, 36),
    "亮": (2, 26, 31, 5, 43, 52),
    "沿": (3, 26, 32, 6, 1, 12),
    "船": (6, 37, 44, 7, 3, 12),
}


def join_legs(base, left, a, b, right, c, d):
    p, q = base[left], base[right]
    base[left] = section(p, b, a) + section(q, d, c)
    return right


# Join the vertical of 由 to the horizontal immediately above it.
YELLOW = {
    "黄": (0, 20, 22, 2, 14, 16, 501, 47),
    "磺": (2, 32, 0, 4, 0, 3, 669, 40),
    "簧": (12, 35, 38, 3, 34, 38, 478, 44),
    "潢": (0, 5, 7, 4, 27, 31, 608, 41),
    "璜": (1, 35, 0, 5, 40, 42, 621, 40),
    "癀": (0, 22, 26, 1, 0, 2, 612, 38),
    "蟥": (11, 31, 34, 2, 30, 34, 634, 37),
}


def join_vertical(base, k, a, b, j, c, d, centre, width):
    p, q = base[k], base[j]

    def edge(path, i, j, x):
        x0, y0, _ = path[i]
        x1, y1, _ = path[j]
        return (x, y0 + (x - x0) * (y1 - y0) / (x1 - x0), 1)

    left, right = centre - width / 2, centre + width / 2
    base[k] = (
        section(p, b, a)
        + [edge(p, a, b, right), edge(q, c, d, right)]
        + section(q, d, c)
        + [edge(q, c, d, left), edge(p, a, b, left)]
    )
    return j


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
    "妊": (2, 95, 129, 114, 2.06),
    "恁": (0, 38, 81, 74),
    "荏": (3, 6, 47, 78),
    "衽": (1, 34, 82, 103),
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


PERSON = {"全": 0, "栓": 0, "拴": 0, "荃": 3, "筌": 5}


MOTHER = {"毒": (0, (91, -170, 938, 357)), "碡": (3, (412, -141, 964, 346)), "纛": (5, (202, 326, 868, 502))}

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


# Align the descent of the sheep radical with its central stem. Each group
# gives the two junctions on the lowest horizontal, and the next anchor.
SHEEP = {
    "差": (0, 0, 139, 153, 475, 225),
    "羞": (0, 0, 137, 146, 500, 248),
    "磋": (2, 0, 119, 130, 635, 227),
    "搓": (0, 0, 127, 140, 614, 239),
    "嗟": (2, 0, 120, 131, 545, 239),
    "嵯": (1, 33, 166, 179, 589, 231),
    "槎": (1, 89, 216, 227, 597, 223),
    "瘥": (0, 0, 140, 153, 598, 172),
    "蹉": (0, 179, 29, 41, 620, 242),
    "羌": (0, 0, 235, 246, 413, 205),
}


def sheep(base, k, left, right, last, cx, cy):
    p = base[k]
    # Bring both shoulders of the descending stroke towards the middle.
    start, end = section(p, left, right), section(p, last, left)
    while len(start) > 1 and start[-2][0] < cx + 36 and abs(start[-2][1] - cy) < 35:
        start.pop()
    start[-1] = (cx + 29, cy + 4, 1)
    start[0] = (cx - 33, cy - 2, 1)
    _, y, _ = end[0]
    base[k] = start + [(cx + 16, cy - (cy - y) * 0.51, 0)] + end[:-1] + [(cx - 45, cy - 26, 0)]


def mainland_forms(font: TTFont) -> dict[str, Outline]:
    """Return only the variants, separately from any output format or cmap."""
    cmap = font.getBestCmap()

    def source(char):
        return contours(font, cmap[ord(char)])

    grass = grass_recipes()
    moons = moon_recipes()
    ice = {row[0]: row[1:] for row in ICE}
    dots = {}
    for row in Path(__file__).with_name("dots.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        char, *values = row.split()
        dots[char] = tuple(map(int, values))
    forms = {}
    for char in sorted(
        grass.keys()
        | ice.keys()
        | moons.keys()
        | BONE.keys()
        | dots.keys()
        | RAIN.keys()
        | HORN.keys()
        | JI_LEGS.keys()
        | YELLOW.keys()
        | FALLING.keys()
        | PERSON.keys()
        | set("痊醛")
        | MOTHER.keys()
        | REVERSE.keys()
        | SHEEP.keys()
    ):
        # All components address original contour indices, even when combined.
        base = source(char)
        removed = set()
        prefix = []
        suffix = []
        if char in SHEEP:
            sheep(base, *SHEEP[char])
        if char in MOTHER:
            index, target = MOTHER[char]
            removed.update(range(index, index + 5))
            donor = source("母")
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
            removed.add(join_vertical(base, *YELLOW[char]))
        if char in PERSON:
            i = PERSON[char]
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
            removed.add(join_legs(base, *JI_LEGS[char]))
        if char == "藿":
            base[3] = section(base[3], 43, 0)
            suffix.append(fit(source("雾")[4], (302, 268, 377, 309)))
        if char in RAIN:
            for i in RAIN[char]:
                if i is not None:
                    left, b, r, t = bounds(base[i])
                    inset = round((r - left) * 0.095)
                    if i == RAIN[char][0] and char in "灞雹霉霓霰":
                        b += round((t - b) * 0.26)
                        inset += 7
                    base[i] = fit(source("雾")[4], (left + inset, b, r - inset, t))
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
            if char == "孽":
                base[1] = base[1][:60] + [(617, 609, 0)] + base[1][125:]
            if char == "蘩":
                base[0] = base[0][:143] + [(626, 598, 0)]
            prefix.append(grass_head(char, source(donor), target))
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
        forms[char] = prefix + [p for i, p in enumerate(base) if i not in removed] + suffix
    return {c: [[(round(x), round(y), b) for x, y, b in p] for p in ps] for c, ps in forms.items()}
