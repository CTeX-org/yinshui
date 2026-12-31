"""Draw QuanKai beside Yinshui WenKai and Yinshui Song for the characters in characters.tsv."""

import argparse
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SIZE, COLUMNS, GAP, CAPTION = 112, 4, 10, 32


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fonts", type=Path, help="directory with the Yinshui fonts")
    parser.add_argument("out", type=Path)
    parser.add_argument("--index", type=Path, default=Path(__file__).with_name("characters.tsv"))
    args = parser.parse_args()
    with args.index.open(encoding="utf-8") as f:
        items = [(row["字"], row["差异"]) for row in csv.DictReader(f, delimiter="\t")]

    def font(family, size):
        return ImageFont.truetype(str(args.fonts / f"Yinshui{family}-Regular.ttf"), size)

    faces = [(font("QuanKai", SIZE), "black"), (font("WenKai", SIZE), "#1d4f91"), (font("Song", SIZE), "#4b6a86")]
    title, label = font("Song", 25), font("Song", 20)
    width = 3 * SIZE + 4 * GAP
    height = CAPTION + SIZE + 16
    rows = -(-len(items) // COLUMNS)
    image = Image.new("RGB", (COLUMNS * width + 40, rows * height + 80), "white")
    pen = ImageDraw.Draw(image)
    pen.text((20, 40), "每格从左到右：饮水全楷（待修）、饮水文楷、饮水宋体", font=title, fill="#174f4d", anchor="ls")
    for i, (char, note) in enumerate(items):
        x, y = 20 + i % COLUMNS * width, 60 + i // COLUMNS * height
        pen.rectangle([x, y, x + width, y + height], outline="#b9c5cd")
        pen.text((x + GAP, y + 25), note, font=label, fill="#405758", anchor="ls")
        for j, (face, ink) in enumerate(faces):
            pen.text((x + GAP + j * (SIZE + GAP), y + CAPTION + 6 + int(SIZE * 0.85)), char, font=face, fill=ink, anchor="ls")
    args.out.mkdir(parents=True, exist_ok=True)
    image.save(args.out / "structure.png")
    print(len(items), "characters", image.size)


if __name__ == "__main__":
    main()
