"""Render all altered outlines of two QuanKai builds, using a shared baseline."""

import argparse
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont


def changed(old, new):
    with TTFont(old) as a, TTFont(new) as b:
        assert a.getBestCmap() == b.getBestCmap() and a.getGlyphOrder() == b.getGlyphOrder()
        assert a["head"].unitsPerEm == b["head"].unitsPerEm
        ga, gb = a["glyf"], b["glyf"]

        def signature(g, name):
            glyph = g[name]
            xy, ends, flags = glyph.getCoordinates(g)
            return list(xy), list(ends), [flag & 1 for flag in flags]

        result = set()
        for code, name in a.getBestCmap().items():
            if ga[name].compile(ga) != gb[name].compile(gb) and signature(ga, name) != signature(gb, name):
                result.add(chr(code))
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("old", "new", "song", "output"):
        p.add_argument(key, type=Path)
    args = p.parse_args()
    diff = changed(args.old, args.new)
    groups = [
        ("内、又与出头的中竖", "芮茇菝拔跋祓黻魃割害豁瞎"),
        ("羊部接笔", "差羞搓磋嗟嵯槎瘥蹉羌"),
        ("臼底横与中竖", "搜叟嫂瘦艘嗖溲瞍螋"),
        ("局部笔形与留白", "望异微廒蜈纛毒碡沉瘟窗璁"),
        ("保留原笔画", "程裎呈郢逞埕酲懊澳噢燠犟"),
        ("户的起笔与食的内框", "戽扉遍妒芦扃煸褊綮餮餐"),
        ("由的中竖", "黄磺簧潢璜癀蟥"),
        ("保留其他部件的修订", "花背嘴芘茈蒈褙觜"),
        ("恢复底本笔形", "恁剩匕批揩此毖化比北皆匙"),
    ]
    priority = "".join(cs for _, cs in groups)
    assert len(set(priority)) == len(priority) and set(priority) <= diff, set(priority) - diff
    rest = "".join(sorted(diff - set(priority), key=lambda c: c.encode("gb2312")))
    order = priority + rest
    assert len(order) == len(diff) and set(order) == diff
    print("Changed:", len(order), order)
    groups.extend([("恢复底本笔形", rest[i : i + 12]) for i in range(0, len(rest), 12)])
    W = 1664
    H = 159 + len(groups) * 293 + 40
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    def text(x, y, s, sz, fill):
        d.text((x, y), s, font=ImageFont.truetype(str(args.song), sz), fill=fill, anchor="ls")

    ink = "#161d1d"
    jade = "#00665c"
    light = "#617273"
    text(48, 70, "饮水全楷　·　逐字修订对照", 48, jade)
    text(
        48,
        125,
        f"两版正式字体轮廓不同的 {len(order)} 字。每组上行为上一版，下行为本次修正。字号和基线设置相同。",
        29,
        light,
    )
    fonts = [ImageFont.truetype(str(f), 104) for f in (args.old, args.new)]
    for j, (group, chars) in enumerate(groups):
        y = 159 + j * 293
        d.line((46, y, W - 46, y), fill="#b5cbc7", width=2)
        text(49, y + 40, f"{j + 1:02d}　{group}", 28, jade)
        for k, (label, font) in enumerate(zip(("上一版", "本次"), fonts)):
            baseline = y + 142 + 111 * k
            text(49, baseline - 20, label, 29, light if k == 0 else jade)
            for i, c in enumerate(chars):
                d.text((180 + i * 121, baseline), c, fill=ink, font=font, anchor="ls")
    im.save(args.output, optimize=True)


if __name__ == "__main__":
    main()
