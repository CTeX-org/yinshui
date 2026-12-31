# 饮水全楷部件对照

每个格子是同一码位的两版正式全楷，**左为修改前，右为修改后**。两边同字号、同基线，不按单个字的边界另行对齐。

## 本次补修的 65 字

从 [PR 初稿](https://github.com/CTeX-org/yinshui/commit/bfd444c0076c95a3d734b1ca2047e2acbf24aed5)到[补修版](https://github.com/CTeX-org/yinshui/commit/0c6b5658dfce3764bf06c017a74cb35f5596acba)，只看这次改变的 65 个汉字。见[补修索引](follow-up.tsv)。

- [微部、草头、月部及其他笔画](details.png)：23 字，含「薇、嗟、魃、霻、龗」。
- [雨部点距](drops.png)：17 字，含同时调整月部的「䨭」。
- [内字旁](inside.png)：25 字，含「肭」及同时调整草头的「㨅、焫、蒳、蜹」。

## PR #7 全部改动

从 [PR #6 合并版](https://github.com/CTeX-org/yinshui/commit/bb0c9f18e94d49ae8b3d87d81600b9e4ece093cb)到[补修版](https://github.com/CTeX-org/yinshui/commit/0c6b5658dfce3764bf06c017a74cb35f5596acba)，共 378 个字形。见[完整差异索引](changes.tsv)。

- [黄部](yellow.png)、[丰、耒、呈、望、内、母](strokes.png)、[微、内、嗟、魃等](more.png)。
- [GB 2312 中的雨部字](rain.png)。其余雨部字形及两个部首符号：[一](rain-1.png)、[二](rain-2.png)、[三](rain-3.png)、[四](rain-4.png)、[五](rain-5.png)、[六](rain-6.png)、[七](rain-7.png)。

[全量三列校样](all.pdf)第 1 页为选例与正文，第 2 至 13 页列出全部 1,103 个地区修订字形，左、中、右分别为底本、饮水全楷和饮水宋体。两份索引的图片行列均按字对计，PDF 页码包括封面，行列在单栏内从 1 开始。源码 `review.tsv` 的页行列对应另一份 `review.pdf`。

## 复现

在上述三个提交的独立工作树中分别运行 `python build.py`。在补修版中按[全楷指南](https://github.com/CTeX-org/yinshui/blob/0c6b5658dfce3764bf06c017a74cb35f5596acba/llmdoc/guides/quankai.md)复制字体并运行 `python quankai/proof.py`，得到 `tmp/quankai/all.pdf`。

在本目录运行以下命令，`base`、`first`、`new` 分别指向 PR #6 合并版、PR #7 初稿和补修版的工作树。制图使用 fontTools 4.69.1 和 Pillow 13.0.0，构建字体不依赖 Pillow。脚本先校验两版字体的码位、字形顺序和全部 `glyf` 记录的差异集合；不要传 `-O` 关闭断言。

```sh
python -I compare.py "$first/dist/YinshuiQuanKai-Regular.ttf" \
  "$new/dist/YinshuiQuanKai-Regular.ttf" "$new/dist/YinshuiSong-Regular.ttf" proof --index follow-up.tsv
python -I compare.py "$base/dist/YinshuiQuanKai-Regular.ttf" \
  "$new/dist/YinshuiQuanKai-Regular.ttf" "$new/dist/YinshuiSong-Regular.ttf" proof
```

正式全楷的 SHA-256：

- PR #6 合并版：`ab67fe505084ed06302261919f1a1e6a42867c28dedfbc0b7c4e71ea7633a4ec`
- PR #7 初稿：`363ce9f163fb6516d551e90b4d67ffc764dee6dd539149bd861343e7a3a5fb29`
- PR #7 补修版：`e0da2fd77e91fa5f6d17d74d45eaffe558f71a60139fb46ed0d3b6dde9652305`
