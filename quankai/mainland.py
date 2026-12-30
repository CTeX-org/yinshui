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


# Fit each component as one outline, including all of its counters.
# Values are original contour indices, donor, donor contour count and destination.
COMPONENTS = {
    "毒": (range(5), "母", 5, (91, -170, 938, 357)),
    "碡": (range(3, 8), "母", 5, (412, -141, 964, 346)),
    "纛": (range(5, 10), "母", 5, (202, 326, 868, 502)),
    "衲": ((0, 1), "内", 1, (463, -107, 956, 627)),
    "枘": ((1, 2), "内", 1, (447, -140, 954, 632)),
    "蚋": ((3, 4, 5), "内", 1, (462, -116, 958, 620)),
    "述": ((0, 2, 3, 5), "术", 2, (341, 12, 885, 699)),
    "沭": ((0, 1, 2, 6), "术", 2, (281, -130, 922, 669)),
    "怵": ((0, 1, 2, 3), "术", 2, (318, -152, 978, 726)),
    "秫": ((1, 2, 3, 4), "术", 2, (394, -156, 990, 710)),
    "犟": (range(4), "强", 5, (164, 290, 866, 763)),
    "襁": ((1, 2, 3, 4), "强", 5, (424, -67, 968, 686)),
    "糨": ((1, 2, 3, 4), "强", 5, (388, -112, 970, 679)),
    "懊": (range(6), "奥", 7, (319, -119, 949, 721)),
    "澳": (range(3, 8), "奥", 7, (276, -134, 988, 762)),
    "噢": (range(2, 8), "奥", 7, (259, -135, 946, 747)),
    "燠": ((0, 1, 3, 5, 6, 7), "奥", 7, (389, -107, 960, 733)),
    "碌": ((0, 1, 4, 5, 6, 7), "录", 5, (415, -146, 966, 758)),
    "氯": ((0, 1, 2, 5, 7, 8), "录", 5, (88, -149, 560, 413)),
    "逯": ((0, 1, 3, 4, 6, 7), "录", 5, (374, 2, 899, 727)),
    "齄": (range(5), "查", 4, (497, -77, 960, 718)),
    "瘟": ((5, 6), "日", 3, (434, 200, 817, 494)),
    "沉": ((4, 5), "几", 1, (248, -54, 940, 355)),
    "微": ((0, 3), "几", 1, (259, -25, 564, 220)),
    "异": ((1,), "巳", 2, (257, 327, 793, 754)),
    "致": ((1, 2), "攵", 1, (405, -61, 980, 695)),
    "拐": (range(3), "另", 2, (423, -137, 951, 626)),
    "厩": ((0, 1, 2, 3, 5, 6), "既", 5, (292, -82, 968, 573)),
    "聚": ((0, 5, 8), "乑", 3, (97, -163, 935, 290)),
    "鄹": ((4, 5), "乑", 3, (91, -112, 639, 303)),
    "丽": ((0, 5), "一", 1, (148, 537, 928, 658)),
    "望": (range(3), "月", 3, (520, 296, 894, 737)),
    "珊": (range(1, 5), "册", 3, (329, -84, 980, 609)),
    "跚": (range(2, 6), "册", 3, (397, -65, 982, 673)),
    "虞": (range(5), "吴", 3, (276, -154, 926, 357)),
    "蜈": (range(3, 8), "吴", 3, (417, -109, 980, 678)),
    "窗": ((0,), "夂", 2, (331, -6, 668, 257)),
    "璁": ((2,), "夂", 2, (533, 267, 773, 520)),
    "呈": ((0,), "王", 1, (126, -84, 903, 374)),
    "郢": ((0,), "王", 1, (85, -6, 551, 412)),
    "程": ((1,), "王", 1, (384, -61, 973, 348)),
    "逞": ((1,), "王", 1, (381, 70, 861, 418)),
    "埕": ((0,), "王", 1, (357, -66, 962, 416)),
    "裎": ((1,), "王", 1, (407, -69, 982, 345)),
    "酲": ((8,), "王", 1, (469, -55, 933, 349)),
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


# The four junctions of the upper horizontal with the vertical stem.
BARS = {
    "丰": (0, 64, 86, 119, 151),
    "害": (0, 102, 119, 0, 19),
    "割": (0, 18, 35, 58, 78),
    "豁": (1, 14, 29, 54, 78),
    "瞎": (4, 18, 33, 56, 73),
    "耒": (0, 113, 133, 164, 192),
    "耙": (0, 110, 126, 161, 186),
    "耕": (0, 112, 128, 161, 188),
    "耗": (0, 110, 127, 160, 184),
    "耘": (0, 129, 146, 182, 206),
    "耔": (1, 83, 99, 131, 157),
    "耖": (0, 135, 153, 184, 210),
    "耜": (0, 114, 130, 164, 190),
    "耦": (5, 106, 125, 156, 183),
    "耩": (7, 100, 117, 145, 171),
    "耨": (2, 107, 122, 156, 183),
    "耠": (4, 175, 4, 26, 44),
    "耥": (5, 174, 4, 27, 44),
    "耱": (2, 184, 4, 27, 44),
    "耪": (3, 105, 121, 155, 183),
    "籍": (0, 30, 52, 73, 101),
    "藉": (0, 227, 0, 31, 58),
    "藕": (7, 214, 0, 31, 57),
}


def horizontal_head(base, index, a, b, c, d):
    p = base[index]
    left = bounds(section(p, a, b))[0]
    right = bounds(section(p, c, d))[2]
    y = p[a][1]
    h = p[d][1]
    t = p[b][1] - y
    base[index] = (
        section(p, d, a)
        + [
            (left + 46, y - 20, 1),
            (left + 24, y - 24, 0),
            (left, y + t * 0.22, 1),
            (left - 6, y + t * 0.51, 0),
            (left + 25, y + t * 0.55, 1),
        ]
        + section(p, b, c)
        + [
            (right - 60, h + t + 14, 1),
            (right - 33, h + t + 21, 0),
            (right, h + t * 0.62, 1),
            (right + 9, h + t * 0.10, 0),
            (right - 14, h + 7, 1),
        ]
    )


# Separate the dot from the long falling stroke and reverse its direction.
BLADE = {
    "刃": (0, 26, (188, 182, 316, 418)),
    "仞": (1, 26, (397, 163, 502, 357)),
    "忍": (0, 22, (191, 340, 288, 498)),
}


# A sloping stroke in 匕, taken from the same font's 它.
SPOON = {
    "匕": 0,
    "北": 1,
    "背": 3,
    "柴": 1,
    "乘": 2,
    "匙": 4,
    "疵": 1,
    "此": 1,
    "乖": 2,
    "花": 3,
    "化": 1,
    "冀": 9,
    "呢": 4,
    "妮": 4,
    "泥": 5,
    "尼": 2,
    "剩": 2,
    "些": 3,
    "靴": 5,
    "燕": 5,
    "紫": 1,
    "嘴": 7,
    "邶": 2,
    "坭": 1,
    "茈": 2,
    "呲": 1,
    "嵊": 3,
    "庀": 1,
    "怩": 4,
    "昵": 0,
    "牝": 1,
    "旎": 4,
    "砦": 1,
    "褙": 2,
    "觜": 6,
    "訾": 1,
    "髭": 2,
    "比": 1,
    "庇": 2,
    "屁": 3,
    "毗": 6,
    "批": 1,
    "仳": 2,
    "昆": 4,
    "皆": 4,
    "琵": 3,
    "毖": 5,
    "枇": 1,
    "吡": 3,
    "秕": 2,
    "偕": 5,
    "楷": 1,
    "揩": 4,
    "喈": 5,
    "混": 7,
    "棍": 4,
    "陛": 1,
    "鹿": 5,
    "砒": 3,
    "芘": 1,
    "蒈": 1,
    "狴": 3,
    "漉": 10,
    "妣": 3,
    "媲": 6,
    "琨": 4,
    "蚍": 4,
    "篦": 6,
    "舭": 5,
    "醌": 4,
    "貔": 3,
}

# Left side of 敖: extend the stem through the second bar, replacing the dot.
AO = {
    "敖": ((0, 1), (54, -108, 539, 713)),
    "傲": ((1, 2), (239, -100, 597, 688)),
    "熬": ((0,), (142, 52, 561, 714)),
    "嗷": ((2, 3), (285, -118, 561, 683)),
    "廒": ((0, 2), (266, -115, 585, 575)),
    "遨": ((0, 2), (286, 16, 649, 723)),
    "獒": ((2,), (130, 214, 521, 745)),
    "螯": ((0, 2), (121, 198, 536, 740)),
    "鏊": ((1,), (135, 282, 506, 772)),
    "聱": ((), (124, 310, 533, 777)),
}


def ao(parts):
    upper, lower = parts[:2]
    upper = section(upper, 107, 104) + [(352, 371, 1), (336, 269, 1)]
    lower = section(lower, 21, 161) + [(298, 260, 1), (306, 364, 1)]
    return upper + lower


# Reconnect the two sides of 臼 across the stem of 叟. Fit the whole group
# rather than scaling its individual counters independently.
SOU = {
    "叟": (range(4), (109, -152, 915, 725)),
    "嫂": ((0, 1, 4, 5), (408, -130, 986, 733)),
    "瘦": ((2, 3, 4, 5), (341, -164, 973, 540)),
    "搜": (range(4), (368, -141, 994, 714)),
    "艘": ((0, 1, 5, 6), (398, -158, 994, 698)),
    "嗖": ((0, 1, 4, 5), (315, -146, 963, 721)),
    "溲": (range(4), (268, -124, 971, 734)),
    "瞍": ((0, 1, 2, 3, 8), (357, -127, 954, 710)),
    "螋": (range(3, 7), (403, -81, 960, 775)),
}


def sou(source):
    stem, counter = source("叟")[:2]
    sides = fit(source("臼")[0], (142, 262, 796, 656))
    sides = [
        (x - round(max(0, x - 280) * 0.32) if i <= 22 or i >= 145 else x, y, f)
        for i, (x, y, f) in enumerate(sides)
    ]
    outline = (
        section(stem, 64, 20)
        + [(420, 302, 1)]
        + section(sides, 145, 25)
        + [(419, 326, 1)]
        + section(stem, 25, 60)
        + [(470, 331, 1)]
        + section(sides, 29, 143)
        + [(468, 308, 1)]
    )
    return [outline, counter]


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
        | COMPONENTS.keys()
        | {"壳"}
        | FOLD.keys()
        | SPOON.keys()
        | AO.keys()
        | SOU.keys()
        | BARS.keys()
        | BLADE.keys()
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
        if char in BLADE:
            index, start, target = BLADE[char]
            base[index] = base[index][start:]
            dot = source("户")[0]
            suffix.append(fit([(-x, y, f) for x, y, f in reversed(dot)], target))
        if char in BARS:
            horizontal_head(base, *BARS[char])
        if char in SPOON:
            i = SPOON[char]
            box = bounds(base[i]) if char != "舭" else (660, 26, 978, 665)
            base[i] = fit(source("它")[1], box)
        if char in AO:
            indices, target = AO[char]
            if char == "聱":
                base[0] = section(base[0], 93, 225)
            removed.update(indices)
            suffix.append(fit(ao(source("敖")), target))
        if char == "壳":
            removed.add(0)
            base[1] = fit(base[1], (217, -98, 865, 320))
        if char in FOLD:
            fold(base, *FOLD[char])
        if char in COMPONENTS or char in SOU:
            if char in SOU:
                indices, target = SOU[char]
                donor = sou(source)
            else:
                indices, template, count, target = COMPONENTS[char]
                donor = source(template)[:count]
            removed.update(indices)
            if char == "望":
                base[4] = fit(source("王")[0], (135, -108, 929, 263))
            if char in "窗璁":
                # A short, thick crossing dot in the enclosed form of 夂.
                donor[0] = (
                    donor[0][:3]
                    + [
                        (687, 140, 0),
                        (772, 32, 1),
                        (809, -52, 0),
                        (754, -71, 1),
                        (716, -75, 0),
                        (663, -15, 1),
                    ]
                    + donor[0][19:]
                )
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
