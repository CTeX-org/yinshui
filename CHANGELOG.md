# Changelog

The entry of a version is used as the notes of its GitHub release and as the
text of its CTAN announcement, so entries are written in English.

## 0.130

- Yinshui Song, Yinshui Hei: the em dash (U+2014) is a full-width bar at the
  height of the hanzi centre that fills its cell, so two dashes in a row join
  and look the same under every TeX engine. Before, it was the proportional
  Latin dash of Source Han unless the engine applied the `locl` feature.
- Yinshui Song, Yinshui Hei, Yinshui ZhuqueFang: the midline ellipsis (U+22EF)
  has a glyph of its own. Before, it shared its glyph with the ellipsis
  (U+2026), and an ellipsis copied from a PDF could come out as U+22EF.
- Yinshui WenKai, Yinshui ZhuqueFang: the `post` table no longer holds glyph
  names. pdfTeX embeds these fonts much faster as a result.

## 0.120

- Yinshui Song, Yinshui Hei: built from the full Simplified Chinese fonts of
  Source Han, which hold the glyphs of all five regions (65535 glyphs), instead
  of the mainland China subsets.
- Yinshui WenKai, Yinshui ZhuqueFang: the CJK glyphs are moved up, and the
  ideographs and kana are slightly enlarged, so that they sit at the same
  height as the glyphs of Yinshui Song and come closer to them in size.

## 0.110

- New fonts: Yinshui WenKai, from LXGW WenKai GB Lite, and Yinshui ZhuqueFang,
  from Zhuque Fangsong.

## 0.100

- First release: Yinshui Song and Yinshui Hei, Regular and Bold, converted
  from Source Han Serif and Source Han Sans to TrueType outlines.
