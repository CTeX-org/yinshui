"""Build the single-region TrueType edition of Yinshui QuanKai."""

import argparse
import copy
import hashlib
from array import array
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

if __package__:
    from .mainland import Outline, mainland_forms
    from .optical import transforms
else:
    from mainland import Outline, mainland_forms
    from optical import transforms

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = "535a4061443e1cc2ef9cb714653d536076aa73d239a391bf8b43d142a99b4724"
PROOF_VERSION = "0.007"
DEFAULT_STAGE = "mixed"
POSTSCRIPT = "YinshuiQuanKai-Regular"


def rename(font: TTFont, stage, version):
    if stage != "mixed":
        namesuffix = stage.title()
    else:
        namesuffix = ""
    table = font["name"]
    table.names = [r for r in table.names if r.nameID in (0, 7)]
    names = {
        1: "Yinshui QuanKai",
        2: "Regular",
        3: f"{version};{POSTSCRIPT}",
        4: "Yinshui QuanKai Regular",
        5: f"Version {version}; TW-Kai 11512.1",
        6: POSTSCRIPT,
        8: "CTeX-org",
        10: "Yinshui QuanKai Regular is modified from TW-Kai 11512.1 (2026-12-28) by the Ministry of Digital Affairs, with selected mainland Chinese forms.",
        11: "https://github.com/CTeX-org/yinshui",
        13: "Licensed under the SIL Open Font License, Version 1.1.",
        14: "https://openfontlicense.org/",
    }
    if namesuffix:
        names[6] = f"YinshuiQuanKai{namesuffix}-Regular"
        names[3] = f"{version};{names[6]}"
        names[1] += f" {namesuffix}"
        names[4] = names[1] + " Regular"
        names[10] += f" Proof stage: {stage}."
    for lang, labels in [
        (0x409, names),
        (0x804, {**names, 1: "饮水全楷" + namesuffix, 2: "常规", 4: "饮水全楷" + namesuffix}),
    ]:
        for index, text in labels.items():
            table.setName(text, index, 3, 1, lang)
    font["head"].fontRevision = float(version)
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


MARKS = "，。、；：！？"


def vertical_mapping(font):
    table = font["GSUB"].table
    feature = next(f.Feature for f in table.FeatureList.FeatureRecord if f.FeatureTag == "vert")
    return table.LookupList.Lookup[feature.LookupListIndex[0]].SubTable[0].mapping


def keep_vertical(font):
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    mapping = vertical_mapping(font)
    for char in MARKS:
        name = cmap[ord(char)]
        if mapping.get(name, name) != name:
            raise ValueError("Unexpected vertical form")
        alt = name + ".vert"
        glyf[alt] = copy.deepcopy(glyf[name])
        mapping[name] = alt
        for tag in ("hmtx", "vmtx"):
            font[tag][alt] = font[tag][name]
    font.setGlyphOrder(glyf.glyphOrder)


def apply(font, forms, stage):
    """Apply source-indexed changes before measuring the new contours."""
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    changed = {cmap[ord(char)] for char in forms}
    if {chr(u) for u, name in cmap.items() if name in changed} != forms.keys():
        raise ValueError("Shared glyph in edit set")
    for char, outline in forms.items():
        replace(font, cmap[ord(char)], outline)
    if stage != "regional":
        if stage == "mixed":
            keep_vertical(font)
        for _, name, transform in transforms(font, stage == "mixed"):
            glyph = glyf[name]
            old = glyph.coordinates
            coords = GlyphCoordinates([transform.point(x, y) for x, y in old])
            if coords == old:
                continue
            advance, top = font["vmtx"][name]
            origin = top + glyph.yMax
            glyph.coordinates = coords
            # Bytecode addresses the old grid. The remaining glyphs keep their hints.
            glyph.program.fromBytecode(b"")
            glyph.recalcBounds(glyf)
            font["hmtx"][name] = (font["hmtx"][name][0], glyph.xMin)
            font["vmtx"][name] = (advance, origin - glyph.yMax)
            changed.add(name)
    return {name: hashlib.sha256(glyf[name].compile(glyf)).digest() for name in changed}


def verify(source: Path, target: Path, forms: dict[str, Outline], stage=DEFAULT_STAGE, expected=None):
    if expected is None:
        with TTFont(source) as reference:
            expected = apply(reference, forms, stage)
    with TTFont(source) as before, TTFont(target) as after:
        original_order = list(before.getGlyphOrder())
        if stage == "mixed":
            keep_vertical(before)
            for name in after.getGlyphOrder()[len(original_order) :]:
                if before["glyf"][name].compile(before["glyf"]) != after["glyf"][name].compile(after["glyf"]):
                    raise ValueError(f"Changed vertical alternate: {name}")
        if before["GSUB"].compile(before) != after["GSUB"].compile(after):
            raise ValueError("Unexpected GSUB change")
        if before.getGlyphOrder() != after.getGlyphOrder() or any(
            before.reader[tag] != after.reader[tag] for tag in ("cmap", "GPOS", "GDEF")
        ):
            raise ValueError("Character mapping, glyph order or layout changed")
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
        for i, name in enumerate(original_order):
            changed = src[ls[i] : ls[i + 1]].rstrip(b"\0") != dst[lt[i] : lt[i + 1]].rstrip(b"\0")
            if changed != (name in expected):
                raise ValueError(f"Unexpected glyph delta: {name}")
        glyf = after["glyf"]
        for name, digest in expected.items():
            if hashlib.sha256(glyf[name].compile(glyf)).digest() != digest:
                raise ValueError(f"Wrong outline for {name}")


def build_font(source: Path, path: Path, version: str, stage=DEFAULT_STAGE) -> str:
    """Build and verify one file; the caller controls publication and licensing."""
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Expected TW-Kai 11512.1 from 2026-12-28; contour indices are version-specific")
    with TTFont(source, recalcTimestamp=False) as font:
        forms = mainland_forms(font)
        expected = apply(font, forms, stage)
        if stage == "mixed":
            font["hhea"].ascent = font["OS/2"].sTypoAscender = 901
            font["hhea"].descent = font["OS/2"].sTypoDescender = -123
            font["OS/2"].usWinAscent = 928
            font["OS/2"].usWinDescent = 208
        rename(font, stage, version)
        font.save(path)
    verify(source, path, forms, stage, expected)
    with TTFont(path) as result, TTFont(source) as original:
        names = result["name"]
        if (
            names.getDebugName(0) != original["name"].getDebugName(0)
            or not names.getDebugName(5).startswith(f"Version {version};")
            or f"{result['head'].fontRevision:.3f}" != version
            or (stage == "mixed" and names.getDebugName(6) != POSTSCRIPT)
        ):
            raise ValueError("QuanKai identity or source copyright mismatch")
    return f"{len(forms)} regional variants, {len(expected)} total changed glyphs"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "cache/TW-Kai-11512.1.ttf")
    parser.add_argument("--out", type=Path, default=ROOT / "tmp/quankai")
    parser.add_argument("--stage", choices=("regional", "balanced", "mixed"), default=DEFAULT_STAGE)
    args = parser.parse_args()
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != SOURCE_SHA256:
        parser.error("Expected TW-Kai 11512.1 from 2026-12-28; contour indices are version-specific")
    if args.out.resolve().is_relative_to((ROOT / "dist").resolve()):
        parser.error("Use a directory outside the release tree")
    args.out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=args.out) as folder:
        path = Path(folder) / f"{POSTSCRIPT}.ttf"
        report = build_font(args.source, path, PROOF_VERSION, args.stage)
        ofl = (ROOT / "OFL.txt").read_text(encoding="utf-8")
        license_text = ofl[ofl.index("This Font Software is licensed") :]
        (args.out / "OFL.txt").write_text(
            "Copyright (c) 2026 Ministry of Digital Affairs.\nYinshui QuanKai is a modified version of TW-Kai (https://data.gov.tw/dataset/5961).\n\n"
            + license_text,
            encoding="utf-8",
        )
        dest = path.replace(args.out / path.name)
        print(f"{dest}: {report}")


if __name__ == "__main__":
    main()
