# 饮水全楷的修订与样章

饮水全楷（Yinshui QuanKai）以全字库正楷体为底本，选用 SIL OFL 1.1。正式构建保留文楷，全楷供选用，不改变 ctex 的默认设置。地区修订只覆盖已核对的差异，不能把未审字形视为符合大陆规范。

## 固定底本

[官方数据集](https://data.gov.tw/dataset/5961)的下载地址会滚动更新。归档时从字体 `name` 表的 ID 5 读取版本，按 `TW-Kai-<版本>.ttf` 命名，另记数据集发布日期和文件的 SHA-256。`latest` 仅供浏览，不作为构建来源。

本轮底本是 2026 年 12 月 28 日的 `TW-Kai-11512.1.ttf`。[根构建脚本](../../build.py)通过 `TW_KAI` 固定到归档提交 `2dfc0c0653957e350449a2fcb898539197d2c59f`，下载到 `cache/`。更换底本时同步核对 `QUANKAI`、`FONTS` 和[全楷构建脚本](../../quankai/build.py)的 `SOURCE_SHA256`，重新检查轮廓编号和连接点。

## 用正式构建复现三列样章

在仓库根目录按[字体构建与验证](../architecture/font-build.md)安装依赖，样章另需 XeLaTeX。先直接测试 `dist/` 中的字体，再复制到样章读取的位置。

```sh
python build.py
python quankai/test_quankai.py --font dist/YinshuiQuanKai-Regular.ttf
mkdir -p tmp/quankai
cp dist/YinshuiQuanKai-Regular.ttf tmp/quankai/
cp dist/YinshuiSong-Regular.ttf dist/YinshuiHei-Regular.ttf \
   dist/YinshuiWenKai-Regular.ttf dist/YinshuiZhuqueFang-Regular.ttf cache/
xelatex -no-shell-escape -halt-on-error -output-directory=tmp/quankai quankai/specimen.tex
python quankai/proof.py
```

[三列样章](../../quankai/specimen.tex)输出为 `tmp/quankai/specimen.pdf`。默认三列从左到右为全字库楷书、饮水全楷混排版（`mixed`）、饮水宋体，保持同字号和基线；前两列用来查改动，第三列只参照结构，不描摹宋体的笔形。

非正式试样可运行 `python quankai/build.py`。该命令不下载底本，默认读取上述缓存，使用 `PROOF_VERSION`，将字体和单独的 `OFL.txt` 写入 `tmp/quankai/`。此时用 `python quankai/test_quankai.py` 测试。它与正式字体副本同名，恢复正式样章前须重新复制 `dist/` 中的全楷。发行前还要直接用 `dist/` 中的字体实测排版。

## 复现三阶段比较样章

[比较样章](../../quankai/comparison.tex)前三页分别检查地区修订、字面校准和混排，第四页供逐字复核。沿用上一步复制的正式 `mixed` 版及四款参照字体，另将中间阶段的同名字体写入不同目录。

```sh
python quankai/build.py --stage regional --out tmp/regional
python quankai/build.py --stage balanced --out tmp/balanced
xelatex -no-shell-escape -halt-on-error -output-directory=tmp/quankai quankai/comparison.tex
```

打开 `tmp/quankai/comparison.pdf`，按页比较：

1. 第一页中列用 `regional`，与底本只比地区笔形，右列宋体供核对结构。这里的中列不同于默认三列样章。
2. 第二页对照 `regional` 和 `balanced`，看「骨」「苦」与同组邻字的高低、大小，再看正文。
3. 第三页分别用宋体、黑体、文楷和仿宋排首尾文字，中间的全楷从 `balanced` 换成 `mixed`。保持字号和基线不变，排版时不另加缩放或位移。
4. 第四页中列用 `regional`，逐字检查月内双横、部件替换、共用笔画和包围结构。

## 地区字形与输出

[mainland.py](../../quankai/mainland.py) 的 `mainland_forms` 从未修改的底本取部件，返回按字符索引的大陆轮廓，不分配字形编号。`quankai/build.py` 只写一个 `YinshuiQuanKai-Regular.ttf`，直接替换原编号的轮廓。未改的字符不做繁简转换，不用语言标记切换。将来如需多地区 OTF，可另写输出步骤，保留底本字形并为不同轮廓分配新编号，再做 `locl` 和轮廓格式转换；当前没有该产物。

首批改草字头、次字部件和骨字部件。一个字内可能有多个待改部件。例如「髓」左侧骨字旁和右下方各有一个「月」，两处都要检查内笔。先按底本的轮廓编号做完所有替换，再统一删去不再需要的轮廓。「资」原来就是两点水，保留作参照。「薄」「藏」不能仅按矩形缩放，要让草字头末端伸进下方笔画的留白。每次调整先检查放大单字，再看词组和小四、五号正文。切换底本时必须重审轮廓索引和连接点。

`quankai/build.py` 的 `apply` 在完成该阶段的轮廓变换后、保存字体前，为改动的字形计算预期摘要。保存后，`verify` 重新打开字体，核对摘要，并检查底本中其余字形的轮廓记录没有变化。字形左端和顶端改变时，左边距和上边距要相应调整，保持步进和横竖排原点不变。

回读 `mixed` 时，程序先在底本副本中补入同样的竖排替代字形和替换规则，再以此核对字形顺序、`GSUB` 和追加的竖排轮廓。其他阶段直接与底本核对字形顺序和 `GSUB`。所有阶段的 `cmap`、`GPOS`、`GDEF` 均须与原底本一致。程序校验不能取代目视审字。

## 从地区差异筛选部件

在同一套 Noto CJK 常规字重 TTC 内比较 SC、TC 字体的字形编号。先确认两者共用一张 CFF 表，不能跨不相关字体比较编号。下例使用本地 Noto Serif CJK、Noto Sans CJK 以及 [CJKVI 的 ids.txt](https://github.com/cjkvi/cjkvi-ids/blob/86b4d16159f0079437870408f0ca186e529015db/ids.txt)。这些文件只用于筛选，不参与轮廓构建。

```sh
python quankai/candidates.py cache/NotoSerifCJK-Regular.ttc cache/NotoSansCJK-Regular.ttc cache/ids.txt
```

[筛选脚本](../../quankai/candidates.py)遍历 GB 2312 汉字，取宋黑差异的并集，按汉字结构描述序列（IDS）递归收集部件，输出 `tmp/quankai/candidates.tsv`。本轮两个 TTC 的 SHA-256 前 12 位分别为 `93069d8e9e45`、`b76b04332030`，共筛出 2,323 字。部件列包含字本身和拆出的子部件，是集合，不表示部件的位置和出现次数。不同部件清单会重叠；修了一个部件的字仍需检查其他部件。印刷体差异也不一定适用于楷体。

[草字头配方](../../quankai/grass.tsv)逐字记录同源供字、要移除的底本轮廓编号，以及替换部件的左、下、右、上边界（底本每 em 为 1024 单位）。「孽」「蘩」的右半与下面共用轮廓，必须单独处理。「茨」要同时换草字头和两点水。新增规则应继续从原字形取坐标，不能用前一批输出的轮廓编号。

[月部配方](../../quankai/moon.tsv)中每处月部占一行。「髓」有两行。「膜」「葫」还要同时应用草字头配方。`outer` 指外轮廓，保留 `last` 到 `first` 的一段，允许跨越轮廓起点；`inner` 指内轮廓，保留 `start` 到 `end` 的一段，两端编号相同时不取该段。内外轮廓相同表示原笔画没有围成独立的空白区域，不能删除整个外轮廓。`extra` 是另一个要移除的内轮廓，`-1` 表示没有。后六列依次指定两横的起点、第一横的长度和笔画粗细。

## 本轮地区字形校样

在 GB 2312 的 6,763 个汉字中，先看 Noto 筛出的 2,323 个，再反查含相同部件的其他字。[审查表](../../quankai/review.tsv)逐字记录决定和理由。候选中已修订 877 字、底本相符 253 字、风格差异 1,087 字、需修改 0 字、待确认 106 字。另有反查补入的「黄」「莹」，共记录 2,325 字。`mainland_forms` 输出的 879 个改字须与表中「已修订」的字符集合一致。

[校样脚本](../../quankai/proof.py)验证 `tmp/quankai/` 中的字体后，在同一目录生成两份 PDF：

- `all.pdf` 以三列样章为封面，随后按部件列出全部改字，每字只出现一次。
- `review.pdf` 无封面，按审查表顺序每页排 6 列、16 行，末尾两字来自反查。表末三列 `page`、`row`、`column` 从 1 开始，分别对应这份 PDF 的页、行、列，不适用于 `all.pdf`。

候选字数不是应改字数。走之底原先已是一点；竹字头等在宋黑有地区差异，但不必照搬印刷体的笔画细节。保留字形不等于对其作了国标认证。该清单不覆盖所有 Unicode 扩展区。

- [点画配方](../../quankai/dots.tsv)用于户、今、令、食、氐。`start`、`end` 指要保留的轮廓段，负数表示替换完整轮廓。点画来自底本的「户」。
- 同一字符可以同时用到多种规则，如「零」改雨字头和令，「肩」改户和月。角部中竖按下面是否还有部件确定长度。几字底、黄字中竖均从已有边缘拼接。毒字下部取自底本的「母」。
- 看图时留意短竖是否接触钩尖、点画是否压住相邻横画、共用轮廓的主体是否完整。修改轮廓后重新核对墨迹面积、三列校样及测试，不要根据候选编号自动修改。

## 整体缩放前，先查全楷内部的高低差

执行 `python quankai/metrics.py`，按真实曲线积分计算墨迹重心，并测量外框中心、顶端、底端、高和宽。三款字体都换算为每 em 1000 单位。`tmp/quankai/metrics.tsv` 包含 GB 2312 的全部汉字。脚本只做测量，不改字体。

保留两行回归样本：「髂髑骨滑骼髓」和「菌苛苦葵蕾莉」。分别比较第三个字和同一行其余五字的均值，再用底本区分原有差异和修订引起的差异。「骨」较高且窄，「苦」上下都收，墨迹重心却接近同一行的平均值。不能把所有字的墨迹重心强行移到同一高度。应按相近的结构和笔画密度分组，结合上下留白、自然正文和放大样张逐批检查，再决定哪些字需要局部修订。

[字面校准](../../quankai/optical.py)在地区修订之后、混排之前执行。使用 `--stage regional --out tmp/regional` 和 `--stage balanced --out tmp/balanced` 可分别构建两个阶段的 TTF。后者按底本的 1024 单位字框测量基本区、扩展 A 和兼容汉字的墨迹面积与外框，依据墨迹多少设定参考宽高，对常规字形只补偿一部分差异。过于窄、矮或稀疏的字保留自然比例。外框中心和墨迹重心共同决定上下移动量，限在 30 单位以内；「骨」「苦」另用复核后的参数。变换轮廓时清除对应字形已不适用的指令，不改变其他字形的指令。单纯的字面调整不计入地区修订数。

## 与饮水系列混排

默认阶段是 `mixed`。[字面校准脚本](../../quankai/optical.py)的 `align` 使用全楷每 em 1024 单位的坐标，不沿用朱雀仿宋的参数。横纵两轴分别计算混排这一步的缩放倍数，每轴最高为 1.104 倍，并限制位移，使横向范围不超出 12 至 1012，纵向范围不超出 −110 至 892。横向以 512 为中心，纵向以把参考点从 290 移到 390 为目标。长笔画可能限制缩放和移动幅度，并非每个字都上移 100 单位。

- 汉字先校准字面，再做混排调整。部首、假名等（`U+2E80–U+2FDF`、`U+3041–U+31FF`、`U+3005–U+3007`）跳过字面校准，直接做混排调整。
- 标点和全角符号等另行处理。横排的「，。、；：！？」七种标点分别左移，并按各自的目标位置调整下沿。移动前，`quankai/build.py` 的 `keep_vertical` 在字形表末尾追加七个原形副本，保留原有横竖排度量，通过 `GSUB` 的 `vert` 特性在竖排时换回原形。
- 「…」「⋯」「—」的外框纵向中心移到 390，破折号还要把外框宽度调到 1024。其余落入标点分支的字形（`U+3000–U+303F`、`U+FF01–U+FF60` 和弯引号，排除上面已处理的字符）上移 84 单位。空白字形不作调整。

目视复核时还要检查中西文基线、长笔画与标点、横竖排原点及小字号正文。
