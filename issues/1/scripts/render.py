"""Render every test PDF with each renderer and report what the hinting changes.

Run in work/ after typeset.sh. Writes work/png/<engine>-<font>-<renderer>-<dpi>.png and prints a table:

  differs   share of the inked pixels that differ from the reference rendering by more than 8 grey levels.
            The reference is the font without hinting; for the Source Han OTF it is the same OTF with its
            CFF hints removed.
  dark      share of the inked pixels that are darker than 75% grey. A stroke that sits on the pixel grid
            is rendered as dark pixels, one that straddles two rows or columns as two grey ones.
  ink       total ink relative to the font without hinting. Far above 100% means the strokes were thickened.
"""

import itertools
import subprocess
import sys

import numpy as np
import pymupdf
import pypdfium2
from PIL import Image

DPIS = (96, 144)
ENGINES = ("xelatex", "lualatex")
FAMILIES = ("Song", "Hei")
VARIANTS = ("none", "gasp", "chl", "chlnf", "tta", "ffi", "cff", "cff0")
REFERENCE = {"gasp": "none", "chl": "none", "chlnf": "none", "tta": "none", "cff": "cff0"}


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def poppler(pdf, out, dpi):
    run("pdftoppm", "-r", dpi, "-gray", "-png", "-singlefile", pdf, out[:-4])


def poppler_cairo(pdf, out, dpi):
    run("pdftocairo", "-r", dpi, "-gray", "-png", "-singlefile", pdf, out[:-4])


def poppler_hinting(pdf, out, dpi):
    run("./poppler-hinting", pdf, out, dpi, 1)


def mupdf(pdf, out, dpi):
    pymupdf.open(pdf)[0].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY).save(out)


def pdfium(pdf, out, dpi):
    pypdfium2.PdfDocument(pdf)[0].render(scale=dpi / 72, grayscale=True).to_pil().save(out)


def ghostscript(pdf, out, dpi, *extra):
    run("gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pnggray", f"-r{dpi}", "-dTextAlphaBits=4",
        "-dGraphicsAlphaBits=4", *extra, f"-sOutputFile={out}", pdf)  # fmt: skip


def ghostscript_nogridfit(pdf, out, dpi):
    ghostscript(pdf, out, dpi, "-dGridFitTT=0")


RENDERERS = {
    "poppler": poppler,
    "poppler-cairo": poppler_cairo,
    "mupdf": mupdf,
    "pdfium": pdfium,
    "ghostscript": ghostscript,
    "ghostscript-nogridfit": ghostscript_nogridfit,
    "poppler-hinting": poppler_hinting,
}


def load(path):
    return np.asarray(Image.open(path).convert("L"), dtype=np.float64)


def differs(a, b):
    inked = (a < 240) | (b < 240)
    return (np.abs(a - b) > 8).sum() / inked.sum() * 100


def dark(a):
    return (a <= 64).sum() / (a < 240).sum() * 100


def ink(a):
    return (255 - a).sum()


def main():
    print("PyMuPDF", pymupdf.VersionBind, "MuPDF", pymupdf.VersionFitz, "| PDFium", pypdfium2.PDFIUM_INFO)
    head = f"{'engine':9s}{'font':5s}{'renderer':22s}{'dpi':>4s}  "
    head += "differs: " + " ".join(f"{v:>6s}" for v in REFERENCE)
    head += "   dark: " + " ".join(f"{v:>6s}" for v in VARIANTS if v not in ("gasp", "chlnf"))
    head += "   ink: " + " ".join(f"{v:>6s}" for v in ("chl", "tta", "ffi", "cff"))
    print(head)
    for engine, family, (name, render), dpi in itertools.product(ENGINES, FAMILIES, RENDERERS.items(), DPIS):
        images = {}
        for variant in VARIANTS:
            out = f"png/{engine}-{family}-{variant}-{name}-{dpi}.png"
            render(f"pdf/{engine}-{family}-{variant}.pdf", out, dpi)
            images[variant] = load(out)
        row = f"{engine:9s}{family:5s}{name:22s}{dpi:4d}  "
        row += "         " + " ".join(f"{differs(images[v], images[r]):5.1f}%" for v, r in REFERENCE.items())
        row += "         " + " ".join(f"{dark(images[v]):5.1f}%" for v in VARIANTS if v not in ("gasp", "chlnf"))
        base = ink(images["none"])
        row += "        " + " ".join(f"{ink(images[v]) / base * 100:5.0f}%" for v in ("chl", "tta", "ffi", "cff"))
        print(row)
        sys.stdout.flush()


if __name__ == "__main__":
    main()
