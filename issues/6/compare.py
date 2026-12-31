"""Compare the two regular TTFs, render matched pairs, and index the proof PDF."""

import argparse
import csv
import hashlib
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROWS = (
    "瘩慝芯苡范苑茹苗",
    "芸荃茧茁芏芷苻茳",
    "髓骸骱骰骷髁髀髂",
    "髑滑骼猾脚瑚湖膜",
    "膨膳稍臆臃胍腭臌",
    "蛸藿霸霍雹霓霉攉",
    "灞霏霰霾嚯零霄震",
    "樗雯霆霎雷擂霖懦",
    "需雪雨薷雩霈扁沪",
    "炉启扃煽牖煸碥蝙",
    "翩綮匾囹翎飧饕饔",
    "韵彪虎唬搋琥虢褫",
    "篪亮沿船妊望毒碡",
)


def check(before, after, expected):
    def records(font):
        data = font.reader["glyf"]
        offsets = font["loca"].locations
        return {n: data[i:j] for n, i, j in zip(font.getGlyphOrder(), offsets, offsets[1:])}

    with TTFont(before) as a, TTFont(after) as b:
        assert a.getGlyphOrder() == b.getGlyphOrder() and a.getBestCmap() == b.getBestCmap()
        old, new = records(a), records(b)
        changed = {name for name in old if old[name] != new[name]}
        assert changed == {a.getBestCmap()[ord(c)] for c in expected}
        print(before, after, len(old), len(changed))


def index(review, target):
    with review.open(encoding="utf-8") as f:
        records = {r["char"]: r for r in csv.DictReader(f, delimiter="\t") if r["decision"] == "已修订"}
    with Path(__file__).with_name("order.txt").open(encoding="utf-8") as f:
        order = "".join(f.read().split())
    assert set(order) == records.keys() and len(order) == 820
    changed = "".join(ROWS)
    assert set(changed) <= records.keys() and len(set(changed)) == len(changed) == 104
    with target.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(["字", "码位", "本轮", "PDF页", "行", "列", "地区修订依据及本轮调整"])
        for i, char in enumerate(order):
            row = records[char]
            writer.writerow(
                [
                    char,
                    row["unicode"],
                    "修笔" if char in changed else "保留",
                    2 + i // 96,
                    1 + (i % 96) // 6,
                    1 + i % 6,
                    row["reason"],
                ]
            )


def sheet(path, rows, before, after, song):
    step, line = 172, 326
    im = Image.new("RGB", (2 * 50 + 96 + 8 * step, 100 + len(rows) * line + 22), "white")
    d = ImageDraw.Draw(im)
    old, new = [ImageFont.truetype(str(f), 145) for f in (before, after)]
    caption = ImageFont.truetype(str(song), 30)
    label = ImageFont.truetype(str(song), 26)
    d.text((49, 60), "饮水全楷　逐字校样", fill="#174f4d", font=caption, anchor="ls")
    d.text((im.width - 52, 60), "上行：修订前　　下行：修订后", fill="#405758", font=label, anchor="rs")
    for i, chars in enumerate(rows):
        y = 96 + line * i
        d.line((50, y, im.width - 50, y), fill="#c5d3d0", width=2)
        for j, (font, name) in enumerate(((old, "前"), (new, "后"))):
            baseline = y + 140 + j * 155
            d.text((81, baseline - 53), name, fill="#174f4d" if j else "#526263", font=caption, anchor="mm")
            for k, char in enumerate(chars):
                d.text((158 + step * k, baseline), char, font=font, fill="black", anchor="ls")
    im.save(path)


def details(path, before, after, song):
    # Fixed crops in the 1024-unit regional grid. Never align the two glyphs by ink bounds.
    boxes = [
        ("稍", 482, 132, 891, 392),
        ("膳", 87, 283, 496, 543),
        ("亮", 265, 27, 674, 287),
        ("瘩", 282, 294, 691, 554),
        ("囹", 280, 234, 689, 494),
        ("雯", 142, 296, 551, 556),
    ]
    im = Image.new("RGB", (3 * 464 + 90, 2 * 659 + 106), "white")
    d = ImageDraw.Draw(im)
    label = ImageFont.truetype(str(song), 30)
    d.text((45, 52), "局部放大　　上：修订前　　下：修订后", fill="#174f4d", font=label, anchor="ls")
    fonts = [ImageFont.truetype(str(f), 1024) for f in (before, after)]
    for i, (char, x0, y0, x1, y1) in enumerate(boxes):
        col, row = i % 3, i // 3
        x, y = 45 + 464 * col, 86 + 659 * row
        d.line((x, y, x + 409, y), fill="#c5d3d0", width=2)
        d.text((x + 204, y + 38), char, fill="#174f4d", font=label, anchor="mm")
        for j, font in enumerate(fonts):
            area = Image.new("L", (x1 - x0, y1 - y0), 255)
            ImageDraw.Draw(area).text((-x0, y1), char, font=font, anchor="ls", fill=0)
            im.paste(area, (x, y + 78 + j * 284))
    im.save(path)


def main():
    parser = argparse.ArgumentParser()
    for arg in ("before", "after", "old_regional", "new_regional", "song", "review", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for path in (args.before, args.after):
        print(path, hashlib.sha256(path.read_bytes()).hexdigest())
    for pair in ((args.before, args.after), (args.old_regional, args.new_regional)):
        check(*pair, "".join(ROWS))
    index(args.review, args.output / "proof.tsv")
    for i, rows in enumerate((ROWS[:5], ROWS[5:9], ROWS[9:]), start=1):
        sheet(args.output / f"changes-{i}.png", rows, args.before, args.after, args.song)
    details(args.output / "detail.png", args.old_regional, args.new_regional, args.song)


if __name__ == "__main__":
    main()
