# Changelog

The entry of a version is used as the notes of its GitHub release and as the
text of its CTAN announcement, so entries are written in English.

## 0.160

- Add Yinshui QuanKai Regular, based on TW-Kai 11512.1, as a second Kai
  family. The collection now contains seven fonts. Yinshui WenKai remains
  the default Kai family.
- Revise 6,002 hanzi and two radical symbols in QuanKai for mainland
  Chinese usage: 1,214 hanzi in GB 2312 and 4,788 others that share their
  components. Adjust glyph size, position and punctuation to match the
  other Yinshui families, retaining the original forms of seven punctuation
  marks for vertical text.

## 0.150

- Remove the synthesised bold weights of Yinshui WenKai and Yinshui
  ZhuqueFang. The six fonts in this release are the same as in 0.130
  apart from their version identifiers and the resulting checksums.
- Building the fonts once again requires only fontTools, with Python
  3.11 or later.

## 0.140

- New fonts: Yinshui WenKai Bold and Yinshui ZhuqueFang Bold. They are the
  regular fonts with every stroke thickened, by 27.4 and 23.4 units, so that
  the level-1 hanzi of GB 2312 have 149% of the ink of the regular font, as in
  Yinshui Song and Yinshui Hei. The outline moves outwards by half that
  distance, with round corners, which is the shape that fake bold gives; stored
  in a font, it comes out the same under every TeX engine. Glyph order,
  character map, advance widths and OpenType features are those of the regular
  fonts. These are thickened fonts, not bold designs.
- Building the fonts needs Python 3.12 or later and more packages than before;
  see `requirements.txt`.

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
