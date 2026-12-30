"""Produce three-column specimen sheets with one entry per edited character."""

import subprocess
from pathlib import Path

from fontTools.ttLib import TTFont
from mainland import BONE, ICE, grass_recipes, mainland_forms

from build import POSTSCRIPT, ROOT, verify

OUT = ROOT / "tmp/quankai"


def pages(characters):
    per_row = 6
    per_page = per_row * 16
    for start in range(0, len(characters), per_page):
        rows = []
        chunk = characters[start : start + per_page]
        for i in range(0, len(chunk), per_row):
            y = 701 - i // per_row * 39
            text = chunk[i : i + per_row]
            rows.append(rf"\row{{{y}}}{{27}}{{{text}}}")
        yield "\n".join(rows)


def main():
    source = ROOT / "cache/TW-Kai.ttf"
    target = OUT / f"{POSTSCRIPT}.ttf"
    with TTFont(source) as font:
        forms = mainland_forms(font)
    verify(source, target, forms)
    order = "".join(row[0] for row in ICE) + "".join(BONE) + "".join(grass_recipes()) + "".join(forms)
    chars = "".join(dict.fromkeys(order))
    if set(chars) != forms.keys():
        raise ValueError("Proof and variants disagree")
    template = Path(__file__).with_name("specimen.tex").read_text(encoding="utf-8")
    extra = []
    for i, rows in enumerate(pages(chars), 1):
        extra.append(rf"\proofpage{{{i}}}{{{rows}}}")
    tex = OUT / "all.tex"
    tex.write_text(template.replace(r"\end{document}", "\n".join(extra) + r"\end{document}"), encoding="utf-8")
    subprocess.run(
        [
            "xelatex",
            "-no-shell-escape",
            "-halt-on-error",
            "-interaction=nonstopmode",
            "-output-directory=tmp/quankai",
            str(tex),
        ],
        cwd=ROOT,
        check=True,
    )
    log = tex.with_suffix(".log").read_text(encoding="utf-8")
    if "Missing character:" in log or "Overfull" in log:
        raise ValueError("See all.log for missing glyphs or overflow")
    print(f"{len(chars)} revised characters: {tex.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()
