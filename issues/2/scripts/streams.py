"""How is the bold text painted? Print the start of the page content stream of each PDF.

usage: streams.py PDF...

Look for "2 Tr" with a line width "w" (fill and stroke: fake bold), or for the same glyph repeated with small
shifts (overprinting)."""

import sys

import pymupdf

for path in sys.argv[1:]:
    document = pymupdf.open(path)
    stream = b"".join(document.xref_stream(xref) for xref in document[0].get_contents()).decode("latin-1")
    stream = " ".join(stream.split())
    print(f"{path.split('/')[-1]}: {stream[:330]}")
