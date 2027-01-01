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
"""Package the Yinshui fonts for CTAN and submit the package.

    ctan.py notes     print the changelog entry of the current version
    ctan.py pack      typeset the documentation and write the archive for CTAN
    ctan.py submit    have CTAN validate an archive, and upload it with --send

CTAN takes submissions without credentials; the name and the email address of
the uploader are part of the form. They are read from the command line or from
the environment, and are not stored in this repository.
"""

from __future__ import annotations

import argparse
import calendar
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# What CTAN records about the package. The identifiers of licences and topics
# are those of https://ctan.org/json/2.0/licenses and .../topics.
PKG = "yinshui"
CTAN_PATH = "/fonts/yinshui"
AUTHOR = "CTeX-org"
LICENSES = ("ofl", "apache2")  # the fonts; the build script and the documentation
TOPICS = ("font", "font-cjk", "font-ttf", "chinese")
SUMMARY = "Chinese fonts in the styles Song, Hei, Kai and Fangsong, with TrueType outlines"
DESCRIPTION = (
    "Yinshui provides seven Chinese fonts in four styles for the ctex bundle to fall back on "
    "where the operating system provides no Chinese fonts. Song and Hei each come in Regular "
    "and Bold. For Kai, WenKai remains the default and QuanKai is an alternative. "
    "Both Kai families and ZhuqueFang (Fangsong) come in Regular only. "
    "All fonts have TrueType outlines, so pdfTeX can embed them as well as XeTeX, LuaTeX and dvipdfmx. "
    "The fonts are Modified Versions of Source Han Serif, Source Han Sans, LXGW WenKai GB Lite, "
    "TW-Kai and Zhuque Fangsong, renamed as the SIL Open Font License asks."
)
REPOSITORY = "https://github.com/CTeX-org/yinshui"
BUGTRACKER = "https://github.com/CTeX-org/yinshui/issues"

# CTAN can be replaced by a test server.
CTAN_URL = os.environ.get("CTAN_URL", "https://ctan.org").rstrip("/")
USER_AGENT = f"{PKG}-ctan-upload"
TIMEOUT = 900  # seconds; the archive is tens of megabytes

# Files of the repository that go into the archive, by their name there.
PACKAGED_FILES = {
    "README.md": "ctan/README.md",
    "OFL.txt": "OFL.txt",
    "LICENSE": "LICENSE",
    "CHANGELOG.md": "CHANGELOG.md",
    "build.py": "build.py",
    "requirements.txt": "requirements.txt",
    **{
        f"quankai/{name}": f"quankai/{name}"
        for name in (
            "build.py",
            "mainland.py",
            "optical.py",
            "strokes.tsv",
            "extended.tsv",
            "feet.tsv",
            "moon.tsv",
            "rain.tsv",
            "grass.tsv",
            "dots.tsv",
            "candidates.py",
            "test_quankai.py",
            "review.tsv",
        )
    },
}
DOCUMENTATION = "yinshui"  # ctan/yinshui.tex, typeset to yinshui.pdf
# CTAN accepts ASCII letters, digits, minus and underscore in directory names,
# and expects file names to start with a letter.
FILE_NAME = re.compile(r"[A-Za-z][A-Za-z0-9._-]*")


class CtanError(Exception):
    pass


def font_version() -> str:
    """Return VERSION of build.py without importing it, which needs fontTools."""
    match = re.search(r'^VERSION = "([0-9.]+)"$', (ROOT / "build.py").read_text(encoding="utf-8"), re.MULTILINE)
    if not match:
        raise CtanError("build.py has no VERSION")
    return match.group(1)


def changelog_entry(version: str) -> str:
    """Return the text under the heading of the version in CHANGELOG.md."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    match = re.search(rf"^## {re.escape(version)}\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    entry = match.group(1).strip() if match else ""
    if not entry:
        raise CtanError(f"CHANGELOG.md has no entry for version {version}")
    return entry + "\n"


def release_date() -> datetime.date:
    """Return the date the package is dated with: that of the commit it is built from."""
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if not epoch:
        command = ["git", "-C", str(ROOT), "log", "-1", "--format=%ct"]
        result = subprocess.run(command, check=False, capture_output=True, text=True)
        epoch = result.stdout.strip() if result.returncode == 0 else ""
    if not epoch:
        raise CtanError("cannot tell the date of the release; set SOURCE_DATE_EPOCH")
    moment = time.gmtime(int(epoch))
    return datetime.date(moment.tm_year, moment.tm_mon, moment.tm_mday)


def embedded_fonts(pdf: bytes) -> set[str]:
    """Return the PostScript names of the fonts embedded in a PDF file."""
    pattern = re.compile(rb"/FontName\s*/(?:[A-Z]{6}\+)?([A-Za-z0-9-]+)")
    names = set(pattern.findall(pdf))
    for stream in re.finditer(rb"stream\r?\n(.*?)endstream", pdf, re.DOTALL):
        try:
            names.update(pattern.findall(zlib.decompressobj().decompress(stream.group(1))))
        except zlib.error:
            continue
    return {name.decode("ascii") for name in names}


def typeset(source: str, fonts: Path, date: datetime.date, expected: list[str]) -> bytes:
    """Typeset the documentation with XeLaTeX and return the PDF file."""
    env = dict(os.environ)
    # Where XeTeX finds the fonts by file name; the trailing separator keeps the default path.
    env["TTFONTS"] = str(fonts.resolve()) + os.pathsep
    env["SOURCE_DATE_EPOCH"] = str(calendar.timegm(date.timetuple()))
    env["FORCE_SOURCE_DATE"] = "1"
    with tempfile.TemporaryDirectory() as work:
        Path(work, f"{DOCUMENTATION}.tex").write_text(source, encoding="utf-8")
        for _ in range(2):  # the second run resolves the references
            result = subprocess.run(
                ["xelatex", "-interaction=nonstopmode", "-halt-on-error", f"{DOCUMENTATION}.tex"],
                check=False,
                cwd=work,
                env=env,
                capture_output=True,
                text=True,
                errors="replace",
            )
            if result.returncode != 0:
                raise CtanError("XeLaTeX failed:\n" + result.stdout[-3000:])
        log = Path(work, f"{DOCUMENTATION}.log").read_text(encoding="utf-8", errors="replace")
        # A run can succeed and still leave holes in the pages.
        for problem in ("Missing character", "undefined references", "Overfull \\hbox"):
            if problem in log:
                lines = [line for line in log.splitlines() if problem in line]
                raise CtanError(f"the documentation has problems: {lines[0]} ({len(lines)} such lines)")
        pdf = Path(work, f"{DOCUMENTATION}.pdf").read_bytes()
    missing = sorted(set(expected) - embedded_fonts(pdf))
    if not pdf.startswith(b"%PDF") or missing:
        raise CtanError(f"the documentation does not embed {', '.join(missing) or 'any font'}")
    return pdf


def check_archive(path: Path, version: str, fonts: list[str] | None = None) -> None:
    """Check an archive against the rules of CTAN and against the version it should hold.

    At pack time require the exact manifest. Submission may use an older release
    with a different manifest, but still requires a font and the core files.
    """
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as error:
        raise CtanError(f"cannot read the archive {path}: {error}") from error
    with archive:
        names = archive.namelist()
        problems = []
        if not names or not all(name.startswith(f"{PKG}/") for name in names):
            problems.append(f"the archive must hold one top-level directory, {PKG}")
        for name in names:
            if not all(FILE_NAME.fullmatch(part) for part in name.split("/")):
                problems.append(f"unsuitable name {name}")
        if len(names) != len(set(names)):
            problems.append("the archive contains duplicate names")
        members = {name.removeprefix(f"{PKG}/"): name for name in names if name.startswith(f"{PKG}/")}
        required = {"README.md", f"{DOCUMENTATION}.pdf", "OFL.txt", "build.py"}
        if fonts is not None:
            required.update(PACKAGED_FILES, fonts, [f"{DOCUMENTATION}.tex"])
            for name in sorted(members.keys() - required):
                problems.append(f"unexpected file {name}")
        for name in sorted(required - members.keys()):
            problems.append(f"{name} is missing")
        if not any("/" not in name and name.endswith(".ttf") for name in members):
            problems.append("the archive holds no font")
        if "build.py" in members:
            script = archive.read(members["build.py"]).decode("utf-8", errors="replace")
            if f'\nVERSION = "{version}"\n' not in script:
                problems.append(f"the archive is not that of version {version}")
    if problems:
        raise CtanError(f"{path.name}: " + "; ".join(problems))


def pack(args: argparse.Namespace) -> None:
    # Both need fontTools, like building the fonts.
    from fontTools.ttLib import TTFont

    import build

    version = build.VERSION
    changelog_entry(version)  # every packaged version has an entry
    date = release_date()
    for origin in PACKAGED_FILES.values():
        if not (ROOT / origin).is_file():
            raise CtanError(f"{origin} is missing")
    # The packaged build must come with every table that it reads.
    tables = re.findall(r'"([a-z]+\.tsv)"', (ROOT / "quankai/mainland.py").read_text(encoding="utf-8"))
    for name in tables:
        if f"quankai/{name}" not in PACKAGED_FILES:
            raise CtanError(f"quankai/{name} is not packaged")
    for spec in build.FONTS:
        path = args.fonts / spec.file_name
        if not path.is_file():
            raise CtanError(f"{path} is missing; run build.py first")
        stated = TTFont(path, lazy=True)["name"].getDebugName(5) or ""
        if not stated.startswith(f"Version {version};"):
            raise CtanError(f"{path} is not a font of version {version}: {stated!r}")

    by_name = {family.ps_name: family for family in (spec.family for spec in build.FONTS)}
    values = {
        "version": version,
        "date": date.isoformat(),
        "song": build.SONG.upstream_version,
        "hei": build.HEI.upstream_version,
        "wenkai": build.WENKAI.upstream_version,
        "quankai": build.QUANKAI.upstream_version,
        "zhuque": build.ZHUQUE.upstream_version,
        "wenkai-shift": str(build.WENKAI.adjustment.shift),
        "wenkai-scale": f"{build.WENKAI.adjustment.scale:g}",
        "zhuque-shift": str(build.ZHUQUE.adjustment.shift),
        "zhuque-scale": f"{build.ZHUQUE.adjustment.scale:g}",
    }
    source = (ROOT / "ctan" / f"{DOCUMENTATION}.tex").read_text(encoding="utf-8")
    source = re.sub(r"@@([a-z-]+)@@", lambda match: values[match.group(1)], source)
    pdf = typeset(source, args.fonts, date, [spec.ps_name for spec in build.FONTS])

    members = {name: (ROOT / origin).read_bytes() for name, origin in PACKAGED_FILES.items()}
    members[f"{DOCUMENTATION}.tex"] = source.encode("utf-8")
    members[f"{DOCUMENTATION}.pdf"] = pdf
    for spec in build.FONTS:
        members[spec.file_name] = (args.fonts / spec.file_name).read_bytes()

    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / f"{PKG}-{version}-ctan.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(members):
            info = zipfile.ZipInfo(f"{PKG}/{name}", (date.year, date.month, date.day, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, members[name], compresslevel=9)
    check_archive(target, version, [spec.file_name for spec in build.FONTS])
    size = target.stat().st_size / 1e6
    print(f"wrote {target} ({size:.1f} MB, {len(members)} files, {len(by_name)} families, dated {date})")


def request(url: str, body: bytes | None = None, content_type: str | None = None) -> tuple[int, bytes]:
    """Send a GET request, or a POST request if there is a body; return the status and the answer."""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if content_type:
        headers["Content-Type"] = content_type
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=TIMEOUT) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
    except (urllib.error.URLError, TimeoutError) as error:
        raise CtanError(f"cannot reach {url}: {error}") from error


def multipart(fields: list[tuple[str, str]], path: Path) -> tuple[bytes, str]:
    """Encode the fields and the archive as multipart/form-data."""
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields:
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'.encode() + value.encode("utf-8")
        )
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        f"Content-Type: application/zip\r\n\r\n".encode()
        + path.read_bytes()
    )
    return b"\r\n".join(parts) + f"\r\n--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def messages(status: int, answer: bytes) -> list[list[str]]:
    """Return the messages of CTAN, each a list that starts with ERROR, WARNING or INFO."""
    try:
        parsed = json.loads(answer.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        parsed = None
    if not isinstance(parsed, list) or not all(isinstance(item, list) and item for item in parsed):
        raise CtanError(f"unexpected answer from CTAN (HTTP {status}): {answer[:300]!r}")
    return [[str(part) for part in item] for item in parsed]


def report(found: list[list[str]]) -> bool:
    """Print the messages of CTAN; return whether there is an error among them."""
    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    for level, *rest in found:
        line = f"{level}: {': '.join(rest)}"
        prefix = {"ERROR": "::error::", "WARNING": "::warning::"}.get(level, "") if in_actions else ""
        print(f"{prefix}CTAN {line}")
    return any(level == "ERROR" for level, *_ in found)


def submit(args: argparse.Namespace) -> None:
    version = args.version
    if not re.fullmatch(r"[0-9]+\.[0-9]+", version):
        raise CtanError(f"{version!r} is not a version number")
    if not args.uploader or not args.email:
        raise CtanError("the name and the email address of the uploader are required")
    check_archive(args.archive, version)

    # Is the package on CTAN already, and where?
    status, answer = request(f"{CTAN_URL}/json/2.0/pkg/{PKG}")
    if status == 200:
        known = json.loads(answer.decode("utf-8"))
        update = True
        path = (known.get("ctan") or {}).get("path") or CTAN_PATH
        current = (known.get("version") or {}).get("number")
        if current == version:
            raise CtanError(f"version {version} is on CTAN already")
        print(f"{PKG} is on CTAN at {path}, version {current}: submitting an update")
    elif status == 404:
        update, path = False, CTAN_PATH
        print(f"{PKG} is not on CTAN: submitting a new package for {path}")
    else:
        raise CtanError(f"cannot tell whether {PKG} is on CTAN (HTTP {status})")

    fields = [
        ("pkg", PKG),
        ("version", version),
        ("author", AUTHOR),
        ("uploader", args.uploader),
        ("email", args.email),
        ("ctanPath", path),
        ("summary", SUMMARY),
        ("description", DESCRIPTION),
        ("update", "true" if update else "false"),
        ("repository", REPOSITORY),
        ("bugtracker", BUGTRACKER),
        *(("license", licence) for licence in LICENSES),
        *(("topic", topic) for topic in TOPICS),
    ]
    if args.announce:
        fields.append(("announcement", changelog_entry(version)))
    if args.note:
        fields.append(("note", args.note))

    # The limits are those CTAN states itself.
    status, answer = request(f"{CTAN_URL}/submit/fields")
    if status != 200:
        raise CtanError(f"cannot read the fields of the submission form (HTTP {status})")
    limits = json.loads(answer.decode("utf-8"))
    for name, value in fields:
        if name not in limits:
            raise CtanError(f"CTAN does not know the field {name}")
        limit = limits[name].get("maxsize")
        if limit and len(value.encode("utf-8")) > limit:
            raise CtanError(f"the field {name} is longer than {limit} bytes")
        shown = "(not shown)" if name == "email" else value.strip().replace("\n", "\n" + " " * 16)
        print(f"  {name + ':':13} {shown}")
    digest = hashlib.sha256(args.archive.read_bytes()).hexdigest()
    print(f"  {'file:':13} {args.archive.name}, {args.archive.stat().st_size} bytes, SHA-256 {digest}")

    body, content_type = multipart(fields, args.archive)
    status, answer = request(f"{CTAN_URL}/submit/validate", body, content_type)
    failed = report(messages(status, answer))
    if failed or status != 200:
        raise CtanError(f"CTAN rejects the submission (HTTP {status})")
    if not args.send:
        print("CTAN accepts the submission. Nothing was uploaded; pass --send to upload.")
        return

    status, answer = request(f"{CTAN_URL}/submit/upload", body, content_type)
    failed = report(messages(status, answer))
    if failed or status != 200:
        raise CtanError(f"the upload failed (HTTP {status})")
    print(f"Uploaded {PKG} {version} to CTAN. The CTAN team reviews it and answers by email.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("notes", help="print the changelog entry of the current version")
    packing = commands.add_parser("pack", help="typeset the documentation and write the archive for CTAN")
    packing.add_argument("--fonts", type=Path, default=ROOT / "dist", help="directory that holds the built fonts")
    packing.add_argument("--out", type=Path, default=ROOT / "dist", help="directory for the archive")
    sending = commands.add_parser("submit", help="have CTAN validate an archive, and upload it with --send")
    sending.add_argument("--archive", type=Path, required=True, help="archive written by the pack command")
    sending.add_argument("--version", required=True, help="version the archive is expected to hold")
    sending.add_argument("--uploader", default=os.environ.get("CTAN_UPLOADER"), help="default: $CTAN_UPLOADER")
    sending.add_argument("--email", default=os.environ.get("CTAN_EMAIL"), help="default: $CTAN_EMAIL")
    sending.add_argument("--note", default=os.environ.get("CTAN_NOTE"), help="note to the CTAN team, not published")
    sending.add_argument("--no-announce", dest="announce", action="store_false", help="send no announcement text")
    sending.add_argument("--send", action="store_true", help="upload after the validation; without it, validate only")
    args = parser.parse_args()

    if args.command == "notes":
        sys.stdout.write(changelog_entry(font_version()))
    elif args.command == "pack":
        if not shutil.which("xelatex"):
            raise CtanError("xelatex is needed to typeset the documentation")
        pack(args)
    else:
        submit(args)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CtanError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
