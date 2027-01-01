# GB 2312 内其他部件的修订

[议题 #8](https://github.com/CTeX-org/yinshui/issues/8) 第二项的修订对照，对应 [PR #10](https://github.com/CTeX-org/yinshui/pull/10)。GB 2312 的 6,763 字逐一与大陆楷体放大对照后，共修订 529 字：374 字此前没有修订过，155 字以前改过，这次再改其他部件，或把原来的改法重做一遍。

## 这次修改的 529 字

图中每格是同一个字的两版正式全楷，**左为修改前，右为修改后**，字号和基线相同。

- [选例](overview.png)：58 个字，格子下方写明改了哪里。
- 全部 529 字按部件分为七张图：
  - [第一张](sheet-1.png)：穴头、罙、罕、冏、夋、夌、坴、畟、詹、夊
  - [第二张](sheet-2.png)：匸、亡、曷、甚
  - [第三张](sheet-3.png)：彐、丑、祭、延、寺、廷、淫、麻
  - [第四张](sheet-4.png)：禹、禺、离、禽、曼、最、鬼、象、鼠、充、流、育、撤
  - [第五张](sheet-5.png)：善、凡、邦、梁、丸、甄、蚩、吕和其他单字
  - [第六张](sheet-6.png)：差、户、非，以及「肤、脱、腽」的月部
  - [第七张](sheet-7.png)：字底的月
- [逐字索引](changes.tsv)：按字或码位查所在的图片和行列，行列从 1 开始。每字只归入一组，「本字全部修订」一列写明它相对底本的全部改动，包括以前几轮的。

## 审阅后调整的 94 字

[PR #10 的首版](https://github.com/CTeX-org/yinshui/commit/442a4c8a0aa367966e9ca9eaa6dc7194ddeabefb)经维护者逐字看过后，又调整了 94 字，都在上面的 529 字之内。每格**左为首版，右为调整后**。

- [第一张](adjust-1.png)：穴、罙、夋、畟、詹的撇和点，亡、甚的竖折，望，彐
- [第二张](adjust-2.png)：祭、然、炙的两点，廷作部件时的中横，麻、潸的林，非的左竖
- [逐字索引](adjust.tsv)：格式同上。「说明」一列写明个别字的额外改动。

## 全部 1,486 个修订字形

包括以前几轮的修订，共 1,484 个汉字和两个部首符号。每格**左为底本，右为修订后**。右侧取地区修订阶段的字形，与底本比例相同，只看笔画差异；正式字体还会把汉字略微放大、上移。

- 按部件分为 13 张图，部件名后是字数：
  - [第 1 张](full-01.png)：雨 126
  - [第 2 张](full-02.png)：雨 126
  - [第 3 张](full-03.png)：雨 38；草字头 84
  - [第 4 张](full-04.png)：草字头 126
  - [第 5 张](full-05.png)：草字头 126
  - [第 6 张](full-06.png)：草字头 3；月 120
  - [第 7 张](full-07.png)：月 69；月在字底 42
  - [第 8 张](full-08.png)：户 32；穴头、罙、罕 35；冏、夋、夌、坴、畟、詹 32；夊 12
  - [第 9 张](full-09.png)：今、令、食、氐 50；内 27；禹、禺、离、禽 22
  - [第 10 张](full-10.png)：角 19；非 17；匸、亡、曷、甚 47；耒、丰、邦 25
  - [第 11 张](full-11.png)：反、舌、壬 21；匀、次 13；几字底、微 21；鬼、象、羊部 29；麻 12；祭、然、炙 10
  - [第 12 张](full-12.png)：寺、延、廷 22；充、流、育、撤 10；彐、丑 16；曼、最 9；叟 9；鼠 9；敖 10；呈 7
  - [第 13 张](full-13.png)：黄 8；敢、奥、犮、术、凡、全、母、强 36；其他单字 66
- [逐字索引](full.tsv)：查法与上面的索引相同。每字只归入一组，兼有几处改动的字，见「本字全部修订」一列。
- [三列校样](all.pdf)：第 1 页为选例与正文，第 2 至 17 页列出同一批字，左、中、右分别为底本、正式的饮水全楷和饮水宋体。

## 判定依据

把底本与 FandolKai、文楷 GB、Noto Serif 的大陆和台湾字形并排放大。三款大陆字形一致，而底本与台湾字形相同的，按大陆写法修订。底本与大陆楷体结构相同，只有角度、粗细、出锋不同的，保留原样。「七」和虍内「七」的钩、「州、洲、酬」的左点、「炭、碳、羰」的灰字头，经维护者决定，也保留底本写法。这几款字体只用来核对结构，修订后的轮廓取自底本或自行绘制。

## 复现

修改前取 [#9 合并版 `d78268b`](https://github.com/CTeX-org/yinshui/commit/d78268b4799778a004e9f31807b6124ead84cd57)，首版取 [`442a4c8`](https://github.com/CTeX-org/yinshui/commit/442a4c8a0aa367966e9ca9eaa6dc7194ddeabefb)，修改后取 [`aa82fbe`](https://github.com/CTeX-org/yinshui/commit/aa82fbe742c07081877587a83768775d11bfd95b)。在三个提交的独立工作树中分别运行 `python build.py`，以下 `base`、`first`、`new` 依次指向这三个工作树。对照底本的那组图还需要在 `new` 中构建地区修订阶段。制图使用 fontTools 4.69.1 和 Pillow 13.0.0。

```sh
(cd "$new" && python quankai/build.py --stage regional --out tmp/regional)
python -I compare.py "$base/dist/YinshuiQuanKai-Regular.ttf" \
  "$new/dist/YinshuiQuanKai-Regular.ttf" "$new/dist/YinshuiSong-Regular.ttf" proof
python -I compare.py "$first/dist/YinshuiQuanKai-Regular.ttf" \
  "$new/dist/YinshuiQuanKai-Regular.ttf" "$new/dist/YinshuiSong-Regular.ttf" proof --index adjust.tsv
python -I compare.py "$new/cache/TW-Kai-11512.1.ttf" \
  "$new/tmp/regional/YinshuiQuanKai-Regular.ttf" "$new/dist/YinshuiSong-Regular.ttf" proof --index full.tsv
```

脚本先核对两版字体的码位、字形顺序和全部 `glyf` 记录，确认变化的恰好是索引里的字；不要传 `-O` 关闭断言。三列校样按[全楷指南](https://github.com/CTeX-org/yinshui/blob/aa82fbe742c07081877587a83768775d11bfd95b/llmdoc/guides/quankai.md)运行 `python quankai/proof.py` 得到。

正式全楷的 SHA-256：

- 修改前：`808a6f5eb02bc6c202fce50f4c115067a32d632c3b1680aab62f06aeb8a25572`
- 首版：`c1d1aa913c1386c382d45b67384b349fc2bb39d44dc3a76f6c84f7bddfb62d21`
- 修改后：`ac30fd2ba1fb3bae1ff24d819ec086632bdc6553be37b3ae008b87db0f4b687d`
