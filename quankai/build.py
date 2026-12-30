"""Build the single-region TrueType edition of Yinshui QuanKai."""

import argparse
import hashlib
from array import array
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from mainland import Outline, contours, mainland_forms

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = "535a4061443e1cc2ef9cb714653d536076aa73d239a391bf8b43d142a99b4724"
VERSION = "0.004"
POSTSCRIPT = "YinshuiQuanKai-Regular"


def rename(font: TTFont):
    table = font["name"]
    table.names = [r for r in table.names if r.nameID in (0, 7)]
    names = {
        1: "Yinshui QuanKai",
        2: "Regular",
        3: f"{VERSION};{POSTSCRIPT}",
        4: "Yinshui QuanKai Regular",
        5: f"Version {VERSION}",
        6: POSTSCRIPT,
        8: "CTeX-org",
        10: "Modified from TW-Kai (2026-12-28) by the Ministry of Digital Affairs, with selected mainland Chinese forms.",
        11: "https://github.com/CTeX-org/yinshui",
        13: "Licensed under the SIL Open Font License, Version 1.1.",
        14: "https://openfontlicense.org/",
    }
    for lang, labels in [(0x409, names), (0x804, {**names, 1: "饮水全楷", 2: "常规", 4: "饮水全楷"})]:
        for index, text in labels.items():
            table.setName(text, index, 3, 1, lang)
    font["head"].fontRevision = float(VERSION)
    font["OS/2"].achVendID = "CTEX"


def replace(font: TTFont, name: str, outline: Outline):
    glyf = font["glyf"]
    glyph = glyf[name]
    advance, top = font["vmtx"][name]
    origin = top + glyph.yMax
    points = []
    ends = []
    for contour in outline:
        points.extend(contour)
        ends.append(len(points) - 1)
    glyph.numberOfContours = len(ends)
    glyph.endPtsOfContours = ends
    glyph.coordinates = GlyphCoordinates([(round(x), round(y)) for x, y, _ in points])
    glyph.flags = array("B", [flag for _, _, flag in points])
    glyph.program.fromBytecode(b"")
    glyph.recalcBounds(glyf)
    # In TW-Kai the left side bearing equals xMin. Preserve both writing origins.
    font["hmtx"][name] = (font["hmtx"][name][0], glyph.xMin)
    font["vmtx"][name] = (advance, origin - glyph.yMax)


def verify(source: Path, target: Path, forms: dict[str, Outline]):
    with TTFont(source) as before, TTFont(target) as after:
        cmap = before.getBestCmap()
        if before.getGlyphOrder() != after.getGlyphOrder() or any(
            before.reader[tag] != after.reader[tag] for tag in ("cmap", "GSUB", "GPOS", "GDEF")
        ):
            raise ValueError("Character mapping, glyph order or layout changed")
        expected = {cmap[ord(c)] for c in forms}
        if {chr(u) for u, name in cmap.items() if name in expected} != forms.keys():
            raise ValueError("Shared glyph in edit set")
        for tag in ("hmtx", "vmtx"):
            for name, (advance, bearing) in before[tag].metrics.items():
                if name in expected:
                    a = before["glyf"][name]
                    b = after["glyf"][name]
                    bearing += b.xMin - a.xMin if tag == "hmtx" else a.yMax - b.yMax
                if after[tag][name] != (advance, bearing):
                    raise ValueError(f"{tag} origin or advance changed: {name}")
        # Compare untouched records without expanding the entire glyph table.
        src, dst = before.reader["glyf"], after.reader["glyf"]
        ls, lt = before["loca"].locations, after["loca"].locations
        for i, name in enumerate(before.getGlyphOrder()):
            changed = src[ls[i] : ls[i + 1]].rstrip(b"\0") != dst[lt[i] : lt[i + 1]].rstrip(b"\0")
            if changed != (name in expected):
                raise ValueError(f"Unexpected glyph delta: {name}")
        for char, outline in forms.items():
            if contours(after, cmap[ord(char)]) != outline:
                raise ValueError(f"Wrong outline for {char}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "cache/TW-Kai.ttf")
    parser.add_argument("--out", type=Path, default=ROOT / "tmp/quankai")
    args = parser.parse_args()
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != SOURCE_SHA256:
        parser.error("Expected TW-Kai.ttf from 2026-12-28; contour indices are version-specific")
    if args.out.resolve().is_relative_to((ROOT / "dist").resolve()):
        parser.error("Use a directory outside the release tree")
    args.out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=args.out) as folder:
        path = Path(folder) / f"{POSTSCRIPT}.ttf"
        with TTFont(args.source, recalcTimestamp=False) as font:
            cmap = font.getBestCmap()
            forms = mainland_forms(font)
            for char, outline in forms.items():
                replace(font, cmap[ord(char)], outline)
            rename(font)
            font.save(path)
        verify(args.source, path, forms)
        ofl = (ROOT / "OFL.txt").read_text(encoding="utf-8")
        license_text = ofl[ofl.index("This Font Software is licensed") :]
        (args.out / "OFL.txt").write_text(
            "Copyright (c) 2026 Ministry of Digital Affairs.\nYinshui QuanKai is a modified version of TW-Kai (https://data.gov.tw/dataset/5961).\n\n"
            + license_text,
            encoding="utf-8",
        )
        print(f"{path.replace(args.out / path.name)}: {len(forms)} revised characters")


if __name__ == "__main__":
    main()
