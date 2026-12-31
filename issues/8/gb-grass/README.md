# GB 2312 内的九个草字头

[议题 #8](https://github.com/CTeX-org/yinshui/issues/8) 第一项的修订对照，对应 [PR #9](https://github.com/CTeX-org/yinshui/pull/9)。「唠、潆、芜、苁、茎、荆、获、蒌、薮」的草字头由左右两段改为一横贯通。「荆」左下的「幵」改为「开」，「茎」下部的「圣」改为「经」的右旁。其余部件不变。

- [对照图](grass.png)：每格是同一个字的两版正式全楷，**左为修改前，右为修改后**，字号和基线相同。
- [逐字索引](changes.tsv)：修改依据，以及在对照图和三列校样中的位置。图片行列按字对计，PDF 页码包括封面，行列在单栏内从 1 开始。
- [三列校样](all.pdf)：第 1 页为选例与正文，第 2 至 13 页列出全部 1,112 个地区修订字形，左、中、右分别为底本、饮水全楷和饮水宋体。这九字在第 5 页第 14、15 行。

## 复现

修改前取 [#7 合并版 `39c0664`](https://github.com/CTeX-org/yinshui/commit/39c0664c7ce8905f03bb2ccbdbf9e57acb9de3c8)，修改后取 [`630b0d3`](https://github.com/CTeX-org/yinshui/commit/630b0d332828ee54361210a35d5060b796b88a85)。在两个提交的独立工作树中分别运行 `python build.py`，再在本目录运行以下命令，`base`、`new` 指向这两个工作树。制图使用 fontTools 4.69.1 和 Pillow 13.0.0。

```sh
python -I compare.py "$base/dist/YinshuiQuanKai-Regular.ttf" \
  "$new/dist/YinshuiQuanKai-Regular.ttf" "$new/dist/YinshuiSong-Regular.ttf" proof
```

脚本先核对两版字体的码位、字形顺序和全部 `glyf` 记录，确认变化的恰好是索引里的九字；不要传 `-O` 关闭断言。三列校样按[全楷指南](https://github.com/CTeX-org/yinshui/blob/630b0d332828ee54361210a35d5060b796b88a85/llmdoc/guides/quankai.md)运行 `python quankai/proof.py` 得到。

正式全楷的 SHA-256：

- 修改前：`e0da2fd77e91fa5f6d17d74d45eaffe558f71a60139fb46ed0d3b6dde9652305`
- 修改后：`808a6f5eb02bc6c202fce50f4c115067a32d632c3b1680aab62f06aeb8a25572`
