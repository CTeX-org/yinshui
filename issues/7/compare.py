"""Render paired glyphs at a fixed size, after checking the full glyf difference."""

import argparse
import csv
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont


def records(font):
    data = font.reader["glyf"]
    loc = font["loca"].locations
    return {n: data[a:b] for n, a, b in zip(font.getGlyphOrder(), loc, loc[1:])}


def compare(before, after, chars):
    with TTFont(before) as a, TTFont(after) as b:
        assert a.getGlyphOrder() == b.getGlyphOrder() and a.getBestCmap() == b.getBestCmap()
        left, right = records(a), records(b)
        changed = {n for n in left if left[n] != right[n]}
        assert changed == {b.getBestCmap()[ord(c)] for c in chars}
        print(len(changed), "changes out of", len(left))


def render(path, chars, title, columns, size, before, after, song):
    step = round(size * 1.14)
    rows = (len(chars) + columns - 1) // columns
    w, h = 156 + step * columns, 124 + step * rows * 2
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    label = ImageFont.truetype(str(song), 28)
    old, new = (ImageFont.truetype(str(font), size) for font in (before, after))
    draw.text((40, 56), title, font=label, anchor="ls", fill="#154f4a")
    draw.text((w - 40, 56), "上行：修订前　　下行：修订后", font=label, anchor="rs", fill="#405758")
    for i in range(rows):
        y = 90 + 2 * step * i
        draw.line((40, y, w - 40, y), fill="#c1d5d3", width=2)
        for j, (font, caption) in enumerate(((old, "前"), (new, "后"))):
            draw.text((72, y + j * step + step // 2), caption, font=label, fill="#154f4a", anchor="mm")
            for k, char in enumerate(chars[columns * i : columns * (i + 1)]):
                x = 119 + step * k + (step - size) // 2
                draw.text((x, y + j * step + int(0.94 * size)), char, font=font, anchor="ls", fill="black")
    img.save(path)


def main():
    parser = argparse.ArgumentParser()
    for arg in ("before", "after", "song", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with Path(__file__).with_name("changes.tsv").open(encoding="utf-8") as file:
        chars = "".join(r["字"] for r in csv.DictReader(file, delimiter="\t"))
    assert len(chars) == len(set(chars)) == 342
    compare(args.before, args.after, chars)
    fonts = args.before, args.after, args.song
    render(args.out / "yellow.png", chars[:8], "黄部　上横间距与由部中竖", 4, 310, *fonts)
    render(args.out / "strokes.png", chars[8:46], "丰、耒、呈、望、内与母", 8, 159, *fonts)
    render(args.out / "rain.png", chars[46:99], "雨部　常用字及同类字", 9, 136, *fonts)
    for i, start in enumerate(range(99, len(chars), 63), 1):
        render(args.out / f"rain-{i}.png", chars[start : start + 63], f"雨部　其余字形（{i}）", 9, 136, *fonts)


if __name__ == "__main__":
    main()
