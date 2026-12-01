"""Render the bold text of each mode with several renderers and compare fake bold with the emboldened file.

usage: render.py DPI...      run in the directory that holds pdf/ (written by typeset.sh); writes png/

For XeLaTeX and LuaLaTeX, "code" (fake bold: the viewer fills the glyph and strokes its outline) and "file"
(the emboldened font file) ask for the same shape in two ways. Printed per renderer and resolution:

  differs  share of the inked pixels that differ between the two by more than 16 grey levels
  ink      ink of each relative to the regular weight ("now")
"""

import subprocess
import sys

import numpy as np
import pymupdf
import pypdfium2
from PIL import Image


def run(*args):
    subprocess.run([str(a) for a in args], check=True)


def poppler(pdf, out, dpi):
    run("pdftoppm", "-r", dpi, "-gray", "-png", "-singlefile", pdf, out[:-4])


def poppler_cairo(pdf, out, dpi):
    run("pdftocairo", "-r", dpi, "-gray", "-png", "-singlefile", pdf, out[:-4])


def mupdf(pdf, out, dpi):
    pymupdf.open(pdf)[0].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY).save(out)


def pdfium(pdf, out, dpi):
    pypdfium2.PdfDocument(pdf)[0].render(scale=dpi / 72, grayscale=True).to_pil().save(out)


def ghostscript(pdf, out, dpi):
    run("gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pnggray", f"-r{dpi}", "-dTextAlphaBits=4",
        "-dGraphicsAlphaBits=4", f"-sOutputFile={out}", pdf)  # fmt: skip


RENDERERS = {
    "poppler": poppler,
    "poppler-cairo": poppler_cairo,
    "mupdf": mupdf,
    "pdfium": pdfium,
    "ghostscript": ghostscript,
}
ENGINES = {"xelatex": ("now", "code", "file"), "lualatex": ("now", "code", "file")}
ENGINES |= {"pdflatex": ("now", "file"), "latex": ("now", "file"), "uplatex": ("now", "file")}


def load(path):
    return np.asarray(Image.open(path).convert("L"), dtype=np.float64)


def main():
    print("PyMuPDF", pymupdf.VersionBind, "MuPDF", pymupdf.VersionFitz, "| PDFium", pypdfium2.PDFIUM_INFO)
    for dpi in (int(a) for a in sys.argv[1:]):
        for body in ("line", "text"):
            for engine, modes in ENGINES.items():
                for name, render in RENDERERS.items():
                    images = {}
                    for mode in modes:
                        out = f"png/{body}-{engine}-{mode}-{name}-{dpi}.png"
                        render(f"pdf/{body}-{engine}-{mode}.pdf", out, dpi)
                        images[mode] = load(out)
                    row = f"{dpi:4d} dpi {body:5s}{engine:9s}{name:14s}"
                    if "code" in images:
                        a, b = images["code"], images["file"]
                        inked = (a < 240) | (b < 240)
                        row += f" code vs file differs {(np.abs(a - b) > 16).sum() / inked.sum() * 100:5.1f}%"
                    base = (255 - images["now"]).sum()
                    row += "  ink: " + "  ".join(f"{m} {(255 - images[m]).sum() / base * 100:5.1f}%" for m in modes)
                    print(row)
                    sys.stdout.flush()


if __name__ == "__main__":
    main()
