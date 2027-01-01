"""Run from the repository root with python quankai/test_quankai.py."""

import csv
import hashlib
import re
import sys
import unittest
from pathlib import Path

from candidates import components, hanzi
from fontTools.ttLib import TTFont
from mainland import (
    RAIN_SHARED,
    bounds,
    contours,
    foot_recipes,
    mainland_forms,
    rain_recipes,
    stroke_recipes,
    trace,
)

from build import POSTSCRIPT, PROOF_VERSION, ROOT, replace, verify

# CI passes the actual release artifact; the default remains the local proof.
TARGET = None

# One or more characters for each regional structure, on the original grid.
# The first point leaves the ink and the second one enters it; - means none.
STRUCTURE = """
空 562 513 653 393 / 深 766 408 683 467 / 罕 576 593 652 504 / 商 567 248 603 290 / 俊 641 474 729 392
陵 836 281 740 326 / 詹 723 406 761 445 / 稷 816 276 832 329 / 夏 307 134 - - / 复 260 152 - -
後 438 149 - - / 匹 241 2 185 -52 / 区 291 16 242 -36 / 医 281 -3 224 -42 / 匿 218 -26 149 -71
欧 191 73 138 38 / 枢 543 5 488 -40 / 堰 474 -37 446 -92 / 亡 386 5 328 -43 / 忙 542 99 487 50
甚 603 168 302 -141 / 堪 720 139 427 -143 / 雪 817 91 - - / 帚 741 595 - - / 急 775 342 - -
丑 860 309 138 -9 / 扭 900 255 - - / 羞 856 75 511 312 / 差 541 291 491 289 / 羌 459 259 410 261
祭 132 330 210 420 / 然 222 258 248 316 / 炙 332 429 263 437 / 延 429 145 530 315 / 寺 160 220 848 430
等 838 196 795 337 / 廷 846 177 838 378 / 淫 879 -12 851 174 / 麻 805 247 655 285 / 魔 749 495 451 387
蘼 701 280 520 -107 / 禹 227 226 199 31 / 离 258 65 201 115 / 偶 400 252 376 122 / 曼 - - 578 615
最 330 476 376 503 / 鬼 476 344 430 341 / 魂 603 332 563 328 / 象 426 359 406 423 / 鼠 251 211 318 89
鬣 623 -11 420 -48 / 充 493 654 395 653 / 流 577 695 518 654 / 育 298 -79 351 -95 / 善 619 304 487 272
巩 418 597 455 633 / 嬴 202 25 293 507 / 邦 498 589 194 482 / 蚌 801 560 815 504 / 丸 493 113 304 242
梁 467 487 406 485 / 曷 289 124 301 -22 / 渴 398 126 404 0 / 麴 731 -143 644 -17 / 爨 465 529 492 510
璺 505 357 470 451 / 刹 532 57 571 118 / 墟 500 130 893 110 / 釉 440 139 314 543 / 起 596 441 - -
卸 - - 164 -35 / 蚤 264 415 - - / 岙 360 652 586 718 / 残 703 557 860 245 / 惨 766 1 572 295
处 707 585 623 663 / 咎 807 394 658 347 / 关 795 438 396 509 / 将 855 567 767 603 / 径 761 186 752 257
师 273 349 225 218 / 瓯 348 443 127 18 / 徭 807 613 723 669 / 囱 - - 610 139 / 护 804 680 833 587
扁 352 592 454 413 / 房 345 605 712 470 / 匾 221 -31 155 -84 / 甄 344 388 219 356 / 蚩 462 415 509 409
稆 672 367 - - / 肤 256 247 241 293 / 猬 623 233 535 -74 / 非 355 55 410 -16 / 悲 364 300 408 253
排 511 2 571 -39 / 裴 369 351 388 563 / 靡 831 325 532 -89
邻 396 393 366 341 / 捌 469 191 503 148 / 蜣 394 -40 789 400 / 夢 380 695 362 571 / 蒁 639 692 559 707
茣 645 583 529 633 / 蓃 590 615 455 641 / 䔺 690 700 611 720 / 靀 378 374 449 417 / 腦 257 211 245 265
膠 220 233 209 285 / 請 470 -98 512 -109 / 靜 164 -57 211 -70 / 愛 311 129 - - / 優 436 68 - -
竅 693 503 593 540 / 勢 515 427 469 458 / 擔 643 446 807 427 / 編 674 658 598 656 / 啟 390 624 370 560
貪 440 523 520 508 / 尋 784 612 - - / 歸 857 593 - - / 籬 166 138 148 49 / 區 230 -13 201 -70
號 - - 630 165 / 髎 298 562 215 536 / 骲 331 593 222 539 / 䯆 370 580 252 528 / 䯍 333 573 224 519
觸 - - 309 169 / 觘 - - 292 147 / 䚗 - - 272 146 / 將 487 390 515 441 / 廣 783 515 767 454
塊 597 294 550 290 / 輩 370 465 420 468 / 攜 826 88 749 113 / 網 759 106 569 32 / 獵 463 155 697 153
謁 479 121 485 13 / 嶺 347 221 426 204 / 話 807 583 543 468 / 縒 644 329 593 325 / 統 651 622 571 575
認 543 397 444 382 / 過 699 523 547 491 / 誄 741 599 466 515 / 麵 731 -99 820 630 / 詆 603 -41 653 14
嚴 500 360 440 325 / 籙 641 509 755 334 / 髮 576 126 557 144 / 築 583 328 539 501 / 營 474 95 357 36
贅 286 529 327 537 / 飪 860 515 792 558 / 饅 770 533 744 563 / 嬤 520 358 940 294 / 麼 806 412 852 313
諶 842 84 473 -94 / 瑤 489 437 505 471 / 時 893 296 853 456 / 侹 903 178 893 354 / 饗 463 256 518 246
颼 - - 782 341 / 諮 507 322 479 521 / 誕 753 490 585 178 / 詮 509 630 640 594 / 煙 728 358 569 331
鈞 727 146 628 304 / 執 564 239 576 271 / 飯 833 563 835 610 / 紐 886 274 - - / 旈 - - 914 13
鐵 607 208 443 163 / 綁 491 437 484 472 / 襖 683 527 630 514 / 總 558 367 751 282 / 櫜 723 331 659 316
繕 739 297 617 255 / 術 376 270 613 138 / 騷 478 427 - - / 韞 671 473 751 423 / 歔 377 53 512 118
誤 493 441 - - / 驟 864 242 812 9 / 櫲 723 353 678 362 / 嵹 824 319 781 449 / 殺 415 374 447 116
禦 - - 384 309 / 棎 827 420 756 479 / 緻 604 292 908 437 / 哵 547 53 561 -31 / 鷀 395 600 351 633
滍 600 413 647 405 / 聖 624 272 314 189 / 聽 240 146 146 180 / 烎 687 614 585 545 / 廐 523 8 380 36
釁 490 518 525 538 / 鱝 558 494 614 517 / 蝳 610 -1 689 94 / 鉛 918 298 634 594 / 弚 748 193 842 237
溦 - - 432 213 / 粣 665 570 592 -44 / 㓁 812 434 679 466 / 囧 568 561 688 324 / 冇 360 -36 414 -62
䳭 238 618 307 113 / 氝 412 88 361 316 / 皶 189 48 - -
"""


class ProofTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = ROOT / "cache/TW-Kai-11512.1.ttf"
        cls.target = TARGET or ROOT / "tmp/quankai" / f"{POSTSCRIPT}.ttf"
        cls.original = TTFont(cls.source)
        cls.output = TTFont(cls.target)
        cls.forms = mainland_forms(cls.original)

    @classmethod
    def tearDownClass(cls):
        cls.original.close()
        cls.output.close()

    def test_roundtrip(self):
        verify(self.source, self.target, self.forms)
        self.assertEqual(self.output["name"].getName(1, 3, 1, 0x804).toUnicode(), "饮水全楷")
        self.assertEqual(self.output["name"].getDebugName(6), POSTSCRIPT)
        self.assertEqual(self.output["name"].getDebugName(0), self.original["name"].getDebugName(0))
        self.assertNotIn("资", self.forms)

    def test_both_moons(self):
        # Each pair of horizontal strokes opens one counter. Check each side separately.
        original = contours(self.original, self.original.getBestCmap()[ord("髓")])
        for parts, expected in [(original, [2, 2]), (self.forms["髓"], [1, 1])]:
            boxes = list(map(bounds, parts))
            self.assertEqual(
                [
                    sum(left <= x and r <= right and top <= 350 for x, _, r, top in boxes)
                    for left, right in [(0, 400), (600, 900)]
                ],
                expected,
            )

    def test_stacked_components(self):
        boxes = list(map(bounds, self.forms["茨"]))
        self.assertIn((175, 458, 883, 754), boxes)
        self.assertIn((160, 301, 302, 410), boxes)
        self.assertIn((101, 38, 331, 254), boxes)

    def test_gb_grass(self):
        # Identify the two original halves independently of the replacement recipe.
        halves = {
            "唠": (2, 4),
            "潆": (3, 4),
            "芜": (1, 2),
            "苁": (2, 3),
            "茎": (3, 4),
            "荆": (0, 5),
            "获": (3, 4),
            "蒌": (5, 6),
            "薮": (10, 9),
        }
        with TTFont(self.source) as regional:
            glyphs = regional.getGlyphSet()
            for char, (left, right) in halves.items():
                with self.subTest(char=char):
                    base = self.original_parts(char)
                    head, *body = self.forms[char]
                    if char not in "荆茎":
                        self.assertEqual(body, [p for i, p in enumerate(base) if i not in (left, right)])
                    # Cut across the new bar inside the old gap, away from both uprights.
                    start, end = bounds(base[left])[2], bounds(base[right])[0]
                    mid = (start + end) // 2
                    name = regional.getBestCmap()[ord(char)]
                    replace(regional, name, [head])
                    width = self.stroke_width(glyphs[name], False, (start + 2, mid, end - 2), (500, 700))
                    self.assertTrue(25 <= width <= 45, width)
        for char in "劳荣药莲蓝":
            self.assertNotIn(char, self.forms)

    def test_gb_components(self):
        # 开 is a single component whose bars and legs enclose a counter. 幵 is two separate 干.
        parts = [bounds(p) for p in self.forms["荆"]]
        lower = [b for b in parts if b[2] < 650 and b[3] < 450]
        self.assertEqual(len(lower), 2)
        outer, counter = sorted(lower)
        self.assertGreater(outer[2] - outer[0], 500)
        self.assertTrue(outer[1] < counter[1] and counter[2] < outer[2] and counter[3] < outer[3])
        for i in (2, 3):
            self.assertIn(self.original_parts("荆")[i], self.forms["荆"])
        # The upper strokes of 茎 do not cross, so they leave no closed counter as 又 does.
        self.assertEqual(len(self.forms["茎"]), 3)
        self.assertFalse(any(bounds(p)[2] - bounds(p)[0] < 250 for p in self.forms["茎"]))

    def ink(self, font, char, parts, points):
        """Whether each point lies inside the given outline."""
        from fontTools.pens.pointInsidePen import PointInsidePen

        name = font.getBestCmap()[ord(char)]
        replace(font, name, parts)
        glyph = font.getGlyphSet()[name]
        result = []
        for x, y in points:
            pen = PointInsidePen(None, (x + 0.5, y + 0.5))
            glyph.draw(pen)
            result.append(bool(pen.getResult()))
        return result

    def test_mainland_structure(self):
        rows = [row.split() for row in STRUCTURE.replace("/", "\n").strip().splitlines()]
        self.assertEqual(len({row[0] for row in rows}), 211)
        with TTFont(self.source) as regional:
            for char, *values in rows:
                points = [tuple(map(int, pair)) for pair in (values[:2], values[2:]) if pair != ["-", "-"]]
                state = [pair == values[:2] for pair in (values[:2], values[2:]) if pair != ["-", "-"]]
                with self.subTest(char=char):
                    self.assertEqual(self.ink(regional, char, self.original_parts(char), points), state)
                    self.assertEqual(
                        self.ink(regional, char, self.forms[char], points), [not inked for inked in state]
                    )

    def test_upright_feet(self):
        # The original stroke sweeps to the left; here both edges run straight down to the foot.
        recipes = foot_recipes()
        self.assertEqual((len(recipes), sum(map(len, recipes.values()))), (127, 128))
        self.assertEqual([c for c, legs in recipes.items() if len(legs) > 1], ["髓"])
        with TTFont(self.source) as regional:
            for char, legs in recipes.items():
                for x, y, width, bottom, inner in legs:
                    with self.subTest(char=char, x=x):
                        left = x + round(0.012 * (bottom - y))
                        foot = [(left + width // 2, bottom + 12), (left - width, bottom + 12)]
                        self.assertEqual(self.ink(regional, char, self.forms[char], foot), [True, False])
                        self.assertFalse(self.ink(regional, char, self.original_parts(char), foot)[0])
                        for v in range(inner[0][1] - 10, bottom + 4 * width, -30):
                            left = x + round(0.012 * (v - y))
                            across = [(left + d, v) for d in (-8, 4, width - 4, width + 4)]
                            self.assertEqual(
                                self.ink(regional, char, self.forms[char], across),
                                [False, True, True, False],
                                v,
                            )

    def test_stroke_recipes(self):
        gb = set(hanzi())
        for name, inside in (("strokes.tsv", True), ("extended.tsv", False)):
            table = Path(__file__).with_name(name).read_text(encoding="utf-8").splitlines()[1:]
            self.assertEqual({row[0] in gb for row in table}, {inside}, name)
        for char, rows in stroke_recipes().items():
            # Each original contour is edited at most once, so the order of the rows does not matter.
            edited = [contour for contour, _ in rows if contour != "+"]
            self.assertEqual(len(edited), len(set(edited)), char)
            self.assertLess(max(map(int, edited), default=0), len(self.original_parts(char)), char)
        base = [[(0, 0, 1), (10, 0, 1), (10, 20, 0), (0, 20, 1)], [(5, 5, 1), (6, 5, 1), (6, 6, 1)]]
        for path, expected in [
            ("3:1 7,8 9,1.5*", [(0, 20, 1), (0, 0, 1), (10, 0, 1), (7, 8, 1), (9, 1.5, 0)]),
            ("1/0:1@2,-3", [(7, 2, 1), (8, 2, 1)]),
            ("0=0,0,20,10", [(0, 0, 1), (20, 0, 1), (20, 10, 0), (0, 10, 1)]),
            ("另.1", base[1]),
        ]:
            self.assertEqual(trace(path, 0, base, lambda char: base), expected, path)
        for path in ("1:", "a:b", "0/1", "1:2@3"):
            with self.assertRaises(ValueError):
                trace(path, 0, base, lambda char: base)

    def test_original_mainland_forms(self):
        # Simplified characters often follow the mainland form already.
        for char in "穷窝骏绫赡谡谲鹬鳆谌谎辋唣虏镲诞铤蓠缡馒缦钮纽馐统锍缮鳝绑执纨帆矾赢绺摇掺经鸥请绢谓诽绯":
            self.assertNotIn(char, self.forms)
        # So do a few others.
        for char in "備縫鋒潔豔醖緑録舮鈩脌佸鴰":
            self.assertNotIn(char, self.forms)

    def test_separate_variants(self):
        # Mainland fonts keep the older form of a component in these separately encoded characters.
        for char in "橫黃奧吳別冊強虛錄淥旣溫娛侶宮戶勻囪":
            self.assertNotIn(char, self.forms)

    def test_extents(self):
        # A wrong coordinate in a table would stick out of the original character.
        for char, parts in self.forms.items():
            old, new = [
                bounds([point for part in outline for point in part])
                for outline in (self.original_parts(char), parts)
            ]
            self.assertLessEqual(
                max(old[0] - new[0], old[1] - new[1], new[2] - old[2], new[3] - old[3]), 70, char
            )

    def test_moons_with_shared_contours(self):
        # The body must survive when the inner strokes share its contour.
        # Only the left edge may move, together with the upright leg.
        for char in "瘠霄肖消":
            with self.subTest(char=char):
                base = contours(self.original, self.original.getBestCmap()[ord(char)])

                def bbox(parts):
                    return bounds([point for part in parts for point in part])

                self.assertEqual(bbox(self.forms[char])[1:], bbox(base)[1:])
        self.assertNotIn("煳", self.forms)
        self.assertEqual(len(self.forms["膜"]), 6)

    def test_regional_recipes(self):
        self.assertEqual(len(self.forms), 6004)
        for char in "肩零莹角虎毒黄令雨":
            self.assertIn(char, self.forms)
        for char in "过资煳":
            self.assertNotIn(char, self.forms)
        # The added stroke in the middle of 角 must extend below the last crossbar.
        self.assertTrue(any(500 < x < 570 and y < -80 for p in self.forms["角"] for x, y, _ in p))
        self.assertIn((493, 646, 635, 782), map(bounds, self.forms["肩"]))

    def test_review(self):
        with Path(__file__).with_name("review.tsv").open(encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        chars = [r["char"] for r in rows]
        self.assertEqual(len(chars), len(set(chars)))
        self.assertEqual(len(chars), 7628)
        self.assertEqual({r["char"] for r in rows if r["decision"] == "已修订"}, self.forms.keys())
        flags = [r["serif"] + r["sans"] for r in rows]
        self.assertEqual(
            "".join(c for c, flag in zip(chars, flags) if flag == "00"),
            "黄莹横镭雳雾霁霭颥鳕唠潆芜苁茎荆获蒌薮"
            "伛关区嘱囱处嬷将岙嵛巩师归径惨护枢欧残殴浅犏猬瓯瞩稳窭肤脱腽诗静魉麦邻",
        )
        self.assertNotIn("待确认", [r["decision"] for r in rows])
        gb = set(hanzi())
        # Noto was compared within GB 2312 only.
        self.assertEqual({c for c, flag in zip(chars, flags) if flag == "--"}, set(chars) - gb)
        self.assertEqual(flags.count("--"), 5251)
        self.assertEqual([flags.count(f) for f in ("11", "10", "01")], [2215, 20, 88])
        # Fingerprint the ordered result of candidates.py, not the manual decisions.
        inventory = "".join(c + flag for c, flag in zip(chars, flags) if flag not in ("00", "--"))
        self.assertEqual(
            hashlib.sha256(inventory.encode()).hexdigest(),
            "e4d38e262e3208dfa43c52993362200c279e5337dbf04f2dffa4c33de0f009e0",
        )
        for i, row in enumerate(rows):
            with self.subTest(char=row["char"]):
                self.assertEqual(row["unicode"], f"U+{ord(row['char']):04X}")
                self.assertIn(row["decision"], {"已修订", "底本相符", "风格差异", "需修改", "待确认"})
                self.assertTrue(row["reason"].strip())
                self.assertEqual(
                    [int(row[k]) for k in ("page", "row", "column")], [i // 96 + 1, i % 96 // 6 + 1, i % 6 + 1]
                )

    def test_identity(self):
        version = PROOF_VERSION
        if TARGET is not None:
            script = (ROOT / "build.py").read_text(encoding="utf-8")
            version = re.search(r'^VERSION = "([0-9.]+)"$', script, re.MULTILINE)[1]
        self.assertEqual(self.output["name"].getDebugName(5), f"Version {version}; TW-Kai 11512.1")
        self.assertEqual(f"{self.output['head'].fontRevision:.3f}", version)

    def test_component_variants(self):
        for char in "肼胩豚脲腙惰隋隳":
            old = contours(self.original, self.original.getBestCmap()[ord(char)])
            self.assertLess(len(self.forms[char]), len(old))
        for char in "肽脎朕脒腚腼媵滕煳":
            self.assertNotIn(char, self.forms)
        self.assertIn((148, 537, 928, 658), map(bounds, self.forms["丽"]))
        self.assertEqual(len(self.forms["叟"]), 2)
        self.assertEqual(len(self.forms["珊"]), 4)
        self.assertEqual(len(self.forms["望"]), 5)
        self.assertTrue(all(bounds(part)[1] > 450 for part in self.forms["望"][-2:]))

    def original_parts(self, char):
        return contours(self.original, self.original.getBestCmap()[ord(char)])

    def test_preserved_components(self):
        for char in "匕剩批揩此毖恁":
            self.assertNotIn(char, self.forms)
        # Keep the original 匕 even if a different radical is edited.
        for char, i in zip("花背嘴芘茈蒈褙觜", (3, 3, 7, 1, 2, 1, 2, 6)):
            self.assertIn(self.original_parts(char)[i], self.forms[char], char)
        for char, i in [("餮", 1), ("餐", 2)]:
            old = self.original_parts(char)
            self.assertEqual(self.forms[char][i : i + 2], old[i : i + 2])
            self.assertGreater(bounds(self.forms[char][-1])[1], bounds(old[i + 1])[3])
        for char, point in [("扉", (403, 638, 1)), ("戽", (426, 632, 1))]:
            self.assertNotIn(point, self.forms[char][0])

    def test_local_strokes(self):
        # New counter in 又; retain the dot above it. 内 has no closed counter.
        self.assertEqual(len(self.forms["芮"]), 2)
        for char in "茇菝":
            self.assertIn(self.original_parts(char)[-1], self.forms[char])
            self.assertEqual(len(self.forms[char]), len(self.original_parts(char)))
        for char, k, x, y in [
            ("割", 0, 372, 123),
            ("害", 0, 482, 123),
            ("豁", 1, 284, 140),
            ("瞎", 4, 611, 119),
        ]:
            self.assertIn((x + 1, y, 1), self.forms[char][k])
        # The original side strokes and hook retain their coordinates.
        for char, i, j in [
            ("搜", 2, 0),
            ("瘦", 4, 2),
            ("程", 1, 1),
            ("裎", 1, 1),
            ("纛", 5, 5),
            ("蜈", 3, 3),
            ("微", 0, 0),
        ]:
            part = self.original_parts(char)[i]
            self.assertGreater(len(set(part) & set(self.forms[char][j])), len(part) * 0.50, char)

    def test_stroke_weight(self):
        from fontTools.pens.areaPen import AreaPen

        def area(font, char):
            glyphs = font.getGlyphSet()
            pen = AreaPen(glyphs)
            glyphs[font.getBestCmap()[ord(char)]].draw(pen)
            return abs(pen.value)

        # Compare the regional forms, not the later optical corrections.
        with TTFont(self.source) as regional:
            for char in "差羞搓磋嵯嗟槎瘥蹉羌望程裎微廒搜瘦叟毒碡纛餐餮黄":
                replace(regional, regional.getBestCmap()[ord(char)], self.forms[char])
                ratio = area(regional, char) / area(self.original, char)
                self.assertTrue(0.90 <= ratio <= 1.10, (char, ratio))

    def stroke_width(self, glyph, vertical, cuts, span):
        from statistics import median

        from fontTools.pens.pointInsidePen import PointInsidePen

        # All probes are on isolated sections of a single stroke, in the
        # original 1024-unit grid, before any whole-glyph transformations.
        measures = []
        for cut in cuts:
            ink = []
            for pos in range(*span):
                xy = (pos + 0.5, cut + 0.5)
                pen = PointInsidePen(None, xy if vertical else xy[::-1])
                glyph.draw(pen)
                if pen.getResult():
                    ink.append(pos)
            self.assertTrue(ink)
            self.assertEqual(ink, list(range(ink[0], ink[-1] + 1)))
            self.assertGreater(ink[0], span[0])
            self.assertLess(ink[-1], span[1] - 1)
            measures.append(len(ink))
        return median(measures)

    def test_component_widths(self):
        probes = [
            # Character, stroke is vertical, three cuts, search interval.
            ("齄", True, (201, 210, 219), (564, 656)),
            ("鄹", True, (131, 140, 149), (340, 425)),
            ("珊", True, (180, 194, 209), (620, 722)),
            ("跚", True, (218, 231, 246), (664, 756)),
            ("蚋", True, (55, 75, 95), (850, 954)),
            ("述", True, (265, 275, 285), (531, 607)),
            ("襁", True, (238, 248, 258), (716, 811)),
            ("嗷", True, (75, 87, 99), (296, 411)),
            ("珊", False, (596, 612, 634), (268, 400)),
            ("跚", False, (640, 656, 675), (309, 432)),
            ("虞", False, (530, 550, 570), (275, 356)),
            ("鏊", False, (258, 267, 276), (611, 715)),
            ("螯", False, (260, 271, 282), (574, 676)),
        ]
        original = self.original.getGlyphSet()
        with TTFont(self.source) as regional:
            for char, vertical, cuts, span in probes:
                with self.subTest(char=char):
                    name = regional.getBestCmap()[ord(char)]
                    replace(regional, name, self.forms[char])
                    before = self.stroke_width(original[name], vertical, cuts, span)
                    after = self.stroke_width(regional.getGlyphSet()[name], vertical, cuts, span)
                    self.assertAlmostEqual(after, before, delta=3)

            # The final bar and the lower edge of 日 should be comparable.
            name = regional.getBestCmap()[ord("齄")]
            glyph = regional.getGlyphSet()[name]
            for span in [(-100, 0), (10, 105)]:
                self.assertAlmostEqual(self.stroke_width(glyph, False, (670, 703, 740), span), 40, delta=5)

    def test_resized_strokes(self):
        # A stroke keeps the weight of its neighbours when its component is resized.
        probes = [
            # Character, stroke is vertical, cut, search interval, width range.
            ("瀗", False, 565, (460, 530), 20, 28),
            ("耚", False, 225, (480, 570), 28, 38),
            ("耮", False, 205, (500, 580), 30, 40),
            ("剨", False, 300, (540, 610), 27, 36),
            ("麨", False, 350, (190, 250), 27, 36),
            ("䴮", False, 350, (205, 275), 29, 38),
            ("㧖", False, 640, (520, 620), 27, 36),
            ("阸", False, 640, (500, 600), 26, 36),
            ("翇", False, 500, (80, 180), 24, 34),
            ("坺", False, 620, (260, 390), 31, 40),
            ("棢", False, 650, (30, 130), 26, 36),
            ("㢾", True, 340, (600, 720), 29, 38),
            ("吂", False, 420, (185, 500), 32, 46),
            ("䥰", False, 640, (310, 530), 34, 48),
            ("奩", False, 500, (-180, 70), 32, 46),
            ("㙠", False, 360, (130, 360), 34, 46),
            ("䡎", False, 700, (150, 470), 38, 52),
            ("㧂", False, 620, (300, 530), 38, 52),
            ("妭", False, 680, (210, 440), 38, 52),
            ("鮁", False, 660, (170, 440), 38, 52),
        ]
        with TTFont(self.source) as regional:
            for char, vertical, cut, span, least, most in probes:
                with self.subTest(char=char):
                    name = regional.getBestCmap()[ord(char)]
                    replace(regional, name, self.forms[char])
                    glyph = regional.getGlyphSet()[name]
                    width = self.stroke_width(glyph, vertical, (cut - 1, cut, cut + 1), span)
                    self.assertTrue(least <= width <= most, width)

    def test_paired_strokes(self):
        # Both uprights of 非 are one stroke; the left one is slightly lighter down to its foot.
        with TTFont(self.source) as regional:
            for char, cuts, left, right in [
                ("非", (410, 255, 60), (340, 520), (560, 720)),
                ("排", (340, 215, 40), (500, 680), (690, 850)),
                ("悲", (530, 425, 290), (360, 500), (530, 680)),
                ("霏", (195, 95, -50), (330, 480), (500, 670)),
            ]:
                name = regional.getBestCmap()[ord(char)]
                replace(regional, name, self.forms[char])
                glyph = regional.getGlyphSet()[name]
                for y in cuts:
                    with self.subTest(char=char, y=y):
                        a, b = [self.stroke_width(glyph, True, (y - 1, y, y + 1), x) for x in (left, right)]
                        self.assertTrue(0.85 <= a / b <= 1, (a, b))
        # The dots in the tilted 月 are one shape at two places.
        for char in "炙然燃":
            first, second = self.forms[char][-2:]
            dx, dy = first[0][0] - second[0][0], first[0][1] - second[0][1]
            self.assertEqual(first, [(x + dx, y + dy, flag) for x, y, flag in second], char)

    def test_kept_frames(self):
        # The middle bar of 彐 is shortened; the frame around it stays where it was.
        with TTFont(self.source) as regional:
            # Below and above the middle bar.
            for char, cuts in [("雪", (40, 140)), ("侵", (490, 600)), ("灵", (470, 590)), ("慧", (105, 205))]:
                for y in cuts:
                    with self.subTest(char=char, y=y):
                        row = [(x, y) for x in range(600, 1000)]
                        before, after = [
                            [x for (x, _), ink in zip(row, self.ink(regional, char, parts, row)) if ink]
                            for parts in (self.original_parts(char), self.forms[char])
                        ]
                        self.assertEqual(before, after)

    def test_stroke_joins(self):
        with TTFont(self.source) as regional:
            glyphs = regional.getGlyphSet()
            cmap = regional.getBestCmap()
            # Follow the left stem above and below the first bar of 月.
            # A remnant of the old diagonal leaves a step in the stem.
            for char, x, y in [
                ("稍", 594, 261),
                ("胍", 176, 437),
                ("膳", 226, 422),
                ("臆", 227, 424),
                ("臃", 201, 430),
                ("瑚", 724, 401),
                ("蛸", 598, 271),
                ("臌", 174, 422),
            ]:
                with self.subTest(char=char):
                    name = cmap[ord(char)]
                    replace(regional, name, self.forms[char])
                    widths = [
                        self.stroke_width(glyphs[name], True, (z - 1, z, z + 1), (x - 71, x + 20))
                        for z in (y + 39, y + 14, y - 52)
                    ]
                    self.assertLessEqual(max(widths) - min(widths), 8, widths)

            # Probe both ends of the connecting bar, short of the fold.
            for char, left, right, span in [
                ("亮", 461, 528, (132, 233)),
                ("虎", 492, 554, (123, 218)),
                ("唬", 601, 642, (98, 188)),
                ("篪", 568, 592, (40, 101)),
                ("沿", 557, 641, (518, 667)),
                ("薇", 437, 469, (90, 168)),
                ("霺", 453, 475, (27, 99)),
            ]:
                with self.subTest(char=char):
                    name = cmap[ord(char)]
                    replace(regional, name, self.forms[char])
                    a, b = [
                        self.stroke_width(glyphs[name], False, (x - 1, x, x + 1), span) for x in (left, right)
                    ]
                    self.assertTrue(28 <= min(a, b) <= max(a, b) <= 50, (a, b))
                    self.assertLessEqual(abs(a - b), 8, (a, b))

    def test_local_clearance(self):
        from fontTools.pens.pointInsidePen import PointInsidePen

        # Small white patches between adjacent strokes, on the regional grid.
        # 瘩 needs clearance on the left as well as below the grass radical.
        probes = [
            ("薇", 453, 168),
            ("薇", 453, 90),
            ("嶶", 442, 174),
            ("瘩", 357, 424),
            ("瘩", 543, 375),
            ("藿", 594, 416),
            ("霸", 411, 412),
            ("霉", 382, 443),
            ("匾", 462, 623),
            ("囹", 442, 402),
            ("翎", 290, 404),
            ("飧", 540, 511),
            ("毒", 435, 138),
            ("碡", 612, 155),
            ("茎", 500, 190),
        ]
        with TTFont(self.source) as regional:
            glyphs = regional.getGlyphSet()
            for char, x, y in probes:
                with self.subTest(char=char, x=x, y=y):
                    name = regional.getBestCmap()[ord(char)]
                    replace(regional, name, self.forms[char])
                    for u in (x - 2, x, x + 2):
                        for v in (y - 2, y, y + 2):
                            pen = PointInsidePen(None, (u + 0.5, v + 0.5))
                            glyphs[name].draw(pen)
                            self.assertFalse(pen.getResult(), (u, v))

    def test_rain_groups(self):
        recipes = rain_recipes()
        self.assertEqual(len(recipes), 296)
        self.assertEqual(len(set(recipes) & set(hanzi())), 53)
        self.assertEqual({c: len(v) for c, v in recipes.items() if len(v) > 1}, {"䨺": 3, "䨻": 4, "靐": 3})
        self.assertEqual(
            {c for c, groups in recipes.items() if any(-1 in ids for ids, *_ in groups)}, RAIN_SHARED.keys()
        )
        for char, groups in recipes.items():
            with self.subTest(char=char):
                parts = self.forms[char]
                used = set()
                for ids, w, h, centres in groups:
                    self.assertEqual(len(set(ids)), 4)
                    self.assertLess(max(x for x, _ in centres[:2]), min(x for x, _ in centres[2:]))
                    for top, bottom in ((0, 1), (2, 3)):
                        self.assertGreater(centres[top][1], centres[bottom][1])
                    if char in "㸌䉙䨎灞㵢㽭䇕䡼䨭擂橒檑燸礌礝礵醽":
                        left = centres[0][1] - centres[1][1]
                        right = centres[2][1] - centres[3][1]
                        self.assertEqual(left, right)
                        self.assertTrue(h <= left <= 1.5 * h)
                    shapes = []
                    for x, y in centres:
                        l, b = x - w // 2, y - h // 2
                        matches = [i for i, p in enumerate(parts) if bounds(p) == (l, b, l + w, b + h)]
                        self.assertEqual(len(matches), 1)
                        self.assertNotIn(matches[0], used)
                        used.add(matches[0])
                        shapes.append([(u - l, v - b, f) for u, v, f in parts[matches[0]]])
                    self.assertTrue(all(shape == shapes[0] for shape in shapes))
                    # At the left edge the brush enters high and leaves low on the right.
                    self.assertGreater(min(v for u, v, _ in shapes[0] if u == 0), h * 0.75)
                    self.assertLess(max(v for u, v, _ in shapes[0] if u == w), h * 0.65)

    def test_yellow_stems(self):
        # Sample the start, the shaft outside and inside the frame, and the end.
        probes = [
            ("黄", 505, (377, 345, 291, 240, 115)),
            ("磺", 670, (320, 288, 244, 190, 81)),
            ("簧", 493, (270, 249, 202, 160, 62)),
            ("潢", 608, (333, 304, 252, 208, 101)),
            ("璜", 620, (323, 288, 234, 200, 99)),
            ("癀", 616, (282, 267, 219, 175, 88)),
            ("蟥", 642, (334, 300, 247, 206, 107)),
            ("横", 665, (398, 365, 308, 260, 142)),
        ]
        with TTFont(self.source) as regional:
            glyphs = regional.getGlyphSet()
            for char, x, ys in probes:
                with self.subTest(char=char):
                    name = regional.getBestCmap()[ord(char)]
                    replace(regional, name, self.forms[char])
                    widths = [
                        self.stroke_width(glyphs[name], True, (y - 1, y, y + 1), (x - 45, x + 45)) for y in ys
                    ]
                    self.assertLessEqual(max(widths[1:4]) - min(widths[1:4]), 4, widths)
                    self.assertGreater(widths[0], widths[1])
                    self.assertLess(widths[-1], widths[-2])

    def test_head_spacing(self):
        from fontTools.pens.pointInsidePen import PointInsidePen

        with TTFont(self.source) as regional:
            glyphs = regional.getGlyphSet()

            def runs(char, cut, start, stop, vertical=False):
                name = regional.getBestCmap()[ord(char)]
                replace(regional, name, self.forms[char])
                edges = []
                inside = False
                for pos in range(start, stop):
                    xy = (cut + 0.5, pos + 0.5)
                    pen = PointInsidePen(None, xy[::-1] if vertical else xy)
                    glyphs[name].draw(pen)
                    if pen.getResult() != inside:
                        inside = not inside
                        edges.append(pos)
                self.assertFalse(inside, char)
                return edges

            # No extra horizontal across the two stems. The white band is
            # shorter in compounds than in standalone 黄.
            for char, x, start, stop in [
                ("黄", 510, 400, 630),
                ("磺", 670, 355, 525),
                ("横", 664, 429, 610),
                ("簧", 493, 305, 465),
                ("潢", 600, 367, 542),
                ("璜", 614, 360, 526),
                ("癀", 615, 322, 471),
                ("蟥", 644, 373, 537),
            ]:
                with self.subTest(char=char):
                    _, bottom, top, _ = runs(char, x, start, stop)
                    low, high = (115, 130) if char == "黄" else (75, 96)
                    self.assertTrue(low <= top - bottom <= high, (char, top - bottom))

            for char, x, start, stop, minimum, maximum in [
                ("丰", 344, 270, 560, 115, 137),
                ("丰", 665, 322, 610, 108, 128),
                ("害", 638, 277, 525, 60, 85),
                ("耜", 466, 380, 617, 75, 97),
            ]:
                with self.subTest(char=char):
                    a, b, c, d = runs(char, x, start, stop)
                    self.assertLessEqual(abs((d - c) - (b - a)), 7)
                    self.assertTrue(minimum <= c - b <= maximum)
            for x, start, stop, low, high in [(540, 250, 485, 80, 105), (765, 300, 690, 45, 65)]:
                _, b, c, _ = runs("埕", x, start, stop)
                self.assertTrue(low <= c - b <= high)
            for char, x, above, below in [
                ("枘", 682, 490, 418),
                ("蚋", 695, 490, 418),
                ("衲", 702, 490, 418),
                ("芮", 482, 383, 329),
                ("肭", 687, 505, 444),
                ("㕯", 515, 607, 542),
                ("抐", 669, 502, 439),
                ("蜹", 679, 412, 344),
                ("㨥", 762, 504, 434),
            ]:
                with self.subTest(char=char):
                    a, b = runs(char, above, x - 50, x + 50, True)
                    u, v = runs(char, below, x - 50, x + 50, True)
                    self.assertLessEqual(abs((a + b) - (u + v)), 14)
                    self.assertLessEqual(abs((b - a) - (v - u)), 6)

    def test_moon_and_mother(self):
        from fontTools.pens.areaPen import AreaPen

        # Both inner bars of 月 should run up to an almost upright right stroke.
        with TTFont(self.source) as regional:
            name = regional.getBestCmap()[ord("望")]
            replace(regional, name, self.forms["望"])
            glyph = regional.getGlyphSet()[name]
            for y in (406, 540, 635):
                thickness = self.stroke_width(glyph, True, (y - 1, y, y + 1), (784, 895))
                self.assertTrue(46 <= thickness <= 60)
            for char, minima in [("毒", (5400, 4000)), ("碡", (3200, 2900)), ("纛", (940, 750))]:
                for dot, minimum in zip(self.forms[char][-2:], minima, strict=True):
                    replace(regional, name, [dot])
                    pen = AreaPen(None)
                    regional.getGlyphSet()[name].draw(pen)
                    self.assertGreater(abs(pen.value), minimum, char)

    def test_compound_details(self):
        # Distinguish the two encodings of 内 and the two forms of 呐.
        for char in "內内吶呐":
            self.assertNotIn(char, self.forms)
        self.assertEqual(self.forms["㕯"][:2], self.original_parts("㕯")[:2])
        for char in "㨅焫蒳蜹䖅蕓蕶蘎蘦虂":
            with self.subTest(char=char):
                # The single grass stroke spans both uprights.
                left, bottom, right, _ = bounds(self.forms[char][0])
                self.assertGreater(right - left, 450)
                self.assertGreater(bottom, 450)
        for char in "龗靇蘎䨭霡霢":
            self.assertLess(len(self.forms[char]), len(self.original_parts(char)), char)
        # The folded stroke joins the sweep, but the dot remains separate.
        self.assertEqual(len(self.forms["魃"]), len(self.original_parts("魃")) - 1)
        self.assertEqual(self.forms["魃"][-2:], self.original_parts("魃")[-2:])
        left, _, right, _ = bounds(self.forms["嗟"][3])
        self.assertAlmostEqual((left + right) / 2, 644, delta=10)
        with TTFont(self.source) as regional:
            glyphs = regional.getGlyphSet()
            for char, x, span, low, high in [
                ("魃", 706, (275, 385), 35, 44),
                ("霻", 497, (-128, -35), 28, 38),
                ("龗", 304, (-38, 22), 21, 31),
                ("龗", 304, (25, 86), 21, 31),
                ("靇", 304, (-36, 34), 22, 32),
                ("靇", 304, (41, 106), 22, 32),
            ]:
                with self.subTest(char=char, span=span):
                    name = regional.getBestCmap()[ord(char)]
                    replace(regional, name, self.forms[char])
                    width = self.stroke_width(glyphs[name], False, (x - 1, x, x + 1), span)
                    self.assertTrue(low <= width <= high, width)

    def test_component_counters(self):
        # Keep the original counters of 虫. Translate both contours of 口
        # together so its centre is aligned with the stem below it.
        for char, indices in [("襁", (2, 3)), ("糨", (3, 4))]:
            for i in indices:
                self.assertIn(self.original_parts(char)[i], self.forms[char], char)
        mouth = self.forms["虞"][1:3]
        for before, after in zip(self.original_parts("虞")[2:4], mouth, strict=True):
            self.assertEqual([(x - 43, y, flag) for x, y, flag in before], after)
        for char, k in [("珊", 2), ("跚", 3)]:
            old = self.original_parts(char)
            self.assertIn(old[k], self.forms[char])
            self.assertNotIn(old[k + 1], self.forms[char])
            self.assertIn(old[k + 2], self.forms[char])
        for char in "齄鄹聚虞珊跚述沭怵秫襁糨芮衲枘蚋致氯嗷鏊螯獒聱熬遨傲栓拴荃筌":
            with self.subTest(char=char):
                for contour in self.forms[char]:
                    self.assertGreater(len(contour), 2)
                    self.assertTrue(all(a[:2] != b[:2] for a, b in zip(contour, contour[1:] + contour[:1])))

    def test_proof_rows(self):
        # Heights are relative to the neighbours, so a common baseline shift cancels.
        for row in ("髂髑骨滑骼髓", "菌苛苦葵蕾莉"):
            cmap = self.output.getBestCmap()
            glyphs = [self.output["glyf"][cmap[ord(c)]] for c in row]
            focus = glyphs.pop(2)
            heights = [g.yMax - g.yMin for g in glyphs]
            centres = [(g.yMax + g.yMin) / 2 for g in glyphs]
            self.assertLess(abs(focus.yMax - focus.yMin - sum(heights) / 5), 23)
            self.assertLess(abs((focus.yMax + focus.yMin) / 2 - sum(centres) / 5), 13)

    def test_family_metrics(self):
        from statistics import mean

        from fontTools.pens.statisticsPen import StatisticsPen

        cmap = self.output.getBestCmap()
        glyf = self.output["glyf"]
        glyphs = self.output.getGlyphSet()
        heights, widths = [], []
        for c in hanzi()[:3755]:
            name = cmap[ord(c)]
            pen = StatisticsPen(glyphs)
            glyphs[name].draw(pen)
            heights.append(pen.meanY)
            widths.append(glyf[name].xMax - glyf[name].xMin)
        self.assertAlmostEqual(mean(heights) / 1024, 0.381, delta=0.0015)
        self.assertAlmostEqual(mean(widths) / 1024, 0.921, delta=0.003)
        for code, name in cmap.items():
            if 0x3400 <= code <= 0x4DBF or 0x4E00 <= code <= 0x9FFF:
                g = glyf[name]
                self.assertGreaterEqual(g.xMin, 12, name)
                self.assertLessEqual(g.xMax, 1012, name)
                self.assertGreaterEqual(g.yMin, -110, name)
                self.assertLessEqual(g.yMax, 892, name)

    def test_marks(self):
        from build import MARKS, vertical_mapping

        cmap = self.output.getBestCmap()
        vertical = vertical_mapping(self.output)
        for char in MARKS:
            name = cmap[ord(char)]
            self.assertEqual(contours(self.output, vertical[name]), contours(self.original, name))
            self.assertLess(self.output["glyf"][name].xMax, 512)
        dash = self.output["glyf"][cmap[0x2014]]
        self.assertEqual((dash.xMin, dash.xMax), (0, 1024))
        for char in "A0z":
            name = cmap[ord(char)]
            self.assertEqual(contours(self.output, name), contours(self.original, name))

    def test_decomposition(self):
        self.assertEqual(len(set(hanzi())), 6763)
        parts = {"茨": set("艹次"), "次": set("冫欠"), "冫": {"冫"}}
        self.assertEqual(components("茨", parts), set("茨艹次冫欠"))


if __name__ == "__main__":
    if "--font" in sys.argv:
        i = sys.argv.index("--font")
        TARGET = Path(sys.argv.pop(i + 1))
        sys.argv.pop(i)
    unittest.main()
