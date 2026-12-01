# The Yinshui fonts

Yinshui (饮水) is a set of Chinese fonts in the four styles that Chinese
typesetting commonly uses. It is made for the ctex bundle, as the fonts to
fall back on where the operating system provides no Chinese fonts.

| Style    | Family             | Files                                                 | Made from                |
|----------|--------------------|-------------------------------------------------------|--------------------------|
| Song     | Yinshui Song       | `YinshuiSong-Regular.ttf`, `YinshuiSong-Bold.ttf`     | Source Han Serif SC 2.003 |
| Hei      | Yinshui Hei        | `YinshuiHei-Regular.ttf`, `YinshuiHei-Bold.ttf`       | Source Han Sans SC 2.005  |
| Kai      | Yinshui WenKai     | `YinshuiWenKai-Regular.ttf`, `YinshuiWenKai-Bold.ttf` | LXGW WenKai GB Lite 1.530 |
| Fangsong | Yinshui ZhuqueFang | `YinshuiZhuqueFang-Regular.ttf`, `YinshuiZhuqueFang-Bold.ttf` | Zhuque Fangsong 0.212 |

All fonts have TrueType outlines, so pdfTeX can embed them as well as XeTeX,
LuaTeX and dvipdfmx. The bold fonts of Yinshui WenKai and Yinshui ZhuqueFang
are synthesised: they are the regular fonts with every stroke thickened.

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
- `CHANGELOG.md`: the changes of each version.
- `LICENSE`: the licence of the script and the documentation.

## Licence

The fonts are licensed under the SIL Open Font License, Version 1.1; see
`OFL.txt`. The build script and the documentation are licensed under the
Apache License, Version 2.0; see `LICENSE`.

## Development

The fonts are built and released at <https://github.com/CTeX-org/yinshui>.
Please report problems at <https://github.com/CTeX-org/yinshui/issues>.
