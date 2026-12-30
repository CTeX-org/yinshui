# 饮水全楷校样（PR #3）

[PR #3](https://github.com/CTeX-org/yinshui/pull/3) 的校样，使用[本次构建代码](https://github.com/CTeX-org/yinshui/tree/e567b09646fc5047a33605893d8379a66fda42d7/quankai)。只包含实排对照和复现说明，不提供字体安装包。

- [三阶段对照 PDF](comparison.pdf)：[地区笔形](stage-1.png)、[内部校准](stage-2.png)、[与其他字体混排](stage-3.png)。第二页逐组比较「骨」「苦」与其余五个字。第三页首尾字体不变，中间使用整体调整前后的全楷。第四页是[逐字复核选例](stage-4.png)。
- [三列逐字校样 PDF](all.pdf)：首页有词句和正文，后九页列出 820 个地区修订字，左为全字库楷书，中为饮水全楷的混排版，右为饮水宋体。
- [候选和反查校样](review.pdf)：25 页，无封面。按[审查表](https://github.com/CTeX-org/yinshui/blob/e567b09646fc5047a33605893d8379a66fda42d7/quankai/review.tsv)顺序列出 2,323 个候选及「黄」「莹」。表末三列对应页、行、每栏内的位置，均从 1 开始。每栏每行六字。比如「髓」在第 10 页第 1 行第 6 字。
- [本轮 145 字逐字对照](changed-28dab0a.png)：上行为前一版，下行为本轮修正。每组按部件或保留笔形的原因排列。

## 复现

切换到上述代码版本，按照[全楷指南](https://github.com/CTeX-org/yinshui/blob/e567b09646fc5047a33605893d8379a66fda42d7/llmdoc/guides/quankai.md)构建七个字体，复制正式全楷到 `tmp/quankai/`，再准备 `regional` 和 `balanced` 两个阶段。在代码工作树根目录执行：

```sh
python3 quankai/proof.py
xelatex -no-shell-escape -halt-on-error -output-directory=tmp/quankai quankai/comparison.tex
pdftoppm -r 145 -png tmp/quankai/comparison.pdf tmp/quankai/stage
```

四张 `stage-*.png` 是 PDF 原页渲染，没有单独缩放对照中的字体。测量方法见 `quankai/metrics.py`，以每 em 1000 单位表示。用于比较的正式饮水字体为 0.160。

### 本轮逐字对照

分别从[前一版](https://github.com/CTeX-org/yinshui/tree/28dab0ace92aae1264a3f5394fedb7c4cf763084)和本轮提交构建正式字体，将两版 `YinshuiQuanKai-Regular.ttf` 分别存为 `old.ttf`、`new.ttf`。用本轮 `YinshuiSong-Regular.ttf` 排标题和说明。安装 fontTools 和 Pillow 后执行：

```sh
python3 compare.py old.ttf new.ttf YinshuiSong-Regular.ttf changed-28dab0a.png
```

脚本逐码位比较轮廓坐标、轮廓终点和曲线标记，不把仅由版本号或表记录变化造成的差别计入。两版用同样的字号和基线排印，不单独缩放部件。
