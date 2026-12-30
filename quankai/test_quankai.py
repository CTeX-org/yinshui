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
        for font, expected in [(self.original, [2, 2]), (self.output, [1, 1])]:
            parts = contours(font, font.getBestCmap()[ord("髓")])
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

    def test_decomposition(self):
        self.assertEqual(len(set(hanzi())), 6763)
        parts = {"茨": set("艹次"), "次": set("冫欠"), "冫": {"冫"}}
        self.assertEqual(components("茨", parts), set("茨艹次冫欠"))


if __name__ == "__main__":
    unittest.main()
