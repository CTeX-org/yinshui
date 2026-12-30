# 饮水全楷校样（PR #3）

[PR #3](https://github.com/CTeX-org/yinshui/pull/3) 的校样，使用[本次构建代码](https://github.com/CTeX-org/yinshui/tree/16a0b2b7462f2d005554b795224936b2d8adc9f0/quankai)。只包含实排对照和复现说明，不提供字体安装包。

- [三阶段对照 PDF](comparison.pdf)：[地区笔形](stage-1.png)、[内部校准](stage-2.png)、[与其他字体混排](stage-3.png)。第二页逐组比较「骨」「苦」与其余五个字。第三页首尾字体不变，中间使用整体调整前后的全楷。
- [三列逐字校样 PDF](all.pdf)：首页有词句和正文，后八页列出 716 个地区修订字，左为全字库楷书，中为饮水全楷的混排版，右为饮水宋体。

## 复现

切换到上述代码版本，按照[全楷实验指南](https://github.com/CTeX-org/yinshui/blob/16a0b2b7462f2d005554b795224936b2d8adc9f0/llmdoc/guides/quankai.md)准备底本和四款常规字重，构建 `regional`、`balanced`、`mixed` 三个阶段的字体。在代码工作树根目录执行：

```sh
python3 quankai/proof.py
xelatex -no-shell-escape -halt-on-error -output-directory=tmp/quankai quankai/comparison.tex
pdftoppm -r 145 -png tmp/quankai/comparison.pdf tmp/quankai/stage
```

图片是 PDF 原页渲染，没有单独缩放对照中的字体。测量方法见 `quankai/metrics.py`，以每 em 1000 单位表示。用于比较的正式饮水字体为 0.150。
