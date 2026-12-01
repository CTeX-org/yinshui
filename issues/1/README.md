# 给饮水宋体、黑体加 hinting 的尝试

本目录是 [#1](https://github.com/CTeX-org/yinshui/issues/1) 用到的图、脚本、测试文档和结果。

## 环境

- 饮水字体 0.130；思源宋体 2.003、思源黑体 2.005 的简体中文全量版 OTF。
- TeX Live 2026：XeTeX 0.999998，LuaHBTeX 1.24.0，pdfTeX 1.40.29。
- 渲染：Poppler 26.11.0，MuPDF 1.28.6（PyMuPDF 2.2），PDFium 159.0.8149.0（pypdfium2 5.15.2），Ghostscript 10.08.0，Chromium 156.0.8078.114，Firefox ESR 153.8.0。Poppler 和 Ghostscript 链接的是 FreeType 2.15.0。
- 直接调用 FreeType：2.15.0 和 2.13.2（freetype-py 自带的版本）。
- 工具：Chlorophytum 0.50（Node.js 22.23.5，版本见 `chlorophytum/package-lock.json`），ttfautohint 1.8.4，FontForge 20230101，fontTools 4.69.1。
- ttfautohint、FontForge 和两个浏览器装在 Docker 容器里，见 `docker/`。

## 测试字体

本分支不存放字体文件。`scripts/fonts.sh` 从饮水 0.130 和思源的 OTF 生成下面这些测试字体，每个都是约 4000 个字形的子集（ASCII、中文标点、GB 2312 一级汉字和几个生僻字）。`Song-` 开头的由宋体得到，`Hei-` 开头的由黑体得到。

| 文件 | 内容 |
|---|---|
| `*-none.ttf` | 饮水 0.130 的子集，没有 hinting |
| `*-chl.ttf` | 用 Chlorophytum 加上指令 |
| `*-chlnf.ttf` | 同上，但把 Chlorophytum 给每个字形加的 `OVERLAP_SIMPLE` 标志清掉，只留指令 |
| `*-tta.ttf` | 用 ttfautohint 加上指令，默认参数 |
| `*-ffi.ttf` | FontForge 把思源 OTF 转成 TrueType，并由 CFF stem hint 生成指令；字体已改名 |
| `*-gasp.ttf` | 没有字形指令，只补 `gasp` 表和 7 字节的 `prep` |
| `*-cff.otf` | 思源 OTF 的子集，保留 CFF hint |
| `*-cff0.otf` | 思源 OTF 的子集，去掉 CFF hint；字体已改名 |

Chlorophytum 两次运行生成的指令字节不完全相同，渲染出的位图相同（1500 个汉字、4 个字号逐个比较过）。

## 文件

| 文件 | 内容 |
|---|---|
| `hinting-renderers.png`、`hinting-renderers.svg` | 各渲染器下各测试字体的深色像素占比 |
| `hinting-poppler.png`、`hinting-pdfium.png`、`hinting-ghostscript.png`、`hinting-firefox.png` | 测试页上 10pt 的第一行在 96 dpi 下的渲染结果，放大四倍 |
| `hinting-poppler-on.png` | 同上，Poppler 打开“文字 hinting”选项 |
| `hinting-freetype.png` | 不经过 PDF，直接用 FreeType 在 13 ppem 下渲染 |
| `test.tex` | 测试页：同一段文字从 6pt 排到 14pt |
| `pdf/` | 每个测试字体分别用 XeLaTeX、LuaLaTeX 排出的测试页，可以直接拿到别的阅读器里看 |
| `results/pixels.txt` | 七种渲染方式、两种分辨率下的比较：与对照不同的像素占比、深色像素占比、相对墨量 |
| `results/browsers.txt` | Chromium 和 Firefox 截屏的同类比较 |
| `results/freetype-2.15.txt`、`results/freetype-2.13.txt` | FreeType 各 hinting 模式下的深色像素占比 |
| `results/embedded.txt` | 测试页的 PDF 里嵌入的字体还带着哪些 hinting 数据 |
| `results/test-fonts.txt`、`results/full-fonts.txt` | 测试字体和完整字体里的 hinting 数据；完整字体的体积 |
| `results/engines.txt` | 五种编译方式下，宋体 Regular 换成带指令的版本前后的编译时间和 PDF 大小 |
| `chlorophytum/` | Chlorophytum 的配置和依赖版本。`hani.json` 取自更纱黑体（be5invis/Sarasa-Gothic，提交 7e4d1074d586）的 `hcfg/Regular.json`，只保留处理汉字的一段，去掉了针对黑体的笔画宽度参数 |
| `docker/` | 两个容器镜像的定义 |
| `scripts/` | 见下一节 |

`results/pixels.txt` 各列的含义写在 `scripts/render.py` 开头。深色像素占比是指着墨像素里比 75% 灰更深的那部分：笔画正好落在像素格上时渲染成深色像素，跨在两行或两列像素之间时渲染成两排灰色像素。

## 复现

需要 Python 3 和 fontTools、PyMuPDF、pypdfium2、freetype-py、numpy、Pillow，以及 TeX Live、Poppler（含 poppler-cpp）、Ghostscript、ImageMagick、`rsvg-convert`、Docker。在本目录下执行：

```sh
docker build -t yinshui-hinting -f docker/tools.Dockerfile docker
docker build -t yinshui-browser -f docker/browsers.Dockerfile docker

# 测试字体，写到 work/fonts/。Chlorophytum 处理每个子集约需 45 分钟的处理器时间
sh scripts/fonts.sh <饮水 0.130 所在目录> <思源 OTF 所在目录>

cd work
../scripts/typeset.sh                                # 测试页，写到 work/pdf/
g++ -std=c++20 -o poppler-hinting ../scripts/poppler_hinting.cpp $(pkg-config --cflags --libs poppler-cpp)
python3 ../scripts/render.py > ../results/pixels.txt
docker run --rm --shm-size=1g -v "$PWD":/w -v "$PWD/../scripts":/s:ro yinshui-browser \
  /s/browsers.sh none chl tta ffi cff cff0
python3 ../scripts/browsers.py > ../results/browsers.txt
python3 ../scripts/ft_modes.py --save png fonts/Song-*.ttf fonts/Song-*.otf fonts/Hei-*.ttf fonts/Hei-*.otf \
  > ../results/freetype-2.15.txt
python3 ../scripts/embedded.py pdf/*-Song-*.pdf > ../results/embedded.txt
python3 ../scripts/tables.py fonts/* > ../results/test-fonts.txt

# 图
python3 ../scripts/figures.py <YinshuiHei-Regular.ttf> ..
python3 ../scripts/charts.py ../results ..
rsvg-convert -z 2 -o ../hinting-renderers.png ../hinting-renderers.svg
```

完整字体的数据是这样得到的：

```sh
# ttfautohint：宋体 Regular 21 秒，黑体 Regular 14 秒
ttfautohint -n YinshuiSong-Regular.ttf YinshuiSong-Regular-tta.ttf

# Chlorophytum：宋体 Regular 用 40 个进程跑了约 35 分钟，约 22 核时
node node_modules/@chlorophytum/cli/bin/_startup hint -c hani.json -h cache.gz --jobs 40 \
  YinshuiSong-Regular.ttf Song-Regular.hint.gz
node node_modules/@chlorophytum/cli/bin/_startup instruct -c hani.json \
  YinshuiSong-Regular.ttf Song-Regular.hint.gz YinshuiSong-Regular-chl.ttf
```

`results/engines.txt` 用的是 [ctex-kit 的 gh-assets 分支里 `issues/1131/engine/`](https://github.com/CTeX-org/ctex-kit/tree/gh-assets/issues/1131/engine) 的测试文档和试验字体集：把这些文件和六个字体放进一个目录，再复制一份并把其中的 `YinshuiSong-Regular.ttf` 换成带 Chlorophytum 指令的版本，然后执行 `scripts/engines.sh <目录 1> <目录 2>`。

---

# Attempts at hinting Yinshui Song and Yinshui Hei

This directory holds the figures, scripts, test pages and results used in [#1](https://github.com/CTeX-org/yinshui/issues/1).

## Environment

- Yinshui 0.130; the Simplified Chinese OTFs (full glyph set) of Source Han Serif 2.003 and Source Han Sans 2.005.
- TeX Live 2026: XeTeX 0.999998, LuaHBTeX 1.24.0, pdfTeX 1.40.29.
- Rendering: Poppler 26.11.0, MuPDF 1.28.6 (PyMuPDF 2.2), PDFium 159.0.8149.0 (pypdfium2 5.15.2), Ghostscript 10.08.0, Chromium 156.0.8078.114, Firefox ESR 153.8.0. Poppler and Ghostscript are linked against FreeType 2.15.0.
- FreeType called directly: 2.15.0 and 2.13.2 (the version bundled with freetype-py).
- Tools: Chlorophytum 0.50 (Node.js 22.23.5, versions in `chlorophytum/package-lock.json`), ttfautohint 1.8.4, FontForge 20230101, fontTools 4.69.1.
- ttfautohint, FontForge and the two browsers run in Docker containers, see `docker/`.

## Test fonts

This branch holds no font files. `scripts/fonts.sh` makes the test fonts below from Yinshui 0.130 and the Source Han OTFs. Each is a subset of about 4000 glyphs (ASCII, Chinese punctuation, the level 1 hanzi of GB 2312 and a few rare characters). Those starting with `Song-` are made from Song, those starting with `Hei-` from Hei.

| File | Content |
|---|---|
| `*-none.ttf` | subset of Yinshui 0.130, no hinting |
| `*-chl.ttf` | instructions added with Chlorophytum |
| `*-chlnf.ttf` | the same, with the `OVERLAP_SIMPLE` flag that Chlorophytum sets on every glyph cleared again: instructions only |
| `*-tta.ttf` | instructions added with ttfautohint, default options |
| `*-ffi.ttf` | the Source Han OTF converted to TrueType by FontForge, with instructions generated from the CFF stem hints; the font is renamed |
| `*-gasp.ttf` | no glyph instructions, only a `gasp` table and a 7-byte `prep` added |
| `*-cff.otf` | subset of the Source Han OTF, CFF hints kept |
| `*-cff0.otf` | subset of the Source Han OTF, CFF hints removed; the font is renamed |

Two runs of Chlorophytum do not produce exactly the same instruction bytes; the bitmaps they render are the same (compared for 1500 hanzi at 4 sizes).

## Files

| File | Content |
|---|---|
| `hinting-renderers.png`, `hinting-renderers.svg` | share of dark pixels for each test font in each renderer |
| `hinting-poppler.png`, `hinting-pdfium.png`, `hinting-ghostscript.png`, `hinting-firefox.png` | the first line of 10pt on the test page, rendered at 96 dpi and enlarged four times |
| `hinting-poppler-on.png` | the same, with the "text hinting" option of Poppler switched on |
| `hinting-freetype.png` | rendered directly with FreeType at 13 ppem, without a PDF |
| `test.tex` | the test page: one paragraph set from 6pt to 14pt |
| `pdf/` | the test page set with each test font under XeLaTeX and LuaLaTeX, ready to be opened in other viewers |
| `results/pixels.txt` | comparison for seven ways of rendering at two resolutions: share of pixels that differ from the reference, share of dark pixels, relative amount of ink |
| `results/browsers.txt` | the same comparison for the screenshots of Chromium and Firefox |
| `results/freetype-2.15.txt`, `results/freetype-2.13.txt` | share of dark pixels in each hinting mode of FreeType |
| `results/embedded.txt` | the hinting data that the fonts embedded in the PDFs of the test page still carry |
| `results/test-fonts.txt`, `results/full-fonts.txt` | hinting data in the test fonts and in the complete fonts; sizes of the complete fonts |
| `results/engines.txt` | compilation time and PDF size under five ways of compiling, before and after replacing Song Regular with its instructed version |
| `chlorophytum/` | configuration and dependency versions for Chlorophytum. `hani.json` is taken from `hcfg/Regular.json` of Sarasa Gothic (be5invis/Sarasa-Gothic, commit 7e4d1074d586), keeping only the part that handles hanzi and dropping the stem width parameter meant for a sans-serif |
| `docker/` | definitions of the two container images |
| `scripts/` | see the next section |

The columns of `results/pixels.txt` are explained at the top of `scripts/render.py`. The share of dark pixels is the part of the inked pixels that is darker than 75% grey: a stroke that sits exactly on the pixel grid is rendered as dark pixels, one that straddles two rows or columns of pixels as two rows of grey ones.

## Reproducing

Needed: Python 3 with fontTools, PyMuPDF, pypdfium2, freetype-py, numpy and Pillow; TeX Live, Poppler (with poppler-cpp), Ghostscript, ImageMagick, `rsvg-convert` and Docker. Run in this directory:

```sh
docker build -t yinshui-hinting -f docker/tools.Dockerfile docker
docker build -t yinshui-browser -f docker/browsers.Dockerfile docker

# Test fonts, written to work/fonts/. Chlorophytum needs about 45 minutes of processor time for each subset
sh scripts/fonts.sh <directory with Yinshui 0.130> <directory with the Source Han OTFs>

cd work
../scripts/typeset.sh                                # test pages, written to work/pdf/
g++ -std=c++20 -o poppler-hinting ../scripts/poppler_hinting.cpp $(pkg-config --cflags --libs poppler-cpp)
python3 ../scripts/render.py > ../results/pixels.txt
docker run --rm --shm-size=1g -v "$PWD":/w -v "$PWD/../scripts":/s:ro yinshui-browser \
  /s/browsers.sh none chl tta ffi cff cff0
python3 ../scripts/browsers.py > ../results/browsers.txt
python3 ../scripts/ft_modes.py --save png fonts/Song-*.ttf fonts/Song-*.otf fonts/Hei-*.ttf fonts/Hei-*.otf \
  > ../results/freetype-2.15.txt
python3 ../scripts/embedded.py pdf/*-Song-*.pdf > ../results/embedded.txt
python3 ../scripts/tables.py fonts/* > ../results/test-fonts.txt

# Figures
python3 ../scripts/figures.py <YinshuiHei-Regular.ttf> ..
python3 ../scripts/charts.py ../results ..
rsvg-convert -z 2 -o ../hinting-renderers.png ../hinting-renderers.svg
```

The numbers for the complete fonts were obtained like this:

```sh
# ttfautohint: 21 seconds for Song Regular, 14 seconds for Hei Regular
ttfautohint -n YinshuiSong-Regular.ttf YinshuiSong-Regular-tta.ttf

# Chlorophytum: about 35 minutes with 40 processes for Song Regular, about 22 core hours
node node_modules/@chlorophytum/cli/bin/_startup hint -c hani.json -h cache.gz --jobs 40 \
  YinshuiSong-Regular.ttf Song-Regular.hint.gz
node node_modules/@chlorophytum/cli/bin/_startup instruct -c hani.json \
  YinshuiSong-Regular.ttf Song-Regular.hint.gz YinshuiSong-Regular-chl.ttf
```

`results/engines.txt` uses the test document and the experimental fontset in [`issues/1131/engine/` on the gh-assets branch of ctex-kit](https://github.com/CTeX-org/ctex-kit/tree/gh-assets/issues/1131/engine): put those files and the six fonts into one directory, make a copy of it in which `YinshuiSong-Regular.ttf` is replaced by the version with the Chlorophytum instructions, then run `scripts/engines.sh <directory 1> <directory 2>`.
