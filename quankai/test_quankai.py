"""Run from the repository root with python quankai/test_quankai.py."""

import unittest

from candidates import components, hanzi
from fontTools.ttLib import TTFont
from mainland import bounds, contours, mainland_forms

from build import POSTSCRIPT, ROOT, verify


class ProofTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = ROOT / "cache/TW-Kai.ttf"
        cls.target = ROOT / "tmp/quankai" / f"{POSTSCRIPT}.ttf"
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

    def test_moons_with_shared_contours(self):
        # The body must survive when the inner strokes share its contour.
        for char in "瘠霄肖消":
            with self.subTest(char=char):
                base = contours(self.original, self.original.getBestCmap()[ord(char)])

                def bbox(parts):
                    return bounds([point for part in parts for point in part])

                self.assertEqual(bbox(self.forms[char]), bbox(base))
        self.assertNotIn("煳", self.forms)
        self.assertEqual(len(self.forms["膜"]), 6)

    def test_regional_recipes(self):
        self.assertEqual(len(self.forms), 716)
        for char in "肩零莹角虎毒黄令雨":
            self.assertIn(char, self.forms)
        for char in "过资煳":
            self.assertNotIn(char, self.forms)
        # The added stroke in the middle of 角 must extend below the last crossbar.
        self.assertTrue(any(500 < x < 570 and y < -80 for p in self.forms["角"] for x, y, _ in p))
        self.assertIn((491, 632, 633, 768), map(bounds, self.forms["肩"]))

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

    def test_decomposition(self):
        self.assertEqual(len(set(hanzi())), 6763)
        parts = {"茨": set("艹次"), "次": set("冫欠"), "冫": {"冫"}}
        self.assertEqual(components("茨", parts), set("茨艹次冫欠"))


if __name__ == "__main__":
    unittest.main()
