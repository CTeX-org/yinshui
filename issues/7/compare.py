"""Render matched glyph pairs from two regular TrueType builds."""

import argparse
import csv
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont


def records(font):
    data = font.reader["glyf"]
    offsets = font["loca"].locations
    return {n: data[i:j] for n, i, j in zip(font.getGlyphOrder(), offsets, offsets[1:])}


def verify(before, after, chars):
    with TTFont(before) as old, TTFont(after) as new:
        assert old.getGlyphOrder() == new.getGlyphOrder()
        assert old.getBestCmap() == new.getBestCmap()
        a, b = records(old), records(new)
        changed = {n for n in a if a[n] != b[n]}
        assert len(changed) == len(chars) == len(set(chars))
        assert changed == {new.getBestCmap()[ord(c)] for c in chars}
        print(len(changed), "changed out of", len(a))


def sheet(path, group, fonts, song):
    # Each cell contains the same character twice at a common size and baseline.
    cols = max(int(row["列"]) for row in group)
    rows = max(int(row["行"]) for row in group)
    size = {3: 209, 4: 171, 5: 144}[cols]
    pitch = round(size * 2.29)
    step = round(size * 1.16)
    left, top = 34, 133
    width = left * 2 + pitch * cols
    image = Image.new("RGB", (width, top + rows * step + 34), "white")
    pen = ImageDraw.Draw(image)
    title = ImageFont.truetype(str(song), 33)
    label = ImageFont.truetype(str(song), 25)
    faces = [ImageFont.truetype(str(font), size) for font in fonts]
    pen.text((left, 53), group[0]["分组"], font=title, fill="#174f4d", anchor="ls")
    pen.text((width - left, 53), "左：修改前　　右：修改后", font=label, fill="#405758", anchor="rs")
    for col in range(cols):
        x = left + col * pitch
        for i, name in enumerate(("前", "后")):
            pen.text((x + (i + 0.5) * pitch / 2, 101), name, font=label, anchor="mm", fill="#325c59")
    for i in range(rows + 1):
        y = top + i * step
        pen.line((left, y, width - left, y), fill="#d0dcd9", width=2)
    for i in range(1, cols):
        x = left + i * pitch
        pen.line((x, 79, x, top + rows * step), fill="#c1d2d0", width=2)
    for row in group:
        x = left + (int(row["列"]) - 1) * pitch
        y = top + (int(row["行"]) - 1) * step + round(0.95 * size)
        for i, face in enumerate(faces):
            pen.text((round(x + (i + 0.5) * pitch / 2), y), row["字"], font=face, anchor="ms", fill="black")
    image.save(path)


def main():
    parser = argparse.ArgumentParser()
    for arg in ("before", "after", "song", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--index", type=Path, default=Path(__file__).with_name("changes.tsv"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with args.index.open(encoding="utf-8") as f:
        data = list(csv.DictReader(f, delimiter="\t"))
    verify(args.before, args.after, [row["字"] for row in data])
    groups = {}
    for row in data:
        groups.setdefault(row["图片"], []).append(row)
    for name, group in groups.items():
        assert Path(name).name == name and name.endswith(".png")
        assert len({(row["行"], row["列"]) for row in group}) == len(group)
        sheet(args.out / name, group, (args.before, args.after), args.song)


if __name__ == "__main__":
    main()
