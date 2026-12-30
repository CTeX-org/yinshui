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


def transforms(font: TTFont):
    if font["head"].unitsPerEm != 1024:
        raise ValueError("Expected TW-Kai design grid")
    glyf = font["glyf"]
    glyphs = font.getGlyphSet()
    for code, name in font.getBestCmap().items():
        if not (0x3400 <= code <= 0x4DBF or 0x4E00 <= code <= 0x9FFF or 0xF900 <= code <= 0xFAFF):
            continue
        glyph = glyf[name]
        if glyph.isComposite() or glyph.numberOfContours <= 0:
            raise ValueError(f"Unexpected Han glyph {name}")
        ink = StatisticsPen(glyphs)
        glyphs[name].draw(ink)
        transform = balance(chr(code), glyph, ink)
        if transform != Transform():
            yield chr(code), name, transform
