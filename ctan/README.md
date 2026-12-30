# The Yinshui fonts

Yinshui (饮水) provides seven Chinese fonts in five families and four styles.
They are intended as fallback fonts for the ctex bundle on systems without
Chinese fonts.

| Style    | Family             | Files                                                 | Made from                |
|----------|--------------------|-------------------------------------------------------|--------------------------|
| Song     | Yinshui Song       | `YinshuiSong-Regular.ttf`, `YinshuiSong-Bold.ttf`     | Source Han Serif SC 2.003 |
| Hei      | Yinshui Hei        | `YinshuiHei-Regular.ttf`, `YinshuiHei-Bold.ttf`       | Source Han Sans SC 2.005  |
| Kai      | Yinshui WenKai     | `YinshuiWenKai-Regular.ttf`                           | LXGW WenKai GB Lite 1.530 |
| Kai      | Yinshui QuanKai    | `YinshuiQuanKai-Regular.ttf`                          | TW-Kai 11512.1            |
| Fangsong | Yinshui ZhuqueFang | `YinshuiZhuqueFang-Regular.ttf`                       | Zhuque Fangsong 0.212     |

Yinshui WenKai remains the default Kai family. To use Yinshui QuanKai
instead, select `YinshuiQuanKai-Regular.ttf` explicitly. QuanKai is based on
TW-Kai (全字庫正楷體). Selected character forms follow mainland Chinese usage.
Glyph size and position are adjusted to match the other families.

All fonts have TrueType outlines, so pdfTeX can embed them as well as XeTeX,
LuaTeX and dvipdfmx.

The name comes from the idiom 饮水思源, "when you drink the water, think of
its source": the fonts are Modified Versions of the fonts named above, and
are renamed as the SIL Open Font License asks. What was changed, and why, is
described in `yinshui.pdf`.

## Files

- `Yinshui*.ttf`: the fonts.
- `yinshui.pdf`, `yinshui.tex`: the documentation and its source.
- `OFL.txt`: the licence of the fonts, with the copyright notices of the
  fonts they are made from.
- `build.py`, `requirements.txt`: the script that builds the fonts from the
  original fonts and checks every result against its source, and its
  dependencies.
- `quankai/`: the QuanKai build modules and outline data, the candidate
  selection script, the review table and the tests. Keep this directory
  next to `build.py` when rebuilding the fonts.
- `CHANGELOG.md`: the changes of each version.
- `LICENSE`: the licence of the scripts and the documentation.

## Licence

The fonts are licensed under the SIL Open Font License, Version 1.1; see
`OFL.txt`. The build scripts and the documentation are licensed under the
Apache License, Version 2.0; see `LICENSE`.

## Development

The fonts are built and released at <https://github.com/CTeX-org/yinshui>.
Please report problems at <https://github.com/CTeX-org/yinshui/issues>.
