# 饮水全楷的修订与样章

饮水全楷（Yinshui QuanKai）以全字库正楷体为底本，选用 SIL OFL 1.1。它是独立的试验字体，不替代文楷，不放入 `dist/`。当前目标是按大陆常用规范逐批修订，不能把未审字形视为已经符合该标准。

## 复现样章

在仓库根目录按 [requirements.txt](../../requirements.txt) 安装依赖。取[官方数据集](https://data.gov.tw/dataset/5961)中 2026 年 12 月 28 日的楷体包，将主文件放到 `cache/TW-Kai.ttf`。官方地址滚动更新，需留存此版；[构建脚本](../../quankai/build.py)先核对 SHA-256，不能只凭文件名更换底本。样章另需 XeLaTeX 和[正式构建](../architecture/font-build.md)生成的饮水宋体。

```sh
python quankai/build.py
cp dist/YinshuiSong-Regular.ttf cache/
xelatex -no-shell-escape -halt-on-error -output-directory=tmp/quankai quankai/specimen.tex
```

字体、全楷单独使用的 `OFL.txt` 和 [三列样章](../../quankai/specimen.tex)的 PDF 都在 `tmp/quankai/`。字体构建本身不需要宋体和 TeX，不下载文件。样章从左到右为全字库楷书、饮水全楷、饮水宋体，保持同字号和基线；前两列用来查改动，第三列只参照结构，不描摹宋体的笔形。

## 地区字形与输出

[mainland.py](../../quankai/mainland.py) 的 `mainland_forms` 从未修改的底本取部件，返回按字符索引的大陆轮廓，不分配字形编号。`build.py` 只写一个 `YinshuiQuanKai-Regular.ttf`，直接替换原编号的轮廓。未改的字符不做繁简转换，不用语言标记切换。将来如需多地区 OTF，可另写输出步骤，保留底本字形并为不同轮廓分配新编号，再做 `locl` 和轮廓格式转换；当前没有该产物。

首批改草字头、次字部件和骨字部件。一个字内可能有多个待改部件。例如「髓」左侧骨字旁和右下方各有一个「月」，两处都要检查内笔。先按底本的轮廓编号做完所有替换，再统一删去不再需要的轮廓。「资」原来就是两点水，保留作参照。「薄」「藏」不能仅按矩形缩放，要让草字头末端伸进下方笔画的留白。每次调整先检查放大单字，再看词组和小四、五号正文。切换底本时必须重审轮廓索引和连接点。

保存后重新打开字体，逐项核对字形顺序、映射、排版表、步进和横竖排原点，检查修改集合之外的轮廓记录没有变化。字形左端和顶端改变时，左边距和上边距也要相应调整。程序校验不能取代目视审字。

## 从地区差异筛选部件

在同一套 Noto CJK 常规字重 TTC 内比较 SC、TC 字体的字形编号。先确认两者共用一张 CFF 表，不能跨不相关字体比较编号。下例使用本地 Noto Serif CJK、Noto Sans CJK 以及 [CJKVI 的 ids.txt](https://github.com/cjkvi/cjkvi-ids/blob/86b4d16159f0079437870408f0ca186e529015db/ids.txt)。这些文件只用于筛选，不参与轮廓构建。

```sh
python quankai/candidates.py cache/NotoSerifCJK-Regular.ttc cache/NotoSansCJK-Regular.ttc cache/ids.txt
python quankai/test_quankai.py
python quankai/proof.py
```

[筛选脚本](../../quankai/candidates.py)遍历 GB 2312 汉字，取宋黑差异的并集，按汉字结构描述序列（IDS）递归收集部件，输出 `tmp/quankai/candidates.tsv`。本轮两个 TTC 的 SHA-256 前 12 位分别为 `93069d8e9e45`、`b76b04332030`，共筛出 2,323 字。部件列包含字本身和拆出的子部件，是集合，不表示部件的位置和出现次数。不同部件清单会重叠；修了一个部件的字仍需检查其他部件。印刷体差异也不一定适用于楷体。

[草字头配方](../../quankai/grass.tsv)逐字记录同源供字、要移除的底本轮廓编号，以及替换部件的左、下、右、上边界（底本每 em 为 1024 单位）。「孽」「蘩」的右半与下面共用轮廓，必须单独处理。「茨」要同时换草字头和两点水。新增规则应继续从原字形取坐标，不能用前一批输出的轮廓编号。`proof.py` 会验证当前字体，输出 `tmp/quankai/all.pdf`，首页是三列样章，随后按部件排出所有改字，每字只出现一次。

## 字形完成后再调整大小和高度

当前只调整局部轮廓。全部字形修订完毕后，参照朱雀仿宋的流程，用饮水宋体作基准，重新测量全楷的平均墨迹重心、字面大小和相邻字留白，再决定放大比例和上移量。不能沿用朱雀仿宋的参数，尤其要区分两种字体的每 em 单位数。验证时再检查中西文基线、长笔画与标点、横竖排原点及小字号正文。
