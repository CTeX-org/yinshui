# 饮水全楷部件对照

比较 [PR #6 合并版](https://github.com/CTeX-org/yinshui/commit/bb0c9f18e94d49ae8b3d87d81600b9e4ece093cb)和[本次修订版](https://github.com/CTeX-org/yinshui/commit/bfd444c0076c95a3d734b1ca2047e2acbf24aed5)。每组上行为修订前，下行为修订后。两行都用 `dist/` 中的正式全楷，同字号、同基线，不按单字外框二次对齐。

- [黄部](yellow.png)：看两横之间的空白及由部中竖。独体「黄」保留原来的上部，供合体字参照。
- [丰、耒、呈、望、内、母](strokes.png)：看首横、口与王的距离、右上月部、撇穿横的位置和母部两点。
- [雨部 53 字](rain.png)：GB 2312 范围内的「雨」及含雨部的字。
- 其余 243 个雨部字形：[一](rain-1.png)、[二](rain-2.png)、[三](rain-3.png)、[四](rain-4.png)。含两个部首符号 U+2ED7、U+2FAC。
- [本次 342 字形索引](changes.tsv)：码位、所在图片、组、列及在 `all.pdf` 中的页行列。每组为上下两行，按从左到右的次序编号。
- [全量三列校样](all.pdf)：第 1 页为选例及正文，第 2 至 13 页依次列出全部 1,071 个地区修订字形。各页左、中、右分别是底本、本次成品和饮水宋体。索引页码含封面，行列在单栏中从 1 开始。源码的 `review.tsv` 另对应 `review.pdf`，二者的页行列不同。

## 复现

在上述两次提交的独立工作树中分别运行 `python build.py`。按[全楷指南](https://github.com/CTeX-org/yinshui/blob/bfd444c0076c95a3d734b1ca2047e2acbf24aed5/llmdoc/guides/quankai.md)复制新成品和参照字体，再在新工作树运行 `python quankai/proof.py`，即可生成 `tmp/quankai/all.pdf`。

下例在本目录运行，`old`、`new` 分别指向两个工作树。制图使用 fontTools 4.69.1 和 Pillow 13.0.0，正式字体构建不依赖 Pillow。请保留 `changes.tsv` 和 `compare.py` 在同一目录，不要用 `-O` 关闭断言。

```sh
python -I compare.py \
  "$old/dist/YinshuiQuanKai-Regular.ttf" \
  "$new/dist/YinshuiQuanKai-Regular.ttf" \
  "$new/dist/YinshuiSong-Regular.ttf" proof
```

脚本比较新旧两版全部 39,214 个 `glyf` 记录，确认变化范围与清单一致，再按索引顺序生成七张对照图。全楷 TTF 的 SHA-256 如下：

- 修订前：`ab67fe505084ed06302261919f1a1e6a42867c28dedfbc0b7c4e71ea7633a4ec`
- 修订后：`363ce9f163fb6516d551e90b4d67ffc764dee6dd539149bd861343e7a3a5fb29`
