"""Compare the browser screenshots written by browsers.sh. Run in work/."""

import numpy as np
from PIL import Image

VARIANTS = ("none", "chl", "tta", "ffi", "cff", "cff0")
REFERENCE = {"chl": "none", "tta": "none", "cff": "cff0"}


def page(path):
    """The page is the block of columns and rows that are mostly pure white; the viewer around it is not."""
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64)
    grey = rgb.mean(axis=2)
    columns = np.nonzero((grey >= 254).mean(axis=0) > 0.4)[0]
    grey = grey[:, columns.min() : columns.max() + 1]
    rows = np.nonzero((grey >= 254).mean(axis=1) > 0.5)[0]
    coloured = (np.abs(rgb[..., 0] - rgb[..., 2]) > 6).sum()
    return grey[rows.min() : rows.max() + 1], coloured


for browser in ("chromium", "firefox"):
    images, coloured = {}, {}
    for variant in VARIANTS:
        images[variant], coloured[variant] = page(f"png/{browser}-Song-{variant}.png")
    line = f"{browser:9s} differs: "
    for variant, reference in REFERENCE.items():
        a, b = images[variant], images[reference]
        if a.shape != b.shape:
            line += f"{variant} n/a  "
            continue
        inked = (a < 240) | (b < 240)
        line += f"{variant} {(np.abs(a - b) > 8).sum() / inked.sum() * 100:5.1f}%  "
    line += " dark: "
    for variant in VARIANTS:
        a = images[variant]
        line += f"{variant} {(a <= 64).sum() / (a < 240).sum() * 100:5.1f}%  "
    line += f" coloured pixels: {int(max(coloured.values()))}"
    print(line)
