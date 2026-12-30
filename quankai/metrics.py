"""Measure within-font variation without changing outlines or font metrics."""

import csv
import statistics

from candidates import hanzi
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.statisticsPen import StatisticsPen
from fontTools.ttLib import TTFont

from build import POSTSCRIPT, ROOT

OUT = ROOT / "tmp/quankai"
ROWS = ("髂髑骨滑骼髓", "菌苛苦葵蕾莉")
FIELDS = ("ink", "midpoint", "top", "bottom", "height", "width")


def measure(path):
    """Integrate the actual outlines and normalize all distances to 1000/em."""
    with TTFont(path) as font:
        scale = 1000 / font["head"].unitsPerEm
        glyphs = font.getGlyphSet()
        cmap = font.getBestCmap()
        values = {}
        for char in hanzi():
            glyph = glyphs[cmap[ord(char)]]
            ink = StatisticsPen(glyphs)
            box = BoundsPen(glyphs)
            glyph.draw(ink)
            glyph.draw(box)
            left, bottom, right, top = box.bounds
            values[char] = tuple(
                scale * value
                for value in (ink.meanY, (bottom + top) / 2, top, bottom, top - bottom, right - left)
            )
        return values


def main():
    paths = {
        "tw": ROOT / "cache/TW-Kai-11512.1.ttf",
        "kai": OUT / f"{POSTSCRIPT}.ttf",
        "song": ROOT / "cache/YinshuiSong-Regular.ttf",
    }
    results = {label: measure(path) for label, path in paths.items()}
    with (OUT / "metrics.tsv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(["char", *(f"{label}_{field}" for label in paths for field in FIELDS)])
        for char in hanzi():
            writer.writerow([char, *(f"{v:.3f}" for table in results.values() for v in table[char])])
    print("Units: 1000/em. Positive means higher or larger. Columns:", *FIELDS)
    for label, table in results.items():
        print(label, "population SD:", *(f"{statistics.pstdev(col):.1f}" for col in zip(*table.values())))
        for row in ROWS:
            focus = row[2]
            peers = [table[c] for c in row if c != focus]
            delta = [value - statistics.mean(col) for value, col in zip(table[focus], zip(*peers))]
            print(label, row, focus, "vs other five:", *(f"{v:+.1f}" for v in delta))


if __name__ == "__main__":
    main()
