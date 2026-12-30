"""Optical adjustments in TW-Kai's native grid, after regional substitutions."""

from dataclasses import dataclass

from fontTools.pens.statisticsPen import StatisticsPen
from fontTools.ttLib import TTFont


@dataclass(frozen=True)
class Transform:
    sx: float = 1
    sy: float = 1
    dx: float = 0
    dy: float = 0

    def point(self, x, y):
        return round(x * self.sx + self.dx), round(y * self.sy + self.dy)


def limited(value, maximum):
    return min(maximum, max(-maximum, value))


def balance(char, glyph, ink):
    """Partially regularize ordinary boxes, not sparse characters or radicals."""
    width = glyph.xMax - glyph.xMin
    height = glyph.yMax - glyph.yMin
    if height < 610 or width < 485 or abs(ink.area) < 95000:
        return Transform()
    centre = (glyph.yMin + glyph.yMax) / 2
    # A sparse character should not grow to the size of a dense one. A tall,
    # narrow character can gain width without lengthening the vertical stems.
    density = limited((abs(ink.area) - 193000) / 86000, 1)
    sx = 1 + limited(0.42 * ((864 + 26 * density) / width - 1), 0.047)
    sy = 1 + limited(0.53 * ((849 + 25 * density) / height - 1), 0.055)
    dy = limited(0.56 * (294 - centre) + 0.19 * (291 - ink.meanY), 30)
    # Optical overrides for the two proof rows, after balancing their neighbours.
    if char == "骨":
        sx, sy, dy = 1.036, 0.942, -19
    elif char == "苦":
        sx, sy, dy = 1, 1.039, 5
    return Transform(sx, sy, (1 - sx) * 512, (1 - sy) * centre + dy)


# The balanced level-1 centroid is 0.283 em. Match Song (0.381 em),
# keeping a small side bearing even for the longest brush strokes.
def align(glyph, local):
    def axis(lo, hi, scale, offset, lower, upper, centre, target):
        lo, hi = lo * scale + offset, hi * scale + offset
        factor = min(1.104, (upper - lower) / max(1, hi - lo))
        shift = max(lower - factor * lo, min(target - centre * factor, upper - factor * hi))
        return scale * factor, offset * factor + shift

    sx, dx = axis(glyph.xMin, glyph.xMax, local.sx, local.dx, 12, 1012, 512, 512)
    sy, dy = axis(glyph.yMin, glyph.yMax, local.sy, local.dy, -110, 892, 290, 390)
    return Transform(sx, sy, dx, dy)


def transforms(font: TTFont, mixed: bool):
    if font["head"].unitsPerEm != 1024:
        raise ValueError("Expected TW-Kai design grid")
    glyf = font["glyf"]
    glyphs = font.getGlyphSet()
    for code, name in font.getBestCmap().items():
        if not (0x3400 <= code <= 0x4DBF or 0x4E00 <= code <= 0x9FFF or 0xF900 <= code <= 0xFAFF):
            if mixed and (
                0x2E80 <= code <= 0x2FDF or 0x3041 <= code <= 0x31FF or code in (0x3005, 0x3006, 0x3007)
            ):
                if glyf[name].numberOfContours:
                    yield chr(code), name, align(glyf[name], Transform())
            elif mixed and (0x3000 <= code <= 0x303F or 0xFF01 <= code <= 0xFF60 or chr(code) in "“”‘’…⋯—"):
                glyph = glyf[name]
                if not glyph.numberOfContours:
                    continue
                if chr(code) in "，。、；：！？":
                    # Mainland horizontal punctuation is left-aligned. Retain the
                    # original centred outlines for vertical substitution.
                    x, y = {
                        "，": (110, -95),
                        "。": (75, -61),
                        "、": (63, -26),
                        "；": (167, -61),
                        "：": (167, 28),
                        "！": (185, 0),
                        "？": (61, 0),
                    }[chr(code)]
                    yield chr(code), name, Transform(dx=x - glyph.xMin, dy=y - glyph.yMin)
                elif chr(code) in "…⋯—":
                    sx = 1024 / (glyph.xMax - glyph.xMin) if code == 0x2014 else 1
                    yield chr(code), name, Transform(sx, 1, 512 * (1 - sx), 390 - (glyph.yMin + glyph.yMax) / 2)
                else:
                    yield chr(code), name, Transform(dy=84)
            continue
        glyph = glyf[name]
        if glyph.isComposite() or glyph.numberOfContours <= 0:
            raise ValueError(f"Unexpected Han glyph {name}")
        ink = StatisticsPen(glyphs)
        glyphs[name].draw(ink)
        transform = balance(chr(code), glyph, ink)
        if mixed:
            transform = align(glyph, transform)
        if transform != Transform():
            yield chr(code), name, transform
