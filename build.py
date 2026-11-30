#!/usr/bin/env python3
# Copyright 2026 CTeX-org
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Build Yinshui Song and Yinshui Hei.

Each font is an official static Simplified Chinese subset OTF of Source Han
Serif or Source Han Sans whose CFF outlines are converted to TrueType outlines
and whose names are changed. Everything else is carried over from the source
font. Every result is checked against its source font and is written to the
output directory only if all checks pass.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable

# Version of the Yinshui fonts, written to the name table and to head.fontRevision.
VERSION = "0.100"

# Maximum distance, in font units, between a cubic curve of the source font and
# the quadratic spline that replaces it. Coordinates are rounded to integers
# afterwards, which can move a point by up to another half unit per axis.
MAX_ERR = 0.5

PROJECT_URL = "https://github.com/CTeX-org/yinshui"
MANUFACTURER = "CTeX-org"
VENDOR_ID = "CTEX"

ROOT = Path(__file__).resolve().parent
TRUETYPE_SFNT_VERSION = "\x00\x01\x00\x00"

# Tables of the source font that have no place in a TrueType-flavored font.
# DSIG is dropped because the signature does not cover the converted font.
DROPPED_TABLES = ("CFF ", "VORG", "DSIG")
# Tables that must be byte-for-byte identical to the source font.
UNTOUCHED_TABLES = ("BASE", "GDEF", "GPOS", "GSUB")
# Name IDs whose text is kept as it is: copyright, subfamily, trademark,
# designer, license description and license URL.
KEPT_NAME_IDS = (0, 2, 7, 9, 13, 14)
# Name IDs that present the font name to users. None of them may contain a
# Reserved Font Name of the source font.
FONT_NAME_IDS = (1, 3, 4, 6, 16, 17, 18, 21, 22)
RESERVED_WORDS = ("source", "思源")

# Limits used when comparing the converted outlines with the source outlines.
# A glyph fails if an edge of its bounding box moves by more than
# MAX_BOUNDS_DIFF units, or if its area changes by more than MAX_AREA_DIFF
# square units per unit of bounding-box perimeter (roughly the mean distance
# between the two outlines). Both limits are MAX_ERR plus the half unit that
# rounding can add.
MAX_BOUNDS_DIFF = MAX_ERR + 0.5
MAX_AREA_DIFF = MAX_ERR + 0.5


@dataclass(frozen=True)
class Family:
    name: str  # English family name of the Yinshui font
    name_zh: str  # Chinese family name of the Yinshui font
    ps_name: str  # PostScript family name, also the file name prefix
    upstream: str  # English family name of the source font
    upstream_zh: str  # Chinese family name of the source font
    upstream_ps: str  # PostScript family name of the source font
    repo: str  # GitHub repository of the source font
    tag: str  # Git tag the source font is taken from
    upstream_version: str


@dataclass(frozen=True)
class Font:
    family: Family
    style: str
    sha256: str  # SHA-256 of the source OTF

    @property
    def source_name(self) -> str:
        return f"{self.family.upstream_ps}-{self.style}.otf"

    @property
    def url(self) -> str:
        fam = self.family
        return f"https://github.com/{fam.repo}/raw/{fam.tag}/SubsetOTF/CN/{self.source_name}"

    @property
    def ps_name(self) -> str:
        return f"{self.family.ps_name}-{self.style}"

    @property
    def file_name(self) -> str:
        return f"{self.ps_name}.ttf"


SONG = Family(
    name="Yinshui Song",
    name_zh="饮水宋体",
    ps_name="YinshuiSong",
    upstream="Source Han Serif CN",
    upstream_zh="思源宋体 CN",
    upstream_ps="SourceHanSerifCN",
    repo="adobe-fonts/source-han-serif",
    tag="2.003R",
    upstream_version="2.003",
)
HEI = Family(
    name="Yinshui Hei",
    name_zh="饮水黑体",
    ps_name="YinshuiHei",
    upstream="Source Han Sans CN",
    upstream_zh="思源黑体 CN",
    upstream_ps="SourceHanSansCN",
    repo="adobe-fonts/source-han-sans",
    tag="2.005R",
    upstream_version="2.005",
)
FONTS = (
    Font(SONG, "Regular", "3754ea669c530e2473354f8f6d9f79680a44d7e26ec7d00eeabee4a7e0753c5d"),
    Font(SONG, "Bold", "4ee555ae58b3d22f6a95c2c494f2c36b7cccfc1d2224635f6461a03756f0e3c1"),
    Font(HEI, "Regular", "e2bc8a2e7f37474b774fff8db758681ece40bb6947a90d571bce9dd60671a8e4"),
    Font(HEI, "Bold", "62383707c086a32f3afd5e293f34c7eff64c7fea31f579fdc6cbe34d920519a6"),
)


class BuildError(Exception):
    pass


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(font: Font, cache: Path) -> Path:
    """Return the path of the source OTF, downloading it if it is not cached."""
    path = cache / font.source_name
    if not path.exists() or sha256_of(path) != font.sha256:
        cache.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".part")
        request = urllib.request.Request(font.url, headers={"User-Agent": "yinshui-build"})
        for attempt in range(1, 4):
            try:
                with urllib.request.urlopen(request, timeout=120) as response, open(partial, "wb") as f:
                    shutil.copyfileobj(response, f)
                break
            except (urllib.error.URLError, TimeoutError) as error:
                if attempt == 3:
                    raise BuildError(f"cannot download {font.url}: {error}") from error
                time.sleep(5 * attempt)
        partial.replace(path)
    actual = sha256_of(path)
    if actual != font.sha256:
        raise BuildError(f"{path}: SHA-256 is {actual}, expected {font.sha256}")
    return path


def convert_outlines(font: TTFont) -> None:
    """Replace the CFF table with glyf and loca tables."""
    order = font.getGlyphOrder()
    glyph_set = font.getGlyphSet()
    vorg = font["VORG"]
    origin_y = {name: vorg.VOriginRecords.get(name, vorg.defaultVertOriginY) for name in order}

    glyf = newTable("glyf")
    glyf.glyphOrder = order
    glyf.glyphs = {}
    for name in order:
        pen = TTGlyphPen(None)
        # PostScript outlines run counter-clockwise, TrueType outlines clockwise.
        glyph_set[name].draw(Cu2QuPen(pen, MAX_ERR, reverse_direction=True))
        glyph = pen.glyph()
        glyph.recalcBounds(glyf)
        glyf.glyphs[name] = glyph

    for tag in DROPPED_TABLES:
        del font[tag]
    font["glyf"] = glyf
    font["loca"] = newTable("loca")
    font.sfntVersion = TRUETYPE_SFNT_VERSION

    # head.flags bit 1 states that the left side bearing equals xMin.
    hmtx = font["hmtx"].metrics
    # Without VORG, the vertical origin of a glyph is yMax plus the top side
    # bearing, so the bearing is recomputed to keep the origin of the source font.
    vmtx = font["vmtx"].metrics
    for name in order:
        glyph = glyf.glyphs[name]
        if glyph.numberOfContours > 0:
            hmtx[name] = (hmtx[name][0], glyph.xMin)
            vmtx[name] = (vmtx[name][0], origin_y[name] - glyph.yMax)

    maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    maxp.numGlyphs = len(order)
    # The fonts carry no TrueType instructions.
    maxp.maxZones = 1
    maxp.maxTwilightPoints = 0
    maxp.maxStorage = 0
    maxp.maxFunctionDefs = 0
    maxp.maxInstructionDefs = 0
    maxp.maxStackElements = 0
    maxp.maxSizeOfInstructions = 0
    maxp.maxComponentElements = 0
    maxp.maxComponentDepth = 0
    # The remaining fields are computed from the outlines when the font is saved.
    maxp.maxPoints = 0
    maxp.maxContours = 0
    maxp.maxCompositePoints = 0
    maxp.maxCompositeContours = 0
    font["maxp"] = maxp


def rename(font: TTFont, spec: Font) -> None:
    """Rewrite the names and the other fields that identify the font."""
    fam = spec.family
    description = (
        f"{fam.name} {spec.style} is a Modified Version of {fam.upstream} {spec.style} "
        f"{fam.upstream_version} by Adobe: the outlines are converted to TrueType outlines and "
        f"the font is renamed. Built by {MANUFACTURER} ({PROJECT_URL}). "
        "Credits of the original font: "
    )
    for record in font["name"].names:
        if (record.platformID, record.platEncID) != (3, 1) or record.langID not in (0x0409, 0x0804):
            raise BuildError(f"{spec.source_name}: unexpected name record {record!r}")
        text = record.toUnicode()
        name_id = record.nameID
        if name_id in KEPT_NAME_IDS:
            continue
        if name_id in (1, 4):  # family name, full name
            text = text.replace(fam.upstream, fam.name).replace(fam.upstream_zh, fam.name_zh)
        elif name_id == 3:  # unique identifier
            text = f"{VERSION};{spec.ps_name}"
        elif name_id == 5:  # version string
            text = f"Version {VERSION}; {fam.upstream} {fam.upstream_version}"
        elif name_id == 6:  # PostScript name
            text = spec.ps_name
        elif name_id == 8:  # manufacturer
            text = MANUFACTURER
        elif name_id == 10:  # description
            text = description + text
        elif name_id == 11:  # vendor URL
            text = PROJECT_URL
        else:
            raise BuildError(f"{spec.source_name}: unexpected name ID {name_id}")
        record.string = text

    font["OS/2"].achVendID = VENDOR_ID
    font["head"].fontRevision = float(VERSION)


def convert(spec: Font, source: Path, target: Path) -> None:
    # The timestamps of the source font are kept, so that building the same
    # revision of this script twice gives identical files.
    font = TTFont(source, recalcTimestamp=False)
    convert_outlines(font)
    rename(font, spec)
    font.save(target)


def table_fields(table) -> dict:
    """Return the fields of a table, with nested records expanded to dicts."""
    return {key: vars(value) if hasattr(value, "__dict__") else value for key, value in vars(table).items()}


def cmap_by_glyph_id(font: TTFont) -> list:
    """Return every cmap subtable with glyph names replaced by glyph IDs."""
    subtables = []
    for subtable in font["cmap"].tables:
        key = (subtable.platformID, subtable.platEncID, subtable.format, subtable.language)
        if subtable.format == 14:
            mapping = {
                selector: [
                    (code, None if name is None else font.getGlyphID(name))
                    for code, name in sorted(pairs, key=lambda pair: pair[0])
                ]
                for selector, pairs in subtable.uvsDict.items()
            }
        else:
            mapping = {code: font.getGlyphID(name) for code, name in subtable.cmap.items()}
        subtables.append((key, mapping))
    return sorted(subtables, key=lambda item: item[0])


def outline_stats(glyph_set, name: str):
    """Return (contour count, bounds, area) of a glyph; bounds is None if it is empty."""
    recording = RecordingPen()
    glyph_set[name].draw(recording)
    contours = sum(1 for operator, _ in recording.value if operator in ("closePath", "endPath"))
    bounds_pen = BoundsPen(glyph_set)
    area_pen = AreaPen(glyph_set)
    recording.replay(bounds_pen)
    recording.replay(area_pen)
    return contours, bounds_pen.bounds, abs(area_pen.value)


def verify(spec: Font, source: Path, target: Path) -> tuple[list[str], dict]:
    """Compare a converted font with its source font.

    Returns the list of failed checks and a few figures for the build report.
    """
    errors: list[str] = []

    def check(condition: bool, message: str) -> None:
        if not condition:
            errors.append(message)

    src = TTFont(source)
    out = TTFont(target)

    # Container and table set.
    check(out.sfntVersion == TRUETYPE_SFNT_VERSION, "not a TrueType-flavored font")
    expected_tables = (set(src.keys()) - set(DROPPED_TABLES)) | {"glyf", "loca"}
    check(set(out.keys()) == expected_tables, f"table set is {sorted(out.keys())}")
    for tag in UNTOUCHED_TABLES:
        check(src.reader[tag] == out.reader[tag], f"table {tag} differs from the source font")

    # cmap is recompiled when the font is saved, so it is compared by content.
    check(cmap_by_glyph_id(src) == cmap_by_glyph_id(out), "cmap differs from the source font")

    # Tables that are rewritten but must keep their values. The extents in
    # vhea are derived from the top side bearings, which are recomputed.
    skipped = {
        "head": {"fontRevision", "checkSumAdjustment", "indexToLocFormat"},
        "vhea": {"minTopSideBearing", "minBottomSideBearing", "yMaxExtent"},
        "OS/2": {"achVendID"},
    }
    for tag in ("head", "hhea", "vhea", "OS/2", "post"):
        a, b = table_fields(src[tag]), table_fields(out[tag])
        for key in sorted(set(a) | set(b)):
            if key not in skipped.get(tag, ()):
                check(a.get(key) == b.get(key), f"{tag}.{key}: {a.get(key)!r} became {b.get(key)!r}")
    check(f"{out['head'].fontRevision:.3f}" == VERSION, "head.fontRevision is not the Yinshui version")
    check(out["OS/2"].achVendID == VENDOR_ID, "OS/2.achVendID is not set")

    # Names.
    src_names = {(r.nameID, r.langID): r.toUnicode() for r in src["name"].names}
    out_names = {(r.nameID, r.langID): r.toUnicode() for r in out["name"].names}
    check(set(src_names) == set(out_names), "set of name records changed")
    for key, text in out_names.items():
        name_id = key[0]
        if name_id in KEPT_NAME_IDS:
            check(text == src_names.get(key), f"name ID {name_id} changed")
        if name_id in FONT_NAME_IDS:
            lowered = text.lower()
            check(
                not any(word in lowered for word in RESERVED_WORDS),
                f"name ID {name_id} contains a reserved font name: {text!r}",
            )
    check(out["name"].getDebugName(6) == spec.ps_name, "PostScript name is wrong")
    check(out["name"].getDebugName(1) == spec.family.name, "family name is wrong")

    # Metrics and outlines, glyph by glyph. The converted font has no glyph
    # names, so glyphs are matched by glyph ID.
    src_order, out_order = src.getGlyphOrder(), out.getGlyphOrder()
    check(len(src_order) == len(out_order), "number of glyphs changed")
    src_glyphs, out_glyphs = src.getGlyphSet(), out.getGlyphSet()
    src_hmtx, out_hmtx = src["hmtx"].metrics, out["hmtx"].metrics
    src_vmtx, out_vmtx = src["vmtx"].metrics, out["vmtx"].metrics
    vorg, glyf = src["VORG"], out["glyf"]
    worst_bounds = worst_area = 0.0
    points = 0
    for gid, (s, o) in enumerate(zip(src_order, out_order)):
        check(src_hmtx[s][0] == out_hmtx[o][0], f"glyph {gid}: advance width changed")
        check(src_vmtx[s][0] == out_vmtx[o][0], f"glyph {gid}: advance height changed")
        s_contours, s_bounds, s_area = outline_stats(src_glyphs, s)
        o_contours, o_bounds, o_area = outline_stats(out_glyphs, o)
        check(s_contours == o_contours, f"glyph {gid}: {s_contours} contours became {o_contours}")
        if s_bounds is None or o_bounds is None:
            check(s_bounds is None and o_bounds is None, f"glyph {gid}: outline appeared or disappeared")
            check(src_hmtx[s][1] == out_hmtx[o][1], f"glyph {gid}: left side bearing of an empty glyph changed")
            check(src_vmtx[s][1] == out_vmtx[o][1], f"glyph {gid}: top side bearing of an empty glyph changed")
            continue
        glyph = glyf[o]
        points += len(glyph.coordinates)
        check(out_hmtx[o][1] == glyph.xMin, f"glyph {gid}: left side bearing is not xMin")
        origin = vorg.VOriginRecords.get(s, vorg.defaultVertOriginY)
        check(glyph.yMax + out_vmtx[o][1] == origin, f"glyph {gid}: vertical origin moved")
        bounds_diff = max(abs(a - b) for a, b in zip(s_bounds, o_bounds))
        perimeter = 2 * ((s_bounds[2] - s_bounds[0]) + (s_bounds[3] - s_bounds[1]))
        area_diff = abs(s_area - o_area) / perimeter if perimeter else 0.0
        worst_bounds = max(worst_bounds, bounds_diff)
        worst_area = max(worst_area, area_diff)
        check(bounds_diff <= MAX_BOUNDS_DIFF, f"glyph {gid}: bounding box moved by {bounds_diff:.2f} units")
        check(area_diff <= MAX_AREA_DIFF, f"glyph {gid}: area changed by {area_diff:.2f} units of mean offset")

    figures = {
        "glyphs": len(out_order),
        "points": points,
        "worst_bounds": worst_bounds,
        "worst_area": worst_area,
        "size": target.stat().st_size,
    }
    return errors, figures


def build_one(job: tuple[Font, Path, Path]) -> tuple[Font, list[str], dict, float]:
    spec, source, out_dir = job
    started = time.monotonic()
    partial = out_dir / (spec.file_name + ".part")
    convert(spec, source, partial)
    errors, figures = verify(spec, source, partial)
    if errors:
        partial.unlink()
    else:
        partial.replace(out_dir / spec.file_name)
    return spec, errors, figures, time.monotonic() - started


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, default=ROOT / "cache", help="directory for downloaded source fonts")
    parser.add_argument("--out", type=Path, default=ROOT / "dist", help="output directory")
    parser.add_argument(
        "--jobs", type=int, default=min(len(FONTS), os.cpu_count() or 1), help="fonts built in parallel"
    )
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()

    sources = [fetch(spec, args.cache) for spec in FONTS]

    args.out.mkdir(parents=True, exist_ok=True)
    jobs = [(spec, source, args.out) for spec, source in zip(FONTS, sources)]
    failed = False
    built: list[str] = []
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        for spec, errors, figures, seconds in pool.map(build_one, jobs):
            print(
                f"{spec.file_name}: {figures['glyphs']} glyphs, {figures['points']} points, "
                f"{figures['size'] / 1e6:.1f} MB, bounding boxes within {figures['worst_bounds']:.2f} units, "
                f"mean outline offset within {figures['worst_area']:.2f} units, {seconds:.0f} s"
            )
            if errors:
                failed = True
                for message in errors[:20]:
                    print(f"  FAILED: {message}", file=sys.stderr)
                if len(errors) > 20:
                    print(f"  ... and {len(errors) - 20} more failed checks", file=sys.stderr)
            else:
                built.append(spec.file_name)
    if failed:
        return 1

    shutil.copyfile(ROOT / "OFL.txt", args.out / "OFL.txt")
    names = sorted(built + ["OFL.txt"])
    (args.out / "SHA256SUMS").write_text(
        "".join(f"{sha256_of(args.out / name)}  {name}\n" for name in names), encoding="utf-8"
    )
    print(f"wrote {len(built)} fonts, OFL.txt and SHA256SUMS to {args.out}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BuildError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
