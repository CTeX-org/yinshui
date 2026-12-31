# 饮水全楷逐字校样

比较 [PR #5 合并后的版本](https://github.com/CTeX-org/yinshui/commit/c93a912e95a5ac095005c40bdf30a8bb48042e9c)与[本轮修订版](https://github.com/CTeX-org/yinshui/commit/e049d52e231014b2ec4105b118c21f08f9920fe1)。范围是全楷已经做过地区字形修订的 820 个汉字，不包括仅做全局字面调整的字。两版成品的 39,214 个字形中，104 个轮廓有变化，其余 39,110 个 `glyf` 记录相同。

## 怎么看

- [局部放大](detail.png)：对照地区修订版的同一位置。看「稍」「膳」月部左竖的接缝、「亮」几部横画两端的粗细，以及「瘩」「囹」「雯」相邻笔画间的空白。
- [整字一](changes-1.png)、[整字二](changes-2.png)、[整字三](changes-3.png)：共 104 字。采用同字号、同基线的正式成品，每组上行为修订前，下行为修订后。
- [全部校样](all.pdf)：第 1 页是正文和选例。第 2 至 10 页每行三栏，依次为全字库楷书、本轮成品、饮水宋体。每栏顺序相同，宋体只供核对结构。
- [复核清单](proof.tsv)：列出全部 820 字、码位、本轮修笔或保留、在 `all.pdf` 中的页行列，以及[逐字审查依据](https://github.com/CTeX-org/yinshui/blob/e049d52e231014b2ec4105b118c21f08f9920fe1/quankai/review.tsv)。页码含封面；行、列在每页的单栏内从 1 开始。这里的「保留」指与 PR #5 合并版相比没有改笔，不表示恢复底本。源码审查表的页行列对应另一份 `review.pdf`，不能混用。

## 复现

在上述两个提交的独立工作树中，按[指南](https://github.com/CTeX-org/yinshui/blob/e049d52e231014b2ec4105b118c21f08f9920fe1/llmdoc/guides/quankai.md)分别运行 `python build.py` 和 `python quankai/build.py --stage regional --out tmp/regional`。在修订版里按指南复制字体并运行 `python quankai/proof.py`，得到 `tmp/quankai/all.pdf`。

保留本目录中的 `compare.py` 和 `order.txt`。下例从本目录运行，`old`、`new` 分别是两棵工作树的路径，`order.txt` 按 `all.pdf` 逐字页顺序每行列出六字。制图用 fontTools 4.69.1 和 Pillow 13.0.0，字体构建不需要 Pillow。

```sh
python -I compare.py \
  "$old/dist/YinshuiQuanKai-Regular.ttf" "$new/dist/YinshuiQuanKai-Regular.ttf" \
  "$old/tmp/regional/YinshuiQuanKai-Regular.ttf" "$new/tmp/regional/YinshuiQuanKai-Regular.ttf" \
  "$new/dist/YinshuiSong-Regular.ttf" "$new/quankai/review.tsv" proof
```

脚本先比对新旧两版的字形顺序、码位映射和逐字形的 `glyf` 记录，确认两阶段的差异都恰好是图中所列的 104 字，再生成四张 PNG 和复核清单。运行时不要传 `-O`，以免关闭断言。

两版正式全楷的 SHA-256：

- 修订前：`ef6077e194093b1820db9dc1e16a1c6cafc7003fafd7f097f705517fb6f1df80`
- 修订后：`ab67fe505084ed06302261919f1a1e6a42867c28dedfbc0b7c4e71ea7633a4ec`
