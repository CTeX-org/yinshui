"""Count the glyphs whose contours overlap, in a regular font and in two emboldened copies of it.

usage: route_overlap.py REGULAR.ttf FIRST.ttf SECOND.ttf FIRST.npz SECOND.npz

The npz files come from defects.py --save; glyphs that either copy got wrong (more than 5% off the round-pen
shape) are left out. Contours overlap where the non-zero winding rule fills more than the even-odd rule; a glyph
counts if the difference is more than 2 square units. Also prints the size of that overlap per glyph."""

import sys

import numpy as np
import pathops
from fontTools.ttLib import TTFont


def main():
    paths = sys.argv[1:4]
    bad = set()
    for path in sys.argv[4:6]:
        bad |= {int(row[0]) for row in np.load(path)["data"] if row[1] + row[2] > 0.05}
    regular = TTFont(paths[0])
    order = regular.getGlyphOrder()
    indices = [i for i, name in enumerate(order) if i not in bad and regular["glyf"][name].numberOfContours > 0]
    print(f"glyphs compared: {len(indices)}")
    for path in paths:
        font = TTFont(path)
        glyph_set, names = font.getGlyphSet(), font.getGlyphOrder()
        overlaps = []
        for index in indices:
            outline = pathops.Path()
            glyph_set[names[index]].draw(outline.getPen(glyphSet=glyph_set))
            areas = []
            for rule in (pathops.FillType.WINDING, pathops.FillType.EVEN_ODD):
                filled = pathops.Path(outline)
                filled.fillType = rule
                try:
                    areas.append(abs(pathops.simplify(filled).area))
                except pathops.PathOpsError:
                    areas = None
                    break
            if areas:
                overlaps.append(areas[0] - areas[1])
        overlaps = np.array(overlaps)
        print(
            f"  {path.split('/')[-1]}: contours overlap in {(overlaps > 2).sum()} glyphs; "
            f"overlap per glyph in square units: median {np.median(overlaps):.0f}, largest {overlaps.max():.0f}"
        )


if __name__ == "__main__":
    main()
