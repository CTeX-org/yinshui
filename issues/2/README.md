# 楷体、仿宋的粗体：代码里的伪粗体与合成粗体的字体文件

本目录是 [#2](https://github.com/CTeX-org/yinshui/issues/2) 用到的图、脚本、测试文档、测试页和结果。

## 环境

- 饮水字体 0.130；霞鹜文楷 GB 轻便版 1.530 的 Medium（只用作参照）。
- TeX Live 2026：XeTeX 0.999998，LuaHBTeX 1.24.0，pdfTeX 1.40.29，dvipdfmx 20260317；ctex 2.6.5，xeCJK 2026-08-21。
- 渲染：Poppler 26.11.0，MuPDF 1.28.6，PDFium 159.0.8149.0，Ghostscript 10.08.0，Chromium 156.0.8078.114，Firefox ESR 153.8.0。
- 工具：FontForge 20230101（在 [`issues/1/docker/tools.Dockerfile`](../1/docker/tools.Dockerfile) 定义的容器里），fontTools 4.69.1，skia-pathops，FreeType 2.13.2（freetype-py 自带）。

## 三种做法

测试文档 `tex/bold.tex` 用 `\MODE` 选择做法：

| 取值 | 含义 |
|---|---|
| `now` | 现状：试验字体集 `fontset=yinshui` 没有给楷体、仿宋配粗体 |
| `code` | 代码里的伪粗体：xeCJK 的 `AutoFakeBold`，luatexja-fontspec 的 `AutoFakeBold=4`。只有 XeLaTeX 和 LuaLaTeX 有 |
| `file` | 合成粗体的字体文件 `YinshuiWenKai-Bold.ttf`、`YinshuiZhuqueFang-Bold.ttf` |

本分支不存放字体文件，两个合成粗体用 `scripts/make_bold.sh`（FontForge 路线）或 `scripts/pathops_bold.py`（Skia 路线）生成。

## 文件

| 文件 | 内容 |
|---|---|
| `bold-engines.png` | 五种编译方式下的粗楷体和粗仿宋，600 dpi |
| `bold-screen.png`、`bold-browsers.png` | XeLaTeX 排出的粗楷体在 96 dpi 下的渲染，放大三倍：四个 PDF 渲染库和两个浏览器 |
| `bold-print.png` | 同一行在 600 dpi 下 |
| `bold-weights-kai.png`、`bold-weights-fang.png` | 不同加粗量的轻重，与上游设计的 Medium、饮水宋体 Bold 对照 |
| `bold-shapes.png` | 圆笔描边的形状与 FontForge 的结果逐字叠放 |
| `bold-defects.png`、`bold-defects-page.png` | FontForge 路线的三类缺陷，以及尖刺在页面上的样子 |
| `bold-defects-skia.png` | Skia 路线的缺陷 |
| `tex/` | 测试文档：`bold.tex` 和它读入的正文 `body-*.tex`；`dvipdfmx-b.tex` 是 dvipdfmx 伪粗体选项的小测试 |
| `pdf/` | 排出的测试页，文件名是 `<正文>-<编译方式>-<做法>.pdf`，可以直接拿到别的阅读器里看 |
| `results/pixels.txt` | 五种渲染方式、三种分辨率下 `code` 与 `file` 的像素差异，以及各做法相对常规体的墨量 |
| `results/browsers.txt` | Chromium 和 Firefox 截屏的同类比较 |
| `results/weights.txt` | 各粗体相对常规体的墨量（GB 2312 一级汉字） |
| `results/streams.txt`、`results/engines.txt`、`results/extract.txt` | 每份 PDF 的页面内容流开头、嵌入的字体和文件大小、文字能否完整复制 |
| `results/defects-*.txt`、`results/both-routes.txt` | 两条合成路线逐字形与圆笔描边比较的结果 |
| `results/spikes.txt`、`results/measure.txt` | FontForge 路线里带尖刺的字形；XeLaTeX 和 LuaLaTeX 测得的这些字的高度和深度 |
| `results/fontforge-run.txt`、`results/skia-run.txt`、`results/full-fonts.txt` | 生成完整字体的耗时和报告、文件体积和点数 |
| `results/dvipdfmx-b.txt` | dvipdfmx 伪粗体选项在两个字号下的效果 |
| `scripts/` | 见下一节 |

`results/defects-*.txt` 的口径：把常规体的字形在 300 ppem 下栅格化，再用直径 40 个单位的圆盘膨胀，得到圆笔描边的形状，也就是伪粗体画出来的形状；合成粗体的字形同样栅格化后与它比较。“missing”是圆笔描边有而合成粗体没有的像素，“extra”相反，都以圆笔描边形状的面积为分母。

## 复现

需要 Python 3 和 fontTools、skia-pathops、freetype-py、PyMuPDF、pypdfium2、numpy、scipy、Pillow，以及 TeX Live、Poppler、Ghostscript、Docker。先按 [`issues/1/README.md`](../1/README.md) 构建 `yinshui-hinting` 和 `yinshui-browser` 两个镜像。在本目录下执行：

```sh
Y=<饮水 0.130 所在目录>

# 合成粗体。FontForge 路线：文楷约 10 分钟，朱雀仿宋约 17 分钟，各用一个进程
mkdir -p bold
sh scripts/make_bold.sh $Y/YinshuiWenKai-Regular.ttf bold/YinshuiWenKai-Bold.ttf 40
sh scripts/make_bold.sh $Y/YinshuiZhuqueFang-Regular.ttf bold/YinshuiZhuqueFang-Bold.ttf 40
# Skia 路线：各一两分钟
mkdir -p skia
python3 scripts/pathops_bold.py $Y/YinshuiWenKai-Regular.ttf skia/YinshuiWenKai-Bold.ttf 40
python3 scripts/pathops_bold.py $Y/YinshuiZhuqueFang-Regular.ttf skia/YinshuiZhuqueFang-Bold.ttf 40

# 逐字形检查
python3 scripts/defects.py $Y/YinshuiWenKai-Regular.ttf bold/YinshuiWenKai-Bold.ttf 40 --ppem 300 --limit 4
python3 scripts/spikes.py $Y/YinshuiWenKai-Regular.ttf bold/YinshuiWenKai-Bold.ttf 100 --list 200

# 测试页，写到 work/pdf/；试验字体集取自 ctex-kit 的 gh-assets 分支
sh scripts/test_pages.sh $Y bold
cd work
python3 ../scripts/render.py 96 144 600 > ../results/pixels.txt
docker run --rm --shm-size=1g -v "$PWD":/w -v "$PWD/../scripts":/s:ro yinshui-browser \
  /s/browsers.sh text-xelatex-now text-xelatex-code text-xelatex-file
python3 ../scripts/browsers.py > ../results/browsers.txt
python3 ../scripts/streams.py pdf/line-*.pdf > ../results/streams.txt
python3 ../scripts/extract.py pdf/line-*.pdf > ../results/extract.txt
python3 ../scripts/figures.py $Y/YinshuiHei-Regular.ttf ..
```

其余的图由 `scripts/outlines.py`（轻重对照）、`scripts/glyphs.py` 和 `scripts/stack.py`（逐字叠放）、`scripts/defect_figure.py`（缺陷）生成，用法写在各脚本开头。`scripts/medium.py` 把饮水文楷的上移和放大套用到上游的 Medium 字重上，得到参照字体；`scripts/subset.py` 切出约 4000 字形的子集，用来试不同的加粗量。
