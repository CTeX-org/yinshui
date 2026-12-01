"""Compare the browser screenshots written by browsers.sh: fake bold against the emboldened file.

usage: browsers.py      run in the directory that holds png/

Prints, per browser, the share of the inked pixels of the page that differ between the two by more than 16 grey
levels, and the ink of each relative to the page without bold. Also writes png/<browser>-<mode>-page.png, the
page cut out of each screenshot."""

import numpy as np
from PIL import Image

MODES = ("now", "code", "file")


def page(path):
    """The page is the block of columns and rows that are mostly pure white; the viewer around it is not."""
    image = Image.open(path).convert("RGB")
    grey = np.asarray(image.convert("L"), dtype=np.float64)
    columns = np.nonzero((grey >= 254).mean(axis=0) > 0.25)[0]
    rows = np.nonzero((grey[:, columns.min() : columns.max() + 1] >= 254).mean(axis=1) > 0.5)[0]
    return image.crop((int(columns.min()), int(rows.min()), int(columns.max()) + 1, int(rows.max()) + 1))


for browser in ("chromium", "firefox"):
    pages = {}
    for mode in MODES:
        pages[mode] = page(f"png/{browser}-text-xelatex-{mode}.png")
        pages[mode].save(f"png/{browser}-{mode}-page.png")
    grey = {mode: np.asarray(pages[mode].convert("L"), dtype=np.float64) for mode in MODES}
    shapes = {grey[mode].shape for mode in MODES}
    line = f"{browser:9s} page {pages['now'].size}"
    if len(shapes) == 1:
        a, b = grey["code"], grey["file"]
        inked = (a < 240) | (b < 240)
        line += f"  code vs file differs {(np.abs(a - b) > 16).sum() / inked.sum() * 100:5.1f}%"
        base = (255 - grey["now"]).sum()
        line += "  ink: " + "  ".join(f"{mode} {(255 - grey[mode]).sum() / base * 100:5.1f}%" for mode in MODES)
    print(line)
