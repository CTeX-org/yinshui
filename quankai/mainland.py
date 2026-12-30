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

# Outer contour and endpoints of the removed stroke, inner contour and slice,
# then the two stroke origins, length and weight. A glyph may have several moons.
MOON = {
    "骸": [(2, 0, 17, 3, 0, 12, (261, 205, 248, 94, 115, 43))],
    "骱": [(2, 108, 123, 3, 0, 13, (208, 210, 195, 98, 113, 42))],
    "骰": [(0, 0, 15, 1, 0, 13, (223, 204, 209, 94, 112, 42))],
    "骷": [(0, 0, 18, 1, 0, 11, (239, 205, 226, 94, 115, 43))],
    "骶": [(6, 28, 37, 8, 0, 15, (218, 276, 202, 176, 87, 38))],
    "骺": [(2, 28, 38, 4, 0, 12, (249, 257, 236, 163, 88, 36))],
    "髁": [(8, 0, 16, 9, 0, 12, (214, 192, 198, 83, 114, 42))],
    "髀": [(8, 0, 17, 9, 0, 13, (224, 191, 211, 83, 115, 42))],
    "髂": [(6, 0, 17, 7, 0, 12, (195, 192, 178, 84, 102, 41))],
    "髑": [(7, 0, 15, 8, 0, 11, (236, 187, 223, 80, 113, 42))],
    "骨": [(0, 0, 16, 1, 0, 14, (378, 235, 367, 104, 171, 49))],
    "滑": [(3, 0, 10, 4, 7, 20, (502, 196, 495, 83, 148, 46))],
    "骼": [(4, 0, 18, 5, 0, 12, (213, 209, 200, 99, 114, 43))],
    "髓": [
        (5, 0, 17, 6, 0, 11, (204, 211, 190, 101, 109, 43)),
        (1, 61, 71, 2, 3, 14, (680, 222, 669, 144, 109, 36)),
    ],
    "猾": [(4, 68, 76, 5, 7, 20, (575, 200, 564, 82, 142, 46))],
}


def fix_moons(base, edits):
    # Splice both horizontals into the left stem before removing any contours.
    removed = set()
    for k, first, last, inner, start, end, geometry in edits:
        outer, counter = base[k], base[inner]
        x, y, x2, y2, width, weight = geometry
        base[k] = (
            outer[last:]
            + outer[: first + 1]
            + counter[start : end + 1]
            + stroke(x, y, width, weight)
            + stroke(x2, y2, width + 4, weight)
        )
        removed.add(inner)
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


def mainland_forms(font: TTFont) -> dict[str, Outline]:
    """Return only the variants, separately from any output format or cmap."""
    cmap = font.getBestCmap()

    def source(char):
        return contours(font, cmap[ord(char)])

    grass = grass_recipes()
    ice = {row[0]: row[1:] for row in ICE}
    forms = {}
    for char in sorted(grass.keys() | ice.keys() | MOON.keys() | BONE.keys()):
        # All components address original contour indices, even when combined.
        base = source(char)
        removed = set()
        prefix = []
        suffix = []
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
        if char in MOON:
            removed.update(fix_moons(base, MOON[char]))
            if char in ("骶", "骺"):
                removed.add(MOON[char][0][0] + 1)  # Both strokes touch the right stem.
        if char in BONE:
            holes, fr = BONE[char]
            removed.update(holes)
            suffix.extend(frame(*fr))
        if not removed.issubset(range(len(base))):
            raise ValueError(f"Bad contour index for {char}")
        forms[char] = prefix + [p for i, p in enumerate(base) if i not in removed] + suffix
    return {c: [[(round(x), round(y), b) for x, y, b in p] for p in ps] for c, ps in forms.items()}
