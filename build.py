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
"""Build the Yinshui fonts.

Yinshui Song and Yinshui Hei are the official static Simplified Chinese OTFs
of Source Han Serif and Source Han Sans, which hold the glyphs of all regions,
with their CFF outlines converted to TrueType outlines. Yinshui WenKai and Yinshui ZhuqueFang are LXGW WenKai GB
Lite and Zhuque Fangsong, which already have TrueType outlines; their CJK
glyphs are moved up and their ideographs and kana are slightly enlarged, so
that they sit at the same height as the glyphs of Yinshui Song and come closer
to them in size. A few changes make the em dash and the ellipsis come out the
same under every TeX engine. The bold fonts of Yinshui WenKai and Yinshui
ZhuqueFang are synthesised: the strokes of the regular fonts are thickened.
All fonts are renamed. Every result is checked against its source font and is
written to the output directory only if all checks pass.
"""

from __future__ import annotations

import argparse
import copy
import ctypes
import hashlib
import io
import math
import os
import shutil
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import cv2
import freetype
import numpy as np
import pathops
import pyclipper
from fontTools.misc.roundTools import otRound
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.statisticsPen import StatisticsPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.ttLib.tables.ttProgram import Program

# Version of the Yinshui fonts, written to the name table and to head.fontRevision.
VERSION = "0.140"

# Maximum distance, in font units, between a cubic curve of the source font and
# the quadratic spline that replaces it. Coordinates are rounded to integers
# afterwards, which can move a point by up to another half unit per axis.
MAX_ERR = 0.5

PROJECT_URL = "https://github.com/CTeX-org/yinshui"
MANUFACTURER = "CTeX-org"
VENDOR_ID = "CTEX"

ROOT = Path(__file__).resolve().parent
TRUETYPE_SFNT_VERSION = "\x00\x01\x00\x00"

# Tables of a CFF-flavored source font that have no place in a
# TrueType-flavored font.
CFF_ONLY_TABLES = ("CFF ", "VORG")
# The digital signature does not cover the modified font.
SIGNATURE_TABLE = "DSIG"
# Tables of a converted font that must be byte-for-byte identical to the source
# font. GSUB joins them unless a glyph is added for the punctuation.
UNTOUCHED_TABLES = ("BASE", "GDEF", "GPOS")
# The tables that change in a font whose glyphs are adjusted; cmap and GSUB
# change only if a glyph is added for the punctuation.
ADJUSTED_TABLES = ("glyf", "loca", "hmtx", "vmtx", "head", "hhea", "vhea", "maxp", "name", "OS/2", "post")
PUNCTUATION_TABLES = ("cmap", "GSUB")
# The tables in which an emboldened font differs from the regular font of its
# family, and those among them that depend on the outlines.
OUTLINE_TABLES = ("glyf", "loca", "hmtx", "vmtx", "head", "hhea", "vhea", "maxp")
EMBOLDENED_TABLES = (*OUTLINE_TABLES, "name", "OS/2")

# Name IDs whose text is kept as it is: copyright, subfamily, trademark,
# designer, designer URL, license description, license URL, typographic
# subfamily and sample text. Names of OpenType features (256 and above) are
# kept as well. The subfamily names of an emboldened font are the exception.
KEPT_NAME_IDS = (0, 2, 7, 9, 12, 13, 14, 17, 19)
SUBFAMILY_NAME_IDS = (2, 17)
FULL_NAME_ID = 4
# Name IDs in which the family name of the source font is replaced.
FAMILY_NAME_IDS = (1, 4, 16, 18, 21)
# Name IDs that present the font name to users. None of them may contain the
# family name or a Reserved Font Name of the source font.
FONT_NAME_IDS = (1, 3, 4, 6, 16, 18, 21)

# Limits used when comparing converted outlines with the source outlines.
# A glyph fails if an edge of its bounding box moves by more than
# MAX_BOUNDS_DIFF units, or if its area changes by more than MAX_AREA_DIFF
# square units per unit of bounding-box perimeter (roughly the mean distance
# between the two outlines). Both limits are MAX_ERR plus the half unit that
# rounding can add.
MAX_BOUNDS_DIFF = MAX_ERR + 0.5
MAX_AREA_DIFF = MAX_ERR + 0.5

# Adjustment of the fonts that already have TrueType outlines. Their hanzi sit
# lower in the em box and are smaller than those of Yinshui Song. The CJK
# glyphs are moved up; ideographs and kana are then scaled about FACE_CENTRE.
# FACE_CENTRE is the centre of the full-width cell horizontally and, vertically,
# the mean height of the ink centroid of the GB 2312 level-1 hanzi in Yinshui
# Song Regular. All these fonts have 1000 units per em.
UNITS_PER_EM = 1000
FACE_CENTRE = (500, 381)
# After the adjustment, the mean ink centroid of the level-1 hanzi must be
# within this many units of FACE_CENTRE vertically.
CENTRE_TOLERANCE = 1.5
MOVE, SCALE = "move", "scale"
# Blocks whose characters are set together with hanzi. Their glyphs are moved.
CJK_BLOCKS = (
    (0x2E80, 0x33FF),  # radicals, symbols and punctuation, kana, bopomofo, strokes, enclosed and compatibility forms
    (0x3400, 0x4DBF),  # CJK Unified Ideographs Extension A
    (0x4E00, 0x9FFF),  # CJK Unified Ideographs
    (0xF900, 0xFAFF),  # CJK Compatibility Ideographs
    (0xFE10, 0xFE1F),  # Vertical Forms
    (0xFE30, 0xFE6F),  # CJK Compatibility Forms, Small Form Variants
    (0xFF00, 0xFFEF),  # Halfwidth and Fullwidth Forms
    (0x16FE0, 0x16FFF),  # Ideographic Symbols and Punctuation
    (0x1AFF0, 0x1B16F),  # kana extensions and supplement
    (0x1F200, 0x1F2FF),  # Enclosed Ideographic Supplement
    (0x20000, 0x3FFFF),  # ideographs of planes 2 and 3
)
# Ideographs, radicals, strokes, kana and bopomofo. Their full-width glyphs are
# scaled as well as moved; punctuation and symbols keep their size.
SCALED_RANGES = (
    (0x2E80, 0x2FDF),  # CJK Radicals Supplement, Kangxi Radicals
    (0x3005, 0x3007),  # iteration mark, closing mark, ideographic zero
    (0x3021, 0x3029),  # Hangzhou numerals
    (0x3038, 0x303B),  # Hangzhou numerals, vertical iteration mark
    (0x3041, 0x3096),  # hiragana letters
    (0x309D, 0x309F),  # hiragana iteration marks, digraph yori
    (0x30A1, 0x30FA),  # katakana letters
    (0x30FC, 0x30FF),  # prolonged sound mark, katakana iteration marks, digraph koto
    (0x3105, 0x312F),  # Bopomofo
    (0x31A0, 0x31FF),  # Bopomofo Extended, CJK Strokes, Katakana Phonetic Extensions
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF),
    (0x1AFF0, 0x1B16F),
    (0x20000, 0x3FFFF),
)


# Synthesised bold. LXGW WenKai GB Lite and Zhuque Fangsong have no bold weight
# that suits; the bold fonts of Yinshui WenKai and Yinshui ZhuqueFang are the
# regular fonts with every stroke thickened by Font.embolden units. The
# outline moves outwards by half that distance, with round corners, which is
# the shape a PDF viewer paints for fake bold (fill and stroke). The amounts
# are chosen so that the GB 2312 level-1 hanzi have BOLD_INK times the ink of
# the regular font, as in Yinshui Song and Yinshui Hei (1.489 and 1.492).
REGULAR = "Regular"
BOLD_INK = 1.49
BOLD_INK_TOLERANCE = 0.01
# Skia computes the thickened outline, and gets a few dozen glyphs per font
# wrong: a counter is filled, or a part stays thin. So every glyph is measured
# against the regular outline moved outwards, and may stray from it by at most
# MAX_STRAY units. Sound glyphs stray by up to 1.5 units, from rounding, from
# the conversion of curves and from measuring on a bitmap; a glyph that Skia
# gets wrong strays by more than 2 units, and most of them by more than 10.
MAX_STRAY = 2
# The glyphs that fail are computed again with Clipper, which offsets polygons
# with whole-number coordinates and does not fail on particular shapes. It
# returns straight pieces only, so several times as many points as Skia, which
# is why it is not used for all glyphs. Curves are cut into pieces at most
# CLIPPER_FLATNESS units off, round corners into pieces at most CLIPPER_ARC
# units off; one font unit is CLIPPER_SCALE Clipper units.
CLIPPER_SCALE = 256
CLIPPER_FLATNESS = 0.05
CLIPPER_ARC = 0.1
# The glyphs are measured on bitmaps of one pixel per font unit, which reach
# RASTER_MARGIN units beyond the thickened regular glyph. Where the ink of the
# bold glyph seems to go more than RECHECK units too far, the glyph is measured
# again FINE times finer, with the regular outline drawn as polylines at most
# RASTER_FLATNESS units off.
RASTER_FLAGS = freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP | freetype.FT_LOAD_RENDER
RASTER_MARGIN = 64
RASTER_FLATNESS = 0.1
RECHECK = 1.5
FINE = 4
MEASURE_CHUNK = 500  # glyphs measured by one task
# OS/2.fsSelection bits and the PANOSE weight of a bold font.
FS_BOLD, FS_REGULAR = 0x20, 0x40
PANOSE_BOLD = 8
# The number of processes is set on the command line; OpenCV adds no threads.
cv2.setNumThreads(1)

# Punctuation. Engines that do not apply OpenType features (pdfTeX, dvipdfmx
# with TFM-based fonts, upTeX) show the glyph that cmap gives, so cmap has to
# give the form that suits Chinese text.
EM_DASH, HORIZONTAL_BAR, ELLIPSIS, MIDLINE_ELLIPSIS = 0x2014, 0x2015, 0x2026, 0x22EF
# A glyph added for the punctuation takes part in these features only.
VERTICAL_FEATURES = ("vert", "vrt2")
# A font cannot have more glyphs than this.
MAX_GLYPHS = 0xFFFF


@dataclass(frozen=True)
class Adjustment:
    shift: int  # units by which the CJK glyphs are moved up
    scale: float  # factor by which ideographs and kana are scaled afterwards


@dataclass(frozen=True)
class Family:
    name: str  # English family name of the Yinshui font
    name_zh: str  # Chinese family name of the Yinshui font
    ps_name: str  # PostScript family name, also the file name prefix
    upstream: str  # English family name of the source font
    upstream_zh: str  # Chinese family name of the source font
    upstream_version: str
    upstream_author: str
    reserved: tuple[str, ...]  # Reserved Font Names of the source font, in lower case
    adjustment: Adjustment | None = None  # for source fonts that already have TrueType outlines
    # The em dash of the source font is a proportional Latin one that sits low;
    # U+2014 gets a full-width bar at the height of U+2015 instead.
    full_width_dash: bool = False


@dataclass(frozen=True)
class Font:
    family: Family
    style: str
    url: str  # download URL of the source font, or of a zip archive that holds it
    sha256: str  # SHA-256 of the downloaded file
    member: str = ""  # name of the source font inside the archive, if the URL is an archive
    # Units by which the strokes are thickened. A font with this set is made
    # from the regular source font and compared with the regular Yinshui font.
    embolden: float = 0.0

    @property
    def download_name(self) -> str:
        return self.url.rsplit("/", 1)[-1]

    @property
    def source_name(self) -> str:
        return self.member or self.download_name

    @property
    def upstream_style(self) -> str:
        return REGULAR if self.embolden else self.style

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
    upstream="Source Han Serif SC",
    upstream_zh="思源宋体",
    upstream_version="2.003",
    upstream_author="Adobe",
    reserved=("source", "思源"),
    full_width_dash=True,
)
HEI = Family(
    name="Yinshui Hei",
    name_zh="饮水黑体",
    ps_name="YinshuiHei",
    upstream="Source Han Sans SC",
    upstream_zh="思源黑体",
    upstream_version="2.005",
    upstream_author="Adobe",
    reserved=("source", "思源"),
    full_width_dash=True,
)
WENKAI = Family(
    name="Yinshui WenKai",
    name_zh="饮水文楷",
    ps_name="YinshuiWenKai",
    upstream="LXGW WenKai GB Lite",
    upstream_zh="霞鹜文楷 GB 轻便版",
    upstream_version="1.530",
    upstream_author="LXGW",
    reserved=("霞鹜", "霞鶩", "落霞孤鹜", "落霞孤鶩", "lxgw"),
    adjustment=Adjustment(shift=27, scale=1.02),
)
ZHUQUE = Family(
    name="Yinshui ZhuqueFang",
    name_zh="饮水朱雀仿宋",
    ps_name="YinshuiZhuqueFang",
    upstream="Zhuque Fangsong (technical preview)",
    upstream_zh="朱雀仿宋（预览测试版）",
    upstream_version="0.212",
    upstream_author="TrionesType",
    reserved=(),
    adjustment=Adjustment(shift=43, scale=1.04),
)

# Every source is pinned to a tag or a release and checked against its SHA-256.
SOURCE_HAN_SERIF = "https://github.com/adobe-fonts/source-han-serif/raw/2.003R/OTF/SimplifiedChinese/"
SOURCE_HAN_SANS = "https://github.com/adobe-fonts/source-han-sans/raw/2.005R/OTF/SimplifiedChinese/"
WENKAI_GB_LITE = "https://github.com/lxgw/LxgwWenkaiGB-Lite/releases/download/v1.530/"
ZHUQUE_FANGSONG = "https://github.com/TrionesType/zhuque/releases/download/v0.212/"
FONTS = (
    Font(
        SONG,
        "Regular",
        SOURCE_HAN_SERIF + "SourceHanSerifSC-Regular.otf",
        "78aa7a328fd974df2d688c8a9fd74a33d8334dfa84ab24d9d11efb2ffc464117",
    ),
    Font(
        SONG,
        "Bold",
        SOURCE_HAN_SERIF + "SourceHanSerifSC-Bold.otf",
        "706b8c0de2deff6cbc0c87e2cdedfd33a78b7ffd76cebb4549012f197ba611fe",
    ),
    Font(
        HEI,
        "Regular",
        SOURCE_HAN_SANS + "SourceHanSansSC-Regular.otf",
        "f1d8611151880c6c336aabeac4640ef434fa13cbfbf1ffe82d0a71b2a5637256",
    ),
    Font(
        HEI,
        "Bold",
        SOURCE_HAN_SANS + "SourceHanSansSC-Bold.otf",
        "df2b90f5bcc6d01dfc964cec5f6d535d6b6aebd26ed7fd79a9c1b3f2112fcb6b",
    ),
    Font(
        WENKAI,
        "Regular",
        WENKAI_GB_LITE + "LXGWWenKaiGBLite-Regular.ttf",
        "8a07213b51a7c5a61d7ce192728f21483cdbbcb9c74cedf461c57ab35a762d45",
    ),
    Font(
        WENKAI,
        "Bold",
        WENKAI_GB_LITE + "LXGWWenKaiGBLite-Regular.ttf",
        "8a07213b51a7c5a61d7ce192728f21483cdbbcb9c74cedf461c57ab35a762d45",
        embolden=27.4,
    ),
    Font(
        ZHUQUE,
        "Regular",
        ZHUQUE_FANGSONG + "ZhuqueFangsong-v0.212.zip",
        "bb8b661a7643d2296a72d9d10530a00949419c4e527fb61783f73c2ba1a8c062",
        member="ZhuqueFangsong-Regular.ttf",
    ),
    Font(
        ZHUQUE,
        "Bold",
        ZHUQUE_FANGSONG + "ZhuqueFangsong-v0.212.zip",
        "bb8b661a7643d2296a72d9d10530a00949419c4e527fb61783f73c2ba1a8c062",
        member="ZhuqueFangsong-Regular.ttf",
        embolden=23.4,
    ),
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
    """Return the path of the source font, downloading it if it is not cached."""
    download = cache / font.download_name
    if not download.exists() or sha256_of(download) != font.sha256:
        cache.mkdir(parents=True, exist_ok=True)
        partial = download.with_name(download.name + ".part")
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
        partial.replace(download)
    actual = sha256_of(download)
    if actual != font.sha256:
        raise BuildError(f"{download}: SHA-256 is {actual}, expected {font.sha256}")
    if not font.member:
        return download
    source = cache / font.member
    with zipfile.ZipFile(download) as archive:
        source.write_bytes(archive.read(font.member))
    return source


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

    for tag in CFF_ONLY_TABLES:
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


def rename(font: TTFont, spec: Font, changes: list[str]) -> None:
    """Rewrite the names and the other fields that identify the font."""
    fam = spec.family
    changes = [*changes, "the font is renamed"]
    description = (
        f"{fam.name} {spec.style} is a Modified Version of {fam.upstream} {spec.upstream_style} "
        f"{fam.upstream_version} by {fam.upstream_author}: {', '.join(changes[:-1])}, and {changes[-1]}. "
        f"Built by {MANUFACTURER} ({PROJECT_URL})."
    )
    has_description = False
    for record in font["name"].names:
        if (record.platformID, record.platEncID) != (3, 1) or record.langID not in (0x0409, 0x0804):
            raise BuildError(f"{spec.source_name}: unexpected name record {record!r}")
        text = record.toUnicode()
        name_id = record.nameID
        if spec.embolden and name_id in SUBFAMILY_NAME_IDS:
            if text != REGULAR:
                raise BuildError(f"{spec.source_name}: name ID {name_id} is {text!r}, expected {REGULAR!r}")
            record.string = spec.style
            continue
        if name_id in KEPT_NAME_IDS or name_id >= 256:
            continue
        if name_id in FAMILY_NAME_IDS:
            text = text.replace(fam.upstream, fam.name).replace(fam.upstream_zh, fam.name_zh)
            if spec.embolden and name_id == FULL_NAME_ID:
                text = f"{text.removesuffix(' ' + REGULAR)} {spec.style}"
        elif name_id == 3:  # unique identifier
            text = f"{VERSION};{spec.ps_name}"
        elif name_id == 5:  # version string
            text = f"Version {VERSION}; {fam.upstream} {fam.upstream_version}"
        elif name_id == 6:  # PostScript name
            text = spec.ps_name
        elif name_id == 8:  # manufacturer
            text = MANUFACTURER
        elif name_id == 10:  # description
            text = f"{description} Credits of the original font: {text}"
            has_description = True
        elif name_id == 11:  # vendor URL
            text = PROJECT_URL
        else:
            raise BuildError(f"{spec.source_name}: unexpected name ID {name_id}")
        record.string = text
    if not has_description:
        font["name"].setName(description, 10, 3, 1, 0x0409)

    font["OS/2"].achVendID = VENDOR_ID
    font["head"].fontRevision = float(VERSION)


def in_ranges(code: int, ranges) -> bool:
    return any(low <= code <= high for low, high in ranges)


def class_of(code: int, full_width: bool) -> str | None:
    """Return how the glyph of a character is adjusted: SCALE, MOVE or None."""
    if full_width and in_ranges(code, SCALED_RANGES):
        return SCALE
    if in_ranges(code, CJK_BLOCKS):
        return MOVE
    # Elsewhere, a full-width glyph is a symbol or a punctuation mark drawn for
    # CJK text, unless it is a letter that happens to be one em wide.
    if full_width and not unicodedata.category(chr(code)).startswith("L"):
        return MOVE
    return None


def glyph_classes(font: TTFont) -> dict[str, str]:
    """Return the glyphs to adjust, as a mapping from glyph name to SCALE or MOVE."""
    order = font.getGlyphOrder()
    advance = {name: metrics[0] for name, metrics in font["hmtx"].metrics.items()}

    # A glyph with anchors takes combining marks. Outside the CJK blocks such a
    # glyph belongs to the Latin part of the font and stays where it is, so that
    # the marks still attach to it.
    anchored = set()
    if "GPOS" in font:
        for lookup in font["GPOS"].table.LookupList.Lookup:
            for subtable in lookup.SubTable:
                subtable = getattr(subtable, "ExtSubTable", subtable)
                coverages = ["MarkCoverage", "BaseCoverage", "LigatureCoverage", "Mark1Coverage", "Mark2Coverage"]
                if isinstance(subtable, otTables.CursivePos):
                    coverages.append("Coverage")
                for attribute in coverages:
                    if getattr(subtable, attribute, None) is not None:
                        anchored.update(getattr(subtable, attribute).glyphs)

    # Glyphs with a code point, including variants selected by a variation selector.
    encoded: dict[str, str | None] = {}
    for table in font["cmap"].tables:
        if table.format == 14:
            pairs = [(code, name) for uvs in table.uvsDict.values() for code, name in uvs if name is not None]
        elif table.isUnicode():
            pairs = list(table.cmap.items())
        else:
            raise BuildError(f"unexpected cmap subtable for platform {table.platformID}")
        for code, name in pairs:
            kind = class_of(code, advance[name] == UNITS_PER_EM)
            if name in anchored and not in_ranges(code, CJK_BLOCKS):
                kind = None
            if encoded.setdefault(name, kind) != kind:
                raise BuildError(f"glyph {name} is used for characters that are adjusted differently")
    classes = {name: kind for name, kind in encoded.items() if kind}

    # Glyphs without a code point. A variant of an adjusted glyph with the same
    # advance width is adjusted in the same way; variants are the results of
    # one-to-one substitutions. Any other full-width glyph belongs to CJK text
    # and is moved. A variant with a different advance width, such as the form
    # of a dash used next to Latin letters, is left alone.
    variant_of = defaultdict(set)
    if "GSUB" in font:
        for lookup in font["GSUB"].table.LookupList.Lookup:
            for subtable in lookup.SubTable:
                subtable = getattr(subtable, "ExtSubTable", subtable)
                if isinstance(subtable, otTables.SingleSubst):
                    for base, variant in subtable.mapping.items():
                        variant_of[variant].add(base)
                elif isinstance(subtable, otTables.AlternateSubst):
                    for base, variants in subtable.alternates.items():
                        for variant in variants:
                            variant_of[variant].add(base)
    unencoded = [name for name in order[1:] if name not in encoded]  # order[0] is .notdef
    changed = True
    while changed:
        changed = False
        for name in unencoded:
            inherited = {
                classes[base] for base in variant_of[name] if base in classes and advance[base] == advance[name]
            }
            if SCALE in inherited:
                kind = SCALE
            elif inherited or advance[name] == UNITS_PER_EM:
                kind = MOVE
            else:
                continue
            # A glyph only ever goes from unchanged to moved to scaled, so the loop ends.
            if classes.get(name) not in (kind, SCALE):
                classes[name] = kind
                changed = True
    if anchored & set(classes):
        raise BuildError(f"adjusted glyphs have anchors: {sorted(anchored & set(classes))}")
    return classes


def adjusted_point(x: float, y: float, kind: str, adjustment: Adjustment) -> tuple[int, int]:
    """Return where the adjustment puts a point of a glyph of the given class."""
    y += adjustment.shift
    if kind == SCALE:
        x = FACE_CENTRE[0] + adjustment.scale * (x - FACE_CENTRE[0])
        y = FACE_CENTRE[1] + adjustment.scale * (y - FACE_CENTRE[1])
    return otRound(x), otRound(y)


def adjust_glyphs(font: TTFont, classes: dict[str, str], adjustment: Adjustment) -> None:
    """Move and scale the glyphs in classes; the advances stay as they are."""
    if font["head"].unitsPerEm != UNITS_PER_EM:
        raise BuildError(f"expected {UNITS_PER_EM} units per em")
    glyf = font["glyf"]
    hmtx = font["hmtx"].metrics
    vmtx = font["vmtx"].metrics if "vmtx" in font else None
    names = [name for name in font.getGlyphOrder() if name in classes and glyf[name].numberOfContours != 0]
    old_y_max = {name: glyf[name].yMax for name in names}

    # Composite glyphs are flattened first, while their components still have
    # their original outlines.
    for name in names:
        glyph = glyf[name]
        if glyph.isComposite():
            coordinates, end_points, flags = glyph.getCoordinates(glyf)
            simple = Glyph()
            simple.numberOfContours = len(end_points)
            simple.coordinates = GlyphCoordinates(coordinates)
            simple.endPtsOfContours = list(end_points)
            simple.flags = bytearray(flags)
            simple.program = Program()
            simple.program.fromBytecode(b"")
            glyf[name] = simple
    # No other glyph may change through its components.
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if glyph.isComposite() and any(component in classes for component in glyph.getComponentNames(glyf)):
            raise BuildError(f"glyph {name} is not adjusted, but one of its components is")

    for name in names:
        glyph = glyf[name]
        if glyph.program.getBytecode():
            raise BuildError(f"glyph {name} has instructions, which the adjustment would invalidate")
        coordinates = glyph.coordinates
        for index, (x, y) in enumerate(coordinates):
            coordinates[index] = adjusted_point(x, y, classes[name], adjustment)
        glyph.recalcBounds(glyf)
        # head.flags bit 1 states that the left side bearing equals xMin.
        hmtx[name] = (hmtx[name][0], glyph.xMin)
        if vmtx is not None:
            # The vertical origin, yMax plus the top side bearing, stays where it is.
            vmtx[name] = (vmtx[name][0], vmtx[name][1] + old_y_max[name] - glyph.yMax)


class PolylinePen(BasePen):
    """Collects the contours of a TrueType glyph as closed polylines.

    The polylines are at most `flatness` units off the curves.
    """

    def __init__(self, glyph_set, flatness: float) -> None:
        super().__init__(glyph_set)
        self.flatness = flatness
        self.contours: list[list[tuple[float, float]]] = []

    def _moveTo(self, pt):
        self.contours.append([pt])

    def _lineTo(self, pt):
        self.contours[-1].append(pt)

    def _qCurveToOne(self, control, end):
        start = self.contours[-1][-1]
        bend = math.hypot(start[0] - 2 * control[0] + end[0], start[1] - 2 * control[1] + end[1])
        steps = max(1, math.ceil(math.sqrt(bend / (4 * self.flatness))))
        for step in range(1, steps + 1):
            t = step / steps
            a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
            self.contours[-1].append(
                (a * start[0] + b * control[0] + c * end[0], a * start[1] + b * control[1] + c * end[1])
            )


def skia_outline(glyph_set, name: str, amount: float) -> Glyph | None:
    """Return a glyph with its strokes thickened by `amount` units, computed by Skia.

    Returns None where Skia reports that it cannot compute the outline.
    """
    path = pathops.Path()
    glyph_set[name].draw(path.getPen())
    stroke = pathops.Path(path)
    stroke.stroke(amount, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    # Round joins are conic sections, which the union cannot handle.
    stroke.convertConicsToQuads()
    try:
        # The stroke of a dense glyph overlaps itself; merged with the glyph as
        # it is, parts of some glyphs go missing.
        stroke = pathops.simplify(stroke, fix_winding=True)
        merged = pathops.op(path, stroke, pathops.PathOp.UNION, fix_winding=True)
    except pathops.PathOpsError:
        return None
    pen = TTGlyphPen(None)
    # Skia returns outer contours counter-clockwise, TrueType outlines run clockwise.
    merged.draw(Cu2QuPen(pen, MAX_ERR, reverse_direction=True))
    return pen.glyph()


def clipper_outline(glyph_set, name: str, amount: float) -> Glyph:
    """Return a glyph with its strokes thickened by `amount` units, computed by Clipper."""
    pen = PolylinePen(glyph_set, CLIPPER_FLATNESS)
    glyph_set[name].draw(pen)
    paths = [[(otRound(x * CLIPPER_SCALE), otRound(y * CLIPPER_SCALE)) for x, y in contour] for contour in pen.contours]
    clipper = pyclipper.Pyclipper()
    clipper.AddPaths(paths, pyclipper.PT_SUBJECT, True)
    filled = clipper.Execute(pyclipper.CT_UNION, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)
    offset = pyclipper.PyclipperOffset(2, CLIPPER_ARC * CLIPPER_SCALE)
    offset.AddPaths(filled, pyclipper.JT_ROUND, pyclipper.ET_CLOSEDPOLYGON)
    out = TTGlyphPen(None)
    for path in offset.Execute(amount / 2 * CLIPPER_SCALE):
        points: list[tuple[int, int]] = []
        for x, y in path:
            point = (otRound(x / CLIPPER_SCALE), otRound(y / CLIPPER_SCALE))
            if not points or point != points[-1]:
                points.append(point)
        if len(points) > 1 and points[0] == points[-1]:
            points.pop()
        if len(points) < 3:
            continue
        # Clipper returns outer contours counter-clockwise and holes clockwise;
        # TrueType outlines run the other way.
        points.reverse()
        out.moveTo(points[0])
        for point in points[1:]:
            out.lineTo(point)
        out.closePath()
    return out.glyph()


def embolden_glyphs(font: TTFont, regular: TTFont, amount: float, outline, indices=None) -> None:
    """Give simple glyphs of `font` the outlines of `regular` with strokes thickened by `amount` units.

    `regular` has the same glyphs in the same order, and can be `font` itself.
    `outline` is skia_outline or clipper_outline; where it returns None, the
    glyph stays as it is. All simple glyphs are replaced, or those with the
    given glyph IDs. Composite glyphs change with their components. The
    advances and the vertical origins stay as they are.
    """
    order, regular_order = font.getGlyphOrder(), regular.getGlyphOrder()
    glyf, regular_glyf = font["glyf"], regular["glyf"]
    hmtx = font["hmtx"].metrics
    vmtx = font["vmtx"].metrics if "vmtx" in font else None
    drawn = [name for name in order if glyf[name].numberOfContours != 0]
    old_y_max = {name: glyf[name].yMax for name in drawn}
    regular_glyphs = regular.getGlyphSet()
    for index in range(len(order)) if indices is None else indices:
        name, regular_name = order[index], regular_order[index]
        if regular_glyf[regular_name].numberOfContours <= 0:  # empty or composite
            continue
        if regular_glyf[regular_name].program.getBytecode():
            raise BuildError(f"glyph {name} has instructions, which a new outline would invalidate")
        glyph = outline(regular_glyphs, regular_name, amount)
        if glyph is not None:
            glyf[name] = glyph
    drawn = [name for name in drawn if glyf[name].numberOfContours != 0]
    for name in drawn:
        glyph = glyf[name]
        glyph.recalcBounds(glyf)
        # head.flags bit 1 states that the left side bearing equals xMin.
        hmtx[name] = (hmtx[name][0], glyph.xMin)
        if vmtx is not None:
            vmtx[name] = (vmtx[name][0], vmtx[name][1] + old_y_max[name] - glyph.yMax)


def mark_bold(font: TTFont) -> None:
    """Set the fields by which applications recognise a bold font."""
    os2 = font["OS/2"]
    os2.usWeightClass = 700
    os2.fsSelection = (os2.fsSelection | FS_BOLD) & ~FS_REGULAR
    os2.panose.bWeight = PANOSE_BOLD
    font["head"].macStyle |= 1


def save_changed(font: TTFont, origin: Path, tags, target: Path) -> None:
    """Save `font`, which was read from `origin` and differs from it in the tables `tags`.

    Saving a font compiles every table that has been loaded, and compiling
    OS/2 loads cmap. To keep all other tables byte for byte, the changed tables
    are compiled in memory and carried over, as raw data, to a fresh copy of
    the font at `origin`.
    """
    scratch = io.BytesIO()
    font.save(scratch)
    scratch.seek(0)
    compiled = TTFont(scratch)
    result = TTFont(origin, recalcBBoxes=False, recalcTimestamp=False)
    for tag in tags:
        if tag in compiled:
            table = DefaultTable(tag)
            table.data = compiled.reader[tag]
            result[tag] = table
    if SIGNATURE_TABLE in result:
        del result[SIGNATURE_TABLE]
    # `result` reads its tables from `origin` while it is saved.
    partial = target.with_name(target.name + ".tmp")
    result.save(partial)
    result.close()
    partial.replace(target)


def redo_glyphs(regular_path: Path, target: Path, amount: float, indices: list[int]) -> tuple[int, list[int]]:
    """Replace glyphs of the emboldened font at `target` by outlines that Clipper computes.

    Returns the number of outlines replaced, and the IDs of the glyphs that
    changed: those given and the composite glyphs that use them.
    """
    font = TTFont(target, recalcTimestamp=False)
    for tag in OUTLINE_TABLES:
        font.get(tag)  # loads the table; one that is not loaded is not computed again from the new outlines
    embolden_glyphs(font, TTFont(regular_path), amount, clipper_outline, indices)
    glyf, order = font["glyf"], font.getGlyphOrder()
    replaced = {order[index] for index in indices if not glyf[order[index]].isComposite()}
    changed = set(indices)
    for index, name in enumerate(order):
        if glyf[name].isComposite() and replaced & set(glyf[name].getComponentNames(glyf)):
            changed.add(index)
    save_changed(font, target, OUTLINE_TABLES, target)
    font.close()
    return len(replaced), sorted(changed)


def glyph_bitmap(face, index: int):
    """Return the ink of a glyph and the pixel coordinates of its left and top edges, or None if there is no ink."""
    face.load_glyph(index, RASTER_FLAGS)
    raw = face.glyph.bitmap._FT_Bitmap
    if not raw.rows or not raw.width:
        return None
    # Read straight from the memory of FreeType: freetype-py hands out the
    # buffer as a list of numbers, which takes longer to build than all the rest.
    buffer = np.ctypeslib.as_array(ctypes.cast(raw.buffer, ctypes.POINTER(ctypes.c_ubyte)), (raw.rows, raw.pitch))
    return buffer[:, : raw.width] >= 128, face.glyph.bitmap_left, face.glyph.bitmap_top


def outline_points(glyf, name: str):
    """Return the points of a glyph that lie on its outline: the on-curve points and the implied ones."""
    coordinates, end_points, flags = glyf[name].getCoordinates(glyf)
    points, start = [], 0
    for end in end_points:
        count = end - start + 1
        for offset in range(count):
            a, b = start + offset, start + (offset + 1) % count
            if flags[a] & 1:
                points.append(coordinates[a])
            elif not flags[b] & 1:
                points.append(
                    ((coordinates[a][0] + coordinates[b][0]) / 2, (coordinates[a][1] + coordinates[b][1]) / 2)
                )
        start = end + 1
    return np.array(points, dtype=float).reshape(-1, 2)


def pixel_distance(distance) -> float:
    # The distance between two pixel centres is the root of a whole number.
    # OpenCV returns it as a 32-bit float whose last bit varies from run to run.
    return round(float(distance) ** 2) ** 0.5


def measure_glyph(faces, glyph_set, glyf, names, index: int, radius: float, scale: int, with_outline: bool):
    """Measure how far a glyph of an emboldened font strays from the ideal outline.

    The ideal outline lies `radius` units outside the regular outline. `faces`
    are the regular and the bold font, set to `scale` pixels per font unit;
    `glyph_set` and `glyf` are those of the regular and of the bold font, and
    `names` holds the glyph name in each. Returns None if the regular glyph has
    no ink, and otherwise

    - how far outside the ideal outline the bold glyph has ink,
    - how far inside the ideal outline it lacks ink,
    - how far outside the ideal outline a point of its contours lies, which
      finds a spike too thin to leave ink,

    each at its worst place and in font units, followed by the ink of the
    regular and of the bold glyph in square units.
    """
    thin = glyph_bitmap(faces[0], index)
    if thin is None:
        return None
    regular_ink = int(thin[0].sum()) / scale**2
    thick = glyph_bitmap(faces[1], index)
    points = outline_points(glyf, names[1]) * scale
    if thick is None or not len(points):
        return 0.0, radius, 0.0, regular_ink, 0.0
    bold_ink = int(thick[0].sum()) / scale**2
    # The canvas is the regular ink with a margin. Whatever the bold glyph has
    # beyond it is at least that far from the regular ink; the canvas does not
    # grow with it, so that a long spike costs no memory.
    margin = (math.ceil(radius) + RASTER_MARGIN) * scale
    x0, x1 = thin[1] - margin, thin[1] + thin[0].shape[1] + margin
    y0, y1 = thin[2] - thin[0].shape[0] - margin, thin[2] + margin
    left, right = min(thick[1], points[:, 0].min()), max(thick[1] + thick[0].shape[1], points[:, 0].max())
    bottom, top = min(thick[2] - thick[0].shape[0], points[:, 1].min()), max(thick[2], points[:, 1].max())
    beyond = max(x0 - left, right - x1, y0 - bottom, top - y1, 0)
    canvas = np.zeros((2, y1 - y0, x1 - x0), dtype=bool)
    for layer, (pixels, pixels_left, pixels_top) in enumerate((thin, thick)):
        row, column = max(y1 - pixels_top, 0), max(pixels_left - x0, 0)
        cut = pixels[max(pixels_top - y1, 0) :, max(x0 - pixels_left, 0) :][: y1 - y0 - row, : x1 - x0 - column]
        canvas[layer, row : row + cut.shape[0], column : column + cut.shape[1]] = cut
    # The distance of every pixel to the regular ink, between pixel centres;
    # the edge of the ink is half a pixel closer.
    ground = (~canvas[0]).astype(np.uint8)
    distance = cv2.distanceTransform(ground, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    edge = 0.5 + radius * scale
    gaps = ~canvas[1] & (distance < edge)
    missing = edge - pixel_distance(distance[gaps].min()) if gaps.any() else 0.0
    if with_outline:
        # An outline can have parts without area, such as a contour that runs
        # out to a point and back. They leave no ink, but are thickened like
        # any other edge, so the regular outline counts as regular ink here.
        pen = PolylinePen(glyph_set, RASTER_FLATNESS)
        glyph_set[names[0]].draw(pen)
        for contour in pen.contours:
            line = np.floor(np.array(contour) * scale).astype(np.int32)
            line[:, 0], line[:, 1] = line[:, 0] - x0, y1 - 1 - line[:, 1]
            cv2.polylines(ground, [line], True, 0)
        distance = cv2.distanceTransform(ground, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    columns = np.clip(np.floor(points[:, 0]).astype(int) - x0, 0, x1 - x0 - 1)
    rows = np.clip(y1 - 1 - np.floor(points[:, 1]).astype(int), 0, y1 - y0 - 1)
    extra = max(pixel_distance(distance[canvas[1]].max()) - edge, 0.0)
    point = max(pixel_distance(distance[rows, columns].max()) - edge, 0.0)
    if beyond:
        extra = point = max(extra, point, beyond + margin - radius * scale)
    return extra / scale, missing / scale, point / scale, regular_ink, bold_ink


def measure_chunk(job: tuple[Path, Path, float, list[int]]) -> list[tuple[int, float, float, float]]:
    """Measure some glyphs of an emboldened font against the regular font.

    Returns (glyph ID, stray, regular ink, bold ink) for every glyph with ink
    in the regular font. The stray is the largest of the three distances that
    measure_glyph returns.
    """
    regular_path, bold_path, amount, indices = job
    regular, bold = TTFont(regular_path, lazy=True), TTFont(bold_path, lazy=True)
    if regular["head"].unitsPerEm != UNITS_PER_EM or bold["head"].unitsPerEm != UNITS_PER_EM:
        raise BuildError(f"expected {UNITS_PER_EM} units per em")
    orders = regular.getGlyphOrder(), bold.getGlyphOrder()
    glyph_set, glyf = regular.getGlyphSet(), bold["glyf"]
    coarse = freetype.Face(str(regular_path)), freetype.Face(str(bold_path))
    fine = freetype.Face(str(regular_path)), freetype.Face(str(bold_path))
    for face in coarse:
        face.set_pixel_sizes(0, UNITS_PER_EM)
    for face in fine:
        face.set_pixel_sizes(0, UNITS_PER_EM * FINE)
    result = []
    for index in indices:
        names = orders[0][index], orders[1][index]
        found = measure_glyph(coarse, glyph_set, glyf, names, index, amount / 2, 1, False)
        if found is None:
            continue
        extra, missing, point, regular_ink, bold_ink = found
        if max(extra, point) > RECHECK:
            # A line drawn into a bitmap reaches up to a pixel beyond the outline, hence the finer bitmap.
            again = measure_glyph(fine, glyph_set, glyf, names, index, amount / 2, FINE, True)
            extra, missing, point = again[0], max(missing, again[1]), again[2]
        result.append((index, max(extra, missing, point), regular_ink, bold_ink))
    return result


def measure(pool, regular_path: Path, bold_path: Path, amount: float, indices: list[int]) -> dict[int, tuple]:
    """Measure glyphs of an emboldened font; returns {glyph ID: (stray, regular ink, bold ink)}."""
    chunks = [indices[start : start + MEASURE_CHUNK] for start in range(0, len(indices), MEASURE_CHUNK)]
    measured = {}
    for rows in pool.map(measure_chunk, [(regular_path, bold_path, amount, chunk) for chunk in chunks]):
        for index, stray, regular_ink, bold_ink in rows:
            measured[index] = (stray, regular_ink, bold_ink)
    return measured


def encoded_glyphs(font: TTFont) -> set[str]:
    """Return the glyphs that have a code point or a variation sequence."""
    names = set()
    for table in font["cmap"].tables:
        if table.format == 14:
            names.update(name for uvs in table.uvsDict.values() for _, name in uvs if name is not None)
        else:
            names.update(table.cmap.values())
    return names


def layout_glyphs(font: TTFont) -> set[str]:
    """Return the glyphs that GSUB, GPOS, GDEF or BASE mention.

    Every string in these tables that is a glyph name counts, so a feature tag
    that happens to be a glyph name makes that glyph count as mentioned.
    """
    glyphs = set(font.getGlyphOrder())
    found, seen = set(), set()
    stack = []
    for tag in ("GSUB", "GPOS", "GDEF", "BASE"):
        if tag in font:
            font[tag].ensureDecompiled(recurse=True)
            stack.append(font[tag].table)
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if item in glyphs:
                found.add(item)
        elif isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, (list, tuple)):
            stack.extend(item)
        elif hasattr(item, "__dict__") and id(item) not in seen:
            seen.add(id(item))
            stack.extend(vars(item).values())
    return found


def add_glyph(font: TTFont, free: list[str] | None, glyph: Glyph, like: str) -> str:
    """Add a glyph with the advances and the vertical origin of the glyph `like`.

    The glyph is stored in the first of the `free` glyphs if the font is full
    (free is not None), and appended to the font otherwise. Returns its name.
    """
    glyf = font["glyf"]
    hmtx = font["hmtx"].metrics
    if free is None:
        name = f"yinshui{len(font.getGlyphOrder()):05d}"
        if name in glyf.glyphs:
            raise BuildError(f"glyph name {name} is taken")
    elif free:
        name = free.pop(0)
    else:
        raise BuildError("the font is full and has no free glyph")
    glyf[name] = glyph  # extends the glyph order of the font if the name is new
    glyph.recalcBounds(glyf)
    hmtx[name] = (hmtx[like][0], glyph.xMin)
    if "vmtx" in font:
        vmtx = font["vmtx"].metrics
        origin = glyf[like].yMax + vmtx[like][1]
        vmtx[name] = (vmtx[like][0], origin - glyph.yMax)
    return name


def fix_punctuation(font: TTFont, reference: TTFont, spec: Font) -> list[str]:
    """Give the em dash and the midline ellipsis glyphs of their own where needed.

    Returns the changes made, as phrases for the description of the font.
    """
    cmap = font.getBestCmap()
    glyf = font["glyf"]
    free = None
    if len(font.getGlyphOrder()) == MAX_GLYPHS:
        # Glyphs that are empty, have no width, no code point and are not
        # mentioned in any layout table can be given a new outline.
        used = encoded_glyphs(reference) | layout_glyphs(reference)
        hmtx = font["hmtx"].metrics
        free = [
            name
            for name in font.getGlyphOrder()[1:]
            if name not in used and glyf[name].numberOfContours == 0 and hmtx[name][0] == 0
        ]
    added = []  # (new glyph, glyph whose vertical forms it shares)
    changes = []

    if spec.family.full_width_dash:
        # A rectangle as tall as U+2015, which is the dash the source font uses
        # for Chinese, and exactly as wide as its cell, so that two dashes in
        # a row join.
        bar = cmap[HORIZONTAL_BAR]
        if glyf[bar].numberOfContours != 1 or len(glyf[bar].coordinates) != 4:
            raise BuildError("U+2015 is not a plain bar")
        if font["hmtx"].metrics[bar][0] != UNITS_PER_EM:
            raise BuildError("U+2015 is not one em wide")
        left, right = 0, UNITS_PER_EM
        bottom, top = glyf[bar].yMin, glyf[bar].yMax
        pen = TTGlyphPen(None)
        pen.moveTo((left, bottom))
        pen.lineTo((left, top))
        pen.lineTo((right, top))
        pen.lineTo((right, bottom))
        pen.closePath()
        added.append((EM_DASH, add_glyph(font, free, pen.glyph(), bar), bar))
        changes.append("the em dash (U+2014) is a full-width bar")

    if MIDLINE_ELLIPSIS in cmap and cmap[MIDLINE_ELLIPSIS] == cmap[ELLIPSIS]:
        # While the two characters share a glyph, text copied from a PDF can
        # come out as U+22EF where U+2026 was typed.
        ellipsis = cmap[ELLIPSIS]
        added.append((MIDLINE_ELLIPSIS, add_glyph(font, free, copy.deepcopy(glyf[ellipsis]), ellipsis), ellipsis))
        changes.append("the midline ellipsis (U+22EF) has a glyph of its own")

    if not added:
        return changes
    for code, name, _ in added:
        for table in font["cmap"].tables:
            if table.format != 14 and code in table.cmap:
                table.cmap[code] = name
    # The new glyphs are in no layout table, so no feature replaces them, and
    # every engine shows them as they are. Vertical text is the exception: there
    # they are replaced by the same vertical forms as the glyphs they stand for.
    gsub = font["GSUB"].table
    vertical = {
        index
        for record in gsub.FeatureList.FeatureRecord
        if record.FeatureTag in VERTICAL_FEATURES
        for index in record.Feature.LookupListIndex
    }
    for _, name, like in added:
        count = 0
        for index in sorted(vertical):
            for subtable in gsub.LookupList.Lookup[index].SubTable:
                subtable = getattr(subtable, "ExtSubTable", subtable)
                if isinstance(subtable, otTables.SingleSubst) and like in subtable.mapping:
                    subtable.mapping[name] = subtable.mapping[like]
                    count += 1
        if not count:
            raise BuildError(f"glyph {like} has no vertical form")
    return changes


def convert(spec: Font, source: Path, target: Path) -> None:
    # The timestamps of the source font are kept, so that building the same
    # revision of this script twice gives identical files.
    font = TTFont(source, recalcTimestamp=False)
    # A second copy of the source font, for reading only: loading a table in
    # `font` means that it is compiled again when the font is saved.
    reference = TTFont(source)
    adjustment = spec.family.adjustment
    converted = "CFF " in font
    if converted:
        convert_outlines(font)
        changes = ["the outlines are converted to TrueType outlines"]
    elif adjustment is not None:
        adjust_glyphs(font, glyph_classes(reference), adjustment)
        # Without glyph names in the post table. pdfTeX goes through the names
        # for every font it embeds, which takes seconds for a font of this size.
        post = font["post"]
        post.formatType = 3.0
        post.extraNames = []
        post.mapping = {}
        changes = [
            f"the CJK glyphs are moved up by {adjustment.shift} units",
            f"the ideographs and kana are scaled by {adjustment.scale:g}",
        ]
        if spec.embolden:
            # Where Skia fails, the glyph keeps its regular outline. Such a
            # glyph does not pass the measurement that follows, like the glyphs
            # that Skia gets wrong, and is computed again by redo_glyphs.
            embolden_glyphs(font, font, spec.embolden, skia_outline)
            mark_bold(font)
            changes.append(f"the strokes are thickened by {spec.embolden:g} units")
    else:
        raise BuildError(f"{spec.source_name}: no adjustment is defined for this TrueType font")
    punctuation = fix_punctuation(font, reference, spec)
    rename(font, spec, changes + punctuation)
    if converted:
        if SIGNATURE_TABLE in font:
            del font[SIGNATURE_TABLE]
        font.save(target)
        return

    save_changed(font, source, ADJUSTED_TABLES + (PUNCTUATION_TABLES if punctuation else ()), target)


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


def verify_identity(spec: Font, src: TTFont, out: TTFont, check) -> None:
    """Check the names and the other fields that identify the font."""
    fam = spec.family
    check(out.sfntVersion == TRUETYPE_SFNT_VERSION, "not a TrueType-flavored font")
    check(f"{out['head'].fontRevision:.3f}" == VERSION, "head.fontRevision is not the Yinshui version")
    check(out["OS/2"].achVendID == VENDOR_ID, "OS/2.achVendID is not set")

    src_names = {(r.nameID, r.langID): r.toUnicode() for r in src["name"].names}
    out_names = {(r.nameID, r.langID): r.toUnicode() for r in out["name"].names}
    check(set(src_names) <= set(out_names), "a name record was lost")
    check(set(out_names) - set(src_names) <= {(10, 0x0409)}, "an unexpected name record was added")
    for key, text in out_names.items():
        name_id = key[0]
        if spec.embolden and name_id in SUBFAMILY_NAME_IDS:
            check(text == spec.style, f"name ID {name_id} is {text!r}")
        elif name_id in KEPT_NAME_IDS or name_id >= 256:
            check(text == src_names.get(key), f"name ID {name_id} changed")
        if name_id in FONT_NAME_IDS:
            lowered = text.lower()
            forbidden = (*fam.reserved, fam.upstream.lower(), fam.upstream_zh.lower())
            check(
                not any(word in lowered for word in forbidden),
                f"name ID {name_id} contains a name of the source font: {text!r}",
            )
    check(out["name"].getDebugName(6) == spec.ps_name, "PostScript name is wrong")
    check(out["name"].getDebugName(1) == fam.name, "family name is wrong")
    check(fam.name in (out["name"].getDebugName(10) or ""), "description does not name the font")


def verify_fields(src: TTFont, out: TTFont, tags, skipped: dict, check) -> None:
    """Check that the fields of rewritten tables keep their values."""
    for tag in tags:
        a, b = table_fields(src[tag]), table_fields(out[tag])
        for key in sorted(set(a) | set(b)):
            if key not in skipped.get(tag, ()):
                check(a.get(key) == b.get(key), f"{tag}.{key}: {a.get(key)!r} became {b.get(key)!r}")


def verify_punctuation(spec: Font, source: Path, target: Path, check) -> set[int]:
    """Check the glyphs added for the em dash and the midline ellipsis.

    Also checks that cmap and GSUB are otherwise those of the source font.
    Returns the glyph IDs of the added glyphs.
    """
    src, out = TTFont(source), TTFont(target)
    src_cmap = {code: src.getGlyphID(name) for code, name in src.getBestCmap().items()}
    out_cmap = {code: out.getGlyphID(name) for code, name in out.getBestCmap().items()}
    moved = [EM_DASH] if spec.family.full_width_dash else []
    if src_cmap.get(MIDLINE_ELLIPSIS) == src_cmap[ELLIPSIS]:
        moved.append(MIDLINE_ELLIPSIS)
    added = {out_cmap[code] for code in moved}
    check(len(added) == len(moved), "the em dash and the midline ellipsis share a glyph")
    check(out_cmap[ELLIPSIS] != out_cmap.get(MIDLINE_ELLIPSIS), "U+2026 and U+22EF share a glyph")

    # cmap: only the moved characters point elsewhere, and the same in every subtable.
    src_tables, out_tables = cmap_by_glyph_id(src), cmap_by_glyph_id(out)
    check([key for key, _ in src_tables] == [key for key, _ in out_tables], "set of cmap subtables changed")
    for (key, before), (_, after) in zip(src_tables, out_tables):
        if key[2] != 14:
            before = {code: out_cmap[code] if code in moved else gid for code, gid in before.items()}
        check(before == after, f"cmap subtable {key} is not the expected one")

    # The added glyphs take the place of free glyphs if the font is full, and follow the other glyphs otherwise.
    count = src["maxp"].numGlyphs
    src_order, out_order = src.getGlyphOrder(), out.getGlyphOrder()
    if count == MAX_GLYPHS:
        check(len(out_order) == count, "number of glyphs changed")
        if added:
            used = encoded_glyphs(src) | layout_glyphs(src)
            glyph_set = src.getGlyphSet()
            for gid in added:
                name = src_order[gid]
                free = name not in used and outline_stats(glyph_set, name)[1] is None
                check(free and src["hmtx"].metrics[name][0] == 0, f"glyph {gid} is not free in the source font")
    else:
        check(sorted(added) == list(range(count, count + len(added))), "the added glyphs do not follow the others")
        check(len(out_order) == count + len(added), "unexpected number of glyphs")

    glyf, hmtx = out["glyf"], out["hmtx"].metrics
    vmtx = out["vmtx"].metrics if "vmtx" in out else None

    def same_metrics(name: str, like: str) -> bool:
        if hmtx[name] != (hmtx[like][0], glyf[name].xMin):
            return False
        return vmtx is None or (
            vmtx[name][0] == vmtx[like][0] and glyf[name].yMax + vmtx[name][1] == glyf[like].yMax + vmtx[like][1]
        )

    stands_for = {}  # added glyph -> glyph whose vertical forms it shares
    if EM_DASH in moved:
        dash, bar = out_order[out_cmap[EM_DASH]], out_order[out_cmap[HORIZONTAL_BAR]]
        stands_for[dash] = bar
        left, right, bottom, top = 0, UNITS_PER_EM, glyf[bar].yMin, glyf[bar].yMax
        corners = {(left, bottom), (left, top), (right, top), (right, bottom)}
        is_bar = glyf[dash].numberOfContours == 1 and len(glyf[dash].coordinates) == 4
        check(is_bar and set(glyf[dash].coordinates) == corners, "the em dash is not the expected bar")
        check(hmtx[bar][0] == UNITS_PER_EM and same_metrics(dash, bar), "the em dash has unexpected metrics")
    if MIDLINE_ELLIPSIS in moved:
        midline, ellipsis = out_order[out_cmap[MIDLINE_ELLIPSIS]], out_order[out_cmap[ELLIPSIS]]
        stands_for[midline] = ellipsis
        a, b = glyf[midline].getCoordinates(glyf), glyf[ellipsis].getCoordinates(glyf)
        same_outline = (list(a[0]), list(a[1]), bytes(a[2])) == (list(b[0]), list(b[1]), bytes(b[2]))
        check(same_outline, "the midline ellipsis is not a copy of the ellipsis")
        check(same_metrics(midline, ellipsis), "the midline ellipsis has unexpected metrics")

    # GSUB: the added glyphs occur only in the vertical features, with the
    # vertical forms of the glyphs they stand for. Without these entries the
    # table must compile to the same data as that of the source font.
    if not added:
        check(src.reader["GSUB"] == out.reader["GSUB"], "table GSUB differs from the source font")
        return added
    gsub = out["GSUB"].table
    vertical = {
        index
        for record in gsub.FeatureList.FeatureRecord
        if record.FeatureTag in VERTICAL_FEATURES
        for index in record.Feature.LookupListIndex
    }
    found = set()
    for index, lookup in enumerate(gsub.LookupList.Lookup):
        for subtable in lookup.SubTable:
            subtable = getattr(subtable, "ExtSubTable", subtable)
            if not isinstance(subtable, otTables.SingleSubst):
                continue
            for name, like in stands_for.items():
                if name in subtable.mapping:
                    expected = index in vertical and subtable.mapping.get(like) == subtable.mapping[name]
                    check(expected, f"glyph {out.getGlyphID(name)} has an unexpected substitution")
                    del subtable.mapping[name]
                    found.add(name)
    check(found == set(stands_for), "an added glyph has no vertical form")
    check(out["GSUB"].compile(out) == src["GSUB"].compile(src), "GSUB differs from the source font")
    return added


def verify_converted(src: TTFont, out: TTFont, added: set[int], check) -> str:
    """Compare a font with converted outlines with its source font."""
    expected_tables = (set(src.keys()) - set(CFF_ONLY_TABLES) - {SIGNATURE_TABLE}) | {"glyf", "loca"}
    check(set(out.keys()) == expected_tables, f"table set is {sorted(out.keys())}")
    for tag in UNTOUCHED_TABLES:
        check(src.reader[tag] == out.reader[tag], f"table {tag} differs from the source font")

    # The extents in vhea are derived from the top side bearings, which are
    # recomputed. The numbers of metrics say how many glyphs at the end of the
    # font share one advance, which changes if one of them gets an outline; the
    # advances themselves are compared glyph by glyph below.
    skipped = {
        "head": {"fontRevision", "checkSumAdjustment", "indexToLocFormat"},
        "hhea": {"numberOfHMetrics"},
        "vhea": {"minTopSideBearing", "minBottomSideBearing", "yMaxExtent", "numberOfVMetrics"},
        "OS/2": {"achVendID"},
    }
    verify_fields(src, out, ("head", "hhea", "vhea", "OS/2", "post"), skipped, check)

    # Metrics and outlines, glyph by glyph. The converted font has no glyph
    # names, so glyphs are matched by glyph ID.
    src_order, out_order = src.getGlyphOrder(), out.getGlyphOrder()
    check(len(src_order) == len(out_order), "number of glyphs changed")
    src_glyphs, out_glyphs = src.getGlyphSet(), out.getGlyphSet()
    src_hmtx, out_hmtx = src["hmtx"].metrics, out["hmtx"].metrics
    src_vmtx, out_vmtx = src["vmtx"].metrics, out["vmtx"].metrics
    vorg, glyf = src["VORG"], out["glyf"]
    worst_bounds = worst_area = 0.0
    for gid, (s, o) in enumerate(zip(src_order, out_order)):
        if gid in added:
            continue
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
    return (
        f"{len(out_order)} glyphs converted, bounding boxes within {worst_bounds:.2f} units, "
        f"mean outline offset within {worst_area:.2f} units"
    )


def level_1_hanzi() -> list[str]:
    """Return the 3755 level-1 hanzi of GB 2312."""
    # They fill rows 16 to 55; the last five cells of row 55 are empty.
    return [
        bytes([row, cell]).decode("gb2312")
        for row in range(0xB0, 0xD8)
        for cell in range(0xA1, 0xFA if row == 0xD7 else 0xFF)
    ]


def hanzi_centre(font: TTFont) -> float:
    """Return the mean height of the ink centroid of the GB 2312 level-1 hanzi."""
    glyph_set = font.getGlyphSet()
    cmap = font.getBestCmap()
    heights = []
    for character in level_1_hanzi():
        pen = StatisticsPen(glyphset=glyph_set)
        glyph_set[cmap[ord(character)]].draw(pen)
        heights.append(pen.meanY)
    return sum(heights) / len(heights)


def verify_adjusted(spec: Font, src: TTFont, out: TTFont, added: set[int], check) -> str:
    """Compare a font with adjusted glyphs with its source font."""
    adjustment = spec.family.adjustment
    check(set(out.keys()) == set(src.keys()) - {SIGNATURE_TABLE}, f"table set is {sorted(out.keys())}")
    # cmap and GSUB are compared by verify_punctuation.
    for tag in sorted(set(out.keys()) - set(ADJUSTED_TABLES) - set(PUNCTUATION_TABLES) - {"GlyphOrder"}):
        check(src.reader[tag] == out.reader[tag], f"table {tag} differs from the source font")

    # The skipped fields are counts, extents and maxima derived from the
    # glyphs, and the glyph names, which the post table no longer has.
    skipped = {
        "head": {"fontRevision", "checkSumAdjustment", "xMin", "yMin", "xMax", "yMax"},
        "hhea": {"minLeftSideBearing", "minRightSideBearing", "xMaxExtent", "numberOfHMetrics"},
        "vhea": {"minTopSideBearing", "minBottomSideBearing", "yMaxExtent", "numberOfVMetrics"},
        "maxp": {
            "numGlyphs",
            "maxPoints",
            "maxContours",
            "maxCompositePoints",
            "maxCompositeContours",
            "maxComponentElements",
            "maxComponentDepth",
        },
        "OS/2": {"achVendID"},
        "post": {"formatType", "extraNames", "mapping", "glyphOrder"},
    }
    tags = [tag for tag in ("head", "hhea", "vhea", "maxp", "OS/2", "post") if tag in src]
    verify_fields(src, out, tags, skipped, check)
    check(out["post"].formatType == 3.0, "the post table still has glyph names")

    # Every glyph, point by point. The classes are computed from the source
    # font; the glyphs are matched by glyph ID.
    classes = glyph_classes(src)
    src_order, out_order = src.getGlyphOrder(), out.getGlyphOrder()
    src_glyf, out_glyf = src["glyf"], out["glyf"]
    src_hmtx, out_hmtx = src["hmtx"].metrics, out["hmtx"].metrics
    src_vmtx, out_vmtx = (src["vmtx"].metrics, out["vmtx"].metrics) if "vmtx" in src else (None, None)
    counts = {MOVE: 0, SCALE: 0}
    for gid, (s, o) in enumerate(zip(src_order, out_order)):
        if gid in added:
            continue
        kind = classes.get(s)
        s_glyph, o_glyph = src_glyf[s], out_glyf[o]
        check(src_hmtx[s][0] == out_hmtx[o][0], f"glyph {gid}: advance width changed")
        if src_vmtx is not None:
            check(src_vmtx[s][0] == out_vmtx[o][0], f"glyph {gid}: advance height changed")
        s_points, s_ends, s_flags = s_glyph.getCoordinates(src_glyf)
        o_points, o_ends, o_flags = o_glyph.getCoordinates(out_glyf)
        if kind and s_glyph.numberOfContours != 0:
            counts[kind] += 1
            expected = [adjusted_point(x, y, kind, adjustment) for x, y in s_points]
            check(not o_glyph.isComposite(), f"glyph {gid}: still a composite glyph")
        else:
            expected = list(s_points)
            check(s_glyph.isComposite() == o_glyph.isComposite(), f"glyph {gid}: composite structure changed")
        check(list(o_points) == expected, f"glyph {gid}: outline is not the expected one")
        check(list(o_ends) == list(s_ends), f"glyph {gid}: contours changed")
        check([f & 1 for f in o_flags] == [f & 1 for f in s_flags], f"glyph {gid}: on-curve flags changed")
        if s_glyph.numberOfContours == 0:
            check(src_hmtx[s] == out_hmtx[o], f"glyph {gid}: left side bearing of an empty glyph changed")
            continue
        check(out_hmtx[o][1] == o_glyph.xMin, f"glyph {gid}: left side bearing is not xMin")
        if src_vmtx is not None:
            check(
                o_glyph.yMax + out_vmtx[o][1] == s_glyph.yMax + src_vmtx[s][1],
                f"glyph {gid}: vertical origin moved",
            )

    before, after = hanzi_centre(src), hanzi_centre(out)
    check(
        abs(after - FACE_CENTRE[1]) <= CENTRE_TOLERANCE,
        f"hanzi are centred at {after:.1f} units, expected {FACE_CENTRE[1]} within {CENTRE_TOLERANCE}",
    )
    return (
        f"{len(out_order)} glyphs, {counts[SCALE]} moved and scaled, {counts[MOVE]} moved, "
        f"hanzi centred at {before:.1f} -> {after:.1f} units"
    )


def verify_emboldened(spec: Font, regular: TTFont, out: TTFont, measured: dict, redone: int, check) -> str:
    """Compare an emboldened font with the regular Yinshui font of its family.

    The regular font has passed its own checks against the source font.
    `measured` comes from measure(); `redone` glyphs were computed by Clipper.
    """
    check(set(out.keys()) == set(regular.keys()), f"table set is {sorted(out.keys())}")
    for tag in sorted(set(out.keys()) - set(EMBOLDENED_TABLES) - {"GlyphOrder"}):
        check(regular.reader[tag] == out.reader[tag], f"table {tag} differs from the regular font")

    # The skipped fields are extents and maxima derived from the glyphs, and
    # the fields that mark the font as bold.
    skipped = {
        "head": {"checkSumAdjustment", "xMin", "yMin", "xMax", "yMax", "macStyle"},
        "hhea": {"minLeftSideBearing", "minRightSideBearing", "xMaxExtent"},
        "vhea": {"minTopSideBearing", "minBottomSideBearing", "yMaxExtent"},
        "maxp": {"maxPoints", "maxContours", "maxCompositePoints", "maxCompositeContours"},
        "OS/2": {"usWeightClass", "fsSelection", "panose"},
    }
    verify_fields(regular, out, [tag for tag in skipped if tag in regular], skipped, check)
    os2, regular_os2 = out["OS/2"], regular["OS/2"]
    check(os2.usWeightClass == 700, f"OS/2.usWeightClass is {os2.usWeightClass}")
    check(
        os2.fsSelection == (regular_os2.fsSelection | FS_BOLD) & ~FS_REGULAR,
        f"OS/2.fsSelection is {os2.fsSelection:#x}",
    )
    check(out["head"].macStyle == regular["head"].macStyle | 1, f"head.macStyle is {out['head'].macStyle:#x}")
    panose, regular_panose = vars(os2.panose), vars(regular_os2.panose)
    check(
        panose == {**regular_panose, "bWeight": PANOSE_BOLD},
        f"OS/2.panose is {panose}",
    )

    # Names: only the style and what is derived from it differs.
    names = {(r.nameID, r.langID): r.toUnicode() for r in out["name"].names}
    regular_names = {(r.nameID, r.langID): r.toUnicode() for r in regular["name"].names}
    check(set(names) == set(regular_names), "the set of name records differs from the regular font")
    for key, text in regular_names.items():
        name_id = key[0]
        if name_id in SUBFAMILY_NAME_IDS:
            check(text == REGULAR and names.get(key) == spec.style, f"name ID {name_id} is {names.get(key)!r}")
        elif name_id == FULL_NAME_ID:
            expected = f"{text.removesuffix(' ' + REGULAR)} {spec.style}"
            check(names.get(key) == expected, f"name ID {name_id} is {names.get(key)!r}")
        elif name_id not in (3, 6, 10):  # unique identifier, PostScript name and description
            check(names.get(key) == text, f"name ID {name_id} differs from the regular font")
    check(
        f"thickened by {spec.embolden:g} units" in (out["name"].getDebugName(10) or ""), "description lacks the amount"
    )

    # Glyphs: the same glyphs in the same order, with the same advances and
    # vertical origins. Simple glyphs have new outlines; composite glyphs are
    # the same compositions as before.
    order, regular_order = out.getGlyphOrder(), regular.getGlyphOrder()
    check(len(order) == len(regular_order), "number of glyphs differs from the regular font")
    glyf, regular_glyf = out["glyf"], regular["glyf"]
    hmtx, regular_hmtx = out["hmtx"].metrics, regular["hmtx"].metrics
    vmtx, regular_vmtx = (out["vmtx"].metrics, regular["vmtx"].metrics) if "vmtx" in regular else (None, None)
    simple = 0
    for gid, (o, r) in enumerate(zip(order, regular_order)):
        o_glyph, r_glyph = glyf[o], regular_glyf[r]
        check(hmtx[o][0] == regular_hmtx[r][0], f"glyph {gid}: advance width changed")
        if vmtx is not None:
            check(vmtx[o][0] == regular_vmtx[r][0], f"glyph {gid}: advance height changed")
        check(o_glyph.isComposite() == r_glyph.isComposite(), f"glyph {gid}: composite structure changed")
        if r_glyph.numberOfContours == 0:
            check(o_glyph.numberOfContours == 0, f"glyph {gid}: an empty glyph has an outline")
            check(hmtx[o] == regular_hmtx[r], f"glyph {gid}: left side bearing of an empty glyph changed")
            check(gid not in measured, f"glyph {gid}: an empty glyph has ink")
            continue
        if r_glyph.isComposite() and o_glyph.isComposite():
            parts = [
                [(font.getGlyphID(c.glyphName), c.x, c.y, c.flags, getattr(c, "transform", None)) for c in g.components]
                for font, g in ((out, o_glyph), (regular, r_glyph))
            ]
            check(parts[0] == parts[1], f"glyph {gid}: components changed")
        else:
            simple += 1
            check(o_glyph.numberOfContours > 0, f"glyph {gid}: the outline is gone")
            check(not o_glyph.program.getBytecode(), f"glyph {gid}: has instructions")
        check(hmtx[o][1] == o_glyph.xMin, f"glyph {gid}: left side bearing is not xMin")
        if vmtx is not None:
            check(
                o_glyph.yMax + vmtx[o][1] == r_glyph.yMax + regular_vmtx[r][1],
                f"glyph {gid}: vertical origin moved",
            )
        # Every glyph with an outline has been measured, and none strays too far.
        if gid not in measured:
            check(False, f"glyph {gid}: has no ink at {UNITS_PER_EM} pixels per em, so it was not measured")
        elif measured[gid][0] > MAX_STRAY:
            stray = measured[gid][0]
            check(False, f"glyph {gid}: strays {stray:.2f} units from the thickened regular outline")

    cmap = out.getBestCmap()
    hanzi = [measured.get(out.getGlyphID(cmap[ord(character)])) for character in level_1_hanzi()]
    check(None not in hanzi, "a level-1 hanzi was not measured")
    ink = sum(row[2] for row in hanzi if row) / sum(row[1] for row in hanzi if row)
    check(
        abs(ink - BOLD_INK) <= BOLD_INK_TOLERANCE,
        f"the level-1 hanzi have {ink:.1%} of the regular ink, expected {BOLD_INK:.0%} within {BOLD_INK_TOLERANCE:.0%}",
    )
    worst = max((row[0] for row in measured.values()), default=0.0)
    return (
        f"{len(order)} glyphs, strokes thickened by {spec.embolden:g} units, {redone} of {simple} outlines computed "
        f"by Clipper, largest stray {worst:.2f} units, level-1 hanzi have {ink:.1%} of the regular ink"
    )


def verify(
    spec: Font, source: Path, target: Path, regular: Path | None = None, measured: dict | None = None, redone: int = 0
) -> tuple[list[str], str]:
    """Compare a Yinshui font with its source font.

    An emboldened font is compared with the regular Yinshui font of its
    family as well, which is at `regular`; `measured` and `redone` are passed
    on to verify_emboldened.

    Returns the list of failed checks and a summary for the build report.
    """
    errors: list[str] = []

    def check(condition: bool, message: str) -> None:
        if not condition:
            errors.append(message)

    src = TTFont(source)
    out = TTFont(target)
    verify_identity(spec, src, out, check)
    added = verify_punctuation(spec, source, target, check)
    if spec.embolden:
        summary = verify_emboldened(spec, TTFont(regular), out, measured or {}, redone, check)
    elif "CFF " in src:
        summary = verify_converted(src, out, added, check)
    else:
        summary = verify_adjusted(spec, src, out, added, check)
    if added:
        summary += f", {len(added)} glyph{'s' if len(added) > 1 else ''} added for the punctuation"
    return errors, summary


def finish(spec: Font, partial: Path, errors: list[str], summary: str) -> str:
    """Keep a font that passed its checks, and delete one that did not; returns the summary with the file size."""
    summary = f"{partial.stat().st_size / 1e6:.1f} MB, {summary}"
    if errors:
        partial.unlink()
    else:
        partial.replace(partial.with_name(spec.file_name))
    return summary


def build_one(job: tuple[Font, Path, Path]) -> tuple[Font, list[str], str, float]:
    spec, source, out_dir = job
    started = time.monotonic()
    partial = out_dir / (spec.file_name + ".part")
    convert(spec, source, partial)
    errors, summary = verify(spec, source, partial)
    return spec, errors, finish(spec, partial, errors, summary), time.monotonic() - started


def draft_emboldened(job: tuple[Font, Path, Path]) -> float:
    """Write an emboldened font with the outlines that Skia computes; returns the seconds it took."""
    spec, source, out_dir = job
    started = time.monotonic()
    convert(spec, source, out_dir / (spec.file_name + ".part"))
    return time.monotonic() - started


def build_emboldened(job: tuple[Font, Path, Path], pool, seconds: float) -> tuple[Font, list[str], str, float]:
    """Measure the draft of an emboldened font, compute the glyphs that fail again, and verify the result.

    The regular font of the family has to be in the output directory. The
    glyphs are measured by the processes of `pool`.
    """
    spec, source, out_dir = job
    started = time.monotonic()
    partial = out_dir / (spec.file_name + ".part")
    regular = out_dir / f"{spec.family.ps_name}-{REGULAR}.ttf"
    count = TTFont(partial, lazy=True)["maxp"].numGlyphs
    measured = measure(pool, regular, partial, spec.embolden, list(range(count)))
    failed = sorted(index for index, row in measured.items() if row[0] > MAX_STRAY)
    redone = 0
    if failed:
        redone, changed = redo_glyphs(regular, partial, spec.embolden, failed)
        for index in changed:
            measured.pop(index, None)
        measured.update(measure(pool, regular, partial, spec.embolden, changed))
    errors, summary = verify(spec, source, partial, regular, measured, redone)
    return spec, errors, finish(spec, partial, errors, summary), seconds + time.monotonic() - started


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, default=ROOT / "cache", help="directory for downloaded source fonts")
    parser.add_argument("--out", type=Path, default=ROOT / "dist", help="output directory")
    parser.add_argument("--jobs", type=int, default=min(len(FONTS), os.cpu_count() or 1), help="number of processes")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args()

    sources = [fetch(spec, args.cache) for spec in FONTS]

    args.out.mkdir(parents=True, exist_ok=True)
    jobs = [(spec, source, args.out) for spec, source in zip(FONTS, sources)]
    plain = [job for job in jobs if not job[0].embolden]
    emboldened = [job for job in jobs if job[0].embolden]
    failed: set[str] = set()
    built: list[str] = []

    def report(spec: Font, errors: list[str], summary: str, seconds: float) -> None:
        print(f"{spec.file_name}: {summary}, {seconds:.0f} s", flush=True)
        if errors:
            failed.add(spec.file_name)
            for message in errors[:20]:
                print(f"  FAILED: {message}", file=sys.stderr)
            if len(errors) > 20:
                print(f"  ... and {len(errors) - 20} more failed checks", file=sys.stderr)
        else:
            built.append(spec.file_name)

    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        # The drafts take the longest and need nothing from the other fonts.
        drafts = [pool.submit(draft_emboldened, job) for job in emboldened]
        for result in pool.map(build_one, plain):
            report(*result)
        for job, draft in zip(emboldened, drafts):
            seconds = draft.result()
            spec = job[0]
            partial = args.out / (spec.file_name + ".part")
            if f"{spec.family.ps_name}-{REGULAR}.ttf" in failed:
                partial.unlink()
                report(spec, ["the regular font of the family failed its checks"], "not verified", seconds)
            else:
                report(*build_emboldened(job, pool, seconds))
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
