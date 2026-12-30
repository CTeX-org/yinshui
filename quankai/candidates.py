"""Index regional differences in two Noto CJK collections for manual review."""

import argparse
import re
from pathlib import Path

from fontTools.ttLib import TTCollection


def hanzi():
    return "".join(
        bytes((a, b)).decode("gb2312", "ignore") for a in range(0xB0, 0xF8) for b in range(0xA1, 0xFF)
    )


def regional_differences(path, repertoire):
    with TTCollection(path, lazy=True) as collection:
        faces = {f["name"].getDebugName(1).split()[-1]: f for f in collection.fonts}
        sc, tc = faces["SC"], faces["TC"]
        if sc.reader.tables["CFF "].offset != tc.reader.tables["CFF "].offset:
            raise ValueError(f"{path}: expected shared CFF outlines")
        a, b = sc.getBestCmap(), tc.getBestCmap()
        return {c for c in repertoire if sc.getGlyphID(a[ord(c)]) != tc.getGlyphID(b[ord(c)])}


def load_ids(path):
    # Keep both mainland and Taiwan decompositions. IDS leaves are hints only.
    parts = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("U+"):
            continue
        _, char, *variants = line.split("\t")
        components = set()
        for variant in variants:
            desc, _, regions = variant.partition("[")
            if regions and not ("G" in regions or "T" in regions):
                continue
            components.update(
                c for c in re.sub(r"&[^;]*;", "", desc) if ord(c) >= 0x2E80 and not 0x2FF0 <= ord(c) <= 0x2FFF
            )
        parts[char] = components
    return parts


def components(char, parts):
    todo = [char]
    seen = set()
    while todo:
        current = todo.pop()
        if current not in seen:
            seen.add(current)
            todo.extend(parts.get(current, ()))
    return seen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("serif", "sans", "ids"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--out", type=Path, default=Path("tmp/quankai"))
    args = parser.parse_args()
    chars = hanzi()
    parts = load_ids(args.ids)
    serif, sans = (regional_differences(p, chars) for p in (args.serif, args.sans))
    candidates = serif | sans
    print(f"Serif {len(serif)}, Sans {len(sans)}, either {len(candidates)}, both {len(serif & sans)}")
    args.out.mkdir(exist_ok=True, parents=True)
    with (args.out / "candidates.tsv").open("w", encoding="utf-8") as fh:
        print("char", "unicode", "serif", "sans", "components", sep="\t", file=fh)
        for c in chars:
            if c in candidates:
                print(
                    c,
                    f"U+{ord(c):04X}",
                    int(c in serif),
                    int(c in sans),
                    "".join(sorted(components(c, parts))),
                    sep="\t",
                    file=fh,
                )


if __name__ == "__main__":
    main()
