# 饮水全楷部件笔画对照

对应 [issue #4](https://github.com/CTeX-org/yinshui/issues/4)。[对照图](issue-4.png)每组上行为 [PR #3 合并版](https://github.com/CTeX-org/yinshui/tree/bb0804914f08843ab2e9716a2670a7f8afefd9d6)，下行为[本次修订](https://github.com/CTeX-org/yinshui/tree/cefbbe054251e6227015211bee22aaaf4f052998)。图中列出两版正式 TTF 逐字比对后轮廓不同的全部 30 字。两行使用相同字号和基线设置，不单独缩放字形。另复核了「碌、逯、拐、厩、丽、敖、全、壳」，这 8 字未改。

[第一组六字对照](six.png)只比较 [PR #5 初稿](https://github.com/CTeX-org/yinshui/tree/d197c870c1ebb7c5964ddce598c6e2055116232f)和本次修正。上行为初稿，下行为修正后的「齄、虞、鄹、聚、珊、跚」。其余 24 字的轮廓不变。

## 复核方法

在两份代码中分别按 `requirements.txt` 安装依赖，运行 `python build.py`，用生成的 `dist/YinshuiQuanKai-Regular.ttf` 比对成品。图中按从左到右、从上到下的顺序分组：

1. 齄虞鄹聚珊跚
2. 述沭怵秫襁糨
3. 芮衲枘蚋氯致
4. 嗷鏊螯獒聱熬
5. 傲遨栓拴荃筌

[笔宽数据](widths.tsv)测的是 `regional` 阶段，排除整字校准和混排缩放的影响。运行 `python quankai/build.py --stage regional --out tmp/regional` 生成两版地区修订字体，与原始 TW-Kai 11512.1 比较。单位为底本字体单位（每 em 1024 单位）。

- `cut` 指固定坐标轴。`y` 表示水平切过竖画或撇画，`x` 表示垂直切过横画。沿 `first` 到 `last` 逐单位取样，用 `lower` 和 `upper` 限定查找笔画的范围，取对应笔画截面宽度的中位数。
- 「虞」在口框平移后三版共有的顶横直段取样，避开转角。「鄹」量撇捺交点上方的中竖，排除旁边的短撇。「襁」也只取三版均无交叉的区间。这三个字的取样范围比最初调查有所调整，应在同一行横向比较。
- `TW-Kai`、`PR3`、`current` 分别为底本、合并版、本次修订。自动测试用较少的截面检查笔宽，详见[全楷指南](https://github.com/CTeX-org/yinshui/blob/cefbbe054251e6227015211bee22aaaf4f052998/llmdoc/guides/quankai.md)。
