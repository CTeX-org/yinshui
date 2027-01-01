"""Render the characters that differ between two fonts, the old form on the left and the new one on the right.

With --index kept.tsv, render the characters that were checked and left alone next to those of a Song font.
With --index earlier.tsv, compare the source with the regional stage for the characters revised before."""

import argparse
import csv
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

INK, RULE, TEXT, HEAD = "black", "#cfdcda", "#405758", "#174f4d"
# Heading, legend, character size and columns for each index file.
SETS = {
    "changes": ("按已有规则修订的字", "每格左为修改前，右为修改后", 118, 6),
    "earlier": ("以前几轮修订的字与底本对照", "每格左为底本，右为修订后", 118, 6),
    "kept": ("核对后保留底本的字", "每格左为饮水全楷，右为饮水宋体", 88, 8),
}


def records(font):
    data = font.reader["glyf"]
    offsets = font["loca"].locations
    return {n: data[i:j] for n, i, j in zip(font.getGlyphOrder(), offsets, offsets[1:])}


def verify(before, after, chars, index):
    with TTFont(before) as old, TTFont(after) as new:
        assert old.getGlyphOrder() == new.getGlyphOrder()
        assert old.getBestCmap() == new.getBestCmap()
        a, b = records(old), records(new)
        changed = {n for n in a if a[n] != b[n]}
        names = {new.getBestCmap()[ord(c)] for c in chars}
        assert len(names) == len(chars)
        if index == "changes":
            assert changed == names
        else:
            assert not changed & names if index == "kept" else names < changed
        print(len(changed), "changed out of", len(a))


class Sheet:
    def __init__(self, fonts, song, legend, size, caption=0, cols=6):
        self.cols, self.size, self.caption, self.legend = cols, size, caption, legend
        self.pitch, self.step = round(size * 2.24), round(size * 1.14) + caption
        self.left, self.top = 64, 92
        self.faces = [ImageFont.truetype(str(f), size) for f in fonts]
        self.title = ImageFont.truetype(str(song), 32)
        self.label = ImageFont.truetype(str(song), 24)
        self.small = ImageFont.truetype(str(song), 21)

    def draw(self, path, heading, sections):
        width = self.left + self.pitch * self.cols + 24
        band = 58 if len(sections) > 1 or sections[0][0] else 0
        height = self.top + sum(band + self.step * -(-len(s) // self.cols) for _, s in sections) + 24
        image = Image.new("RGB", (width, height), "white")
        pen = ImageDraw.Draw(image)
        pen.text((self.left, 54), heading, font=self.title, fill=HEAD, anchor="ls")
        pen.text((width - 24, 54), self.legend, font=self.label, fill=TEXT, anchor="rs")
        y, row = self.top, 0
        for name, items in sections:
            if band:
                pen.rectangle((0, y, width, y + band), fill="#eef4f3")
                pen.text((self.left, y + band // 2), name, font=self.label, fill=HEAD, anchor="lm")
                y += band
            for i, item in enumerate(items):
                col = i % self.cols
                if not col:
                    row += 1
                    pen.line((self.left, y, width - 24, y), fill=RULE, width=2)
                    pen.text(
                        (self.left - 14, y + self.step // 2), str(row), font=self.small, fill=TEXT, anchor="rm"
                    )
                x = self.left + col * self.pitch
                pen.line((x, y, x, y + self.step), fill=RULE, width=2)
                for k, face in enumerate(self.faces):
                    at = round(x + (k + 0.5) * self.pitch / 2), y + round(self.size * 0.96)
                    pen.text(at, item[0], font=face, fill=INK, anchor="ms")
                if self.caption:
                    pen.text(
                        (x + self.pitch // 2, y + self.step - 18),
                        item[1],
                        font=self.small,
                        fill=TEXT,
                        anchor="ms",
                    )
                if col == self.cols - 1 or i == len(items) - 1:
                    y += self.step
        # The sheets hold a few flat colours and their edges.
        image.quantize(32, dither=Image.Dither.NONE).save(path, optimize=True)
        print(path.name, sum(len(s) for _, s in sections), image.size)


def main():
    parser = argparse.ArgumentParser()
    for arg in ("before", "after", "song", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--index", type=Path, default=Path(__file__).with_name("changes.tsv"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with args.index.open(encoding="utf-8") as f:
        data = list(csv.DictReader(f, delimiter="\t"))
    index = args.index.stem
    verify(args.before, args.after, [row["字"] for row in data], index)
    fonts = (args.after, args.song) if index == "kept" else (args.before, args.after)
    heading, legend, size, cols = SETS[args.index.stem]
    picked = sorted((int(row["选例"]), row["字"], row["说明"]) for row in data if row.get("选例"))
    if picked:
        sections = [("", [p[1:] for p in picked])]
        Sheet(fonts, args.song, legend, 132, 34).draw(args.out / "overview.png", "各类改动选例", sections)
    images = {}
    for row in data:
        images.setdefault(row["图片"], {}).setdefault(row["分组"], []).append((row["字"], ""))
    for name, groups in images.items():
        assert Path(name).name == name and name.endswith(".png")
        title = f"{heading}（{list(images).index(name) + 1}/{len(images)}）"
        Sheet(fonts, args.song, legend, size, cols=cols).draw(args.out / name, title, list(groups.items()))


if __name__ == "__main__":
    main()
