"""Does the bold text come out of the PDF intact? Compare the extracted text with what was typeset.

usage: extract.py PDF...      for the PDFs of body-line.tex

Prints, for pdftotext (Poppler) and for MuPDF, whether each of the two lines equals the original, and if not,
how many characters were added or lost."""

import subprocess
import sys

import pymupdf

EXPECTED = "前中后：永国我鬱，天地玄黄宇宙洪荒。"


def verdict(lines):
    out = []
    for line in lines[:2]:
        if line == EXPECTED:
            out.append("intact")
        else:
            spaces = line.count(" ")
            rest = line.replace(" ", "")
            out.append(
                f"{spaces} spaces added" + ("" if rest == EXPECTED else f", {len(rest) - len(EXPECTED):+d} characters")
            )
    return " / ".join(out)


for path in sys.argv[1:]:
    poppler = subprocess.run(["pdftotext", path, "-"], capture_output=True, text=True, check=True).stdout
    mupdf = pymupdf.open(path)[0].get_text()
    name = path.split("/")[-1]
    print(
        f"{name:26s} pdftotext: {verdict([l for l in poppler.splitlines() if l.strip()]):40s} MuPDF: {verdict([l for l in mupdf.splitlines() if l.strip()])}"
    )
