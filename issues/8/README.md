# 饮水全楷新增候选校样

[议题 #8](https://github.com/CTeX-org/yinshui/issues/8) 的筛查材料，基于 [PR #7 合并版 `39c0664`](https://github.com/CTeX-org/yinshui/tree/39c0664c7ce8905f03bb2ccbdbf9e57acb9de3c8)。每格**左边是当时的饮水全楷，右边是饮水宋体**，用来核对部件结构，不是修改前后对比。7,579 是待复核的新增候选数，不是确认需要修改的字数。

修订后的左右对照：

- [GB 2312 内的九个草字头](gb-grass/README.md)
- [GB 2312 内其他部件的 529 字，以及全部 1,486 个修订字形与底本的对照](gb-forms/README.md)
- [按已有规则修订的 4,564 字，以及核对后保留的 461 字](beyond-gb/README.md)

修订前的补充清单：[GB 2312 内另有 37 字的部件与大陆写法不同](gb-structure/README.md)。它们没有列在下面的筛查结果里，或者列出后看图时漏掉了。

## 看图和查字

先看[四页精选校样](highlights.pdf)或[选例索引](highlights.tsv)。也可以按页查看图片：

1. [GB 2312 里的分离草头和反例](highlights-1.png)。前九字的草头分成两段；「劳、荣、药」等字的横画已经贯通。
2. [宋黑比对和部件反查都找到的字](highlights-2.png)。观察草头、肉月、骨框和角部。
3. [只有部件反查找到的字](highlights-3.png)。对照骨上框内折和角部中竖，区分同一部件的不同写法。
4. [倉部以及「靀、濛」](highlights-4.png)。看人字头下用横还是点，以及「蒙」的草头。「靀」已在原审查表中，不计入新增候选。

查单字时，在[逐字索引](candidates.tsv)里搜索汉字或 `U+` 码位，再按「页、行、列」打开[完整校样](candidates.pdf)。行列按字对从 1 开始，每页最多 12 行、6 列。例如「唠」在第 1 页第 1 行第 1 列，「倉」在第 52 页第 1 行第 1 列。GitHub 若不能预览大文件，可下载后查看。

| 完整校样页码 | 来源 | 字数 |
| --- | --- | ---: |
| 1–4 | 仅部件反查，GB 2312 内 | 285 |
| 5–30 | 宋黑比对和部件反查都找到 | 1,821 |
| 31–51 | 仅部件反查，GB 2312 外 | 1,510 |
| 52–106 | 仅宋黑比对找到 | 3,960 |
| 107 | 发现「倉」后追加反查 | 3 |

[GB 2312 的 285 字](gb2312.tsv)、[疑似分离草头的 1,222 字](split-grass.tsv)、[倉部 30 字](cang.tsv)沿用完整校样的页、行、列。[按部件汇总](groups.tsv)允许一字进入多个分组，不能把各组字数相加。

## 读懂筛查结果

底本全字库正楷体 11512.1 覆盖基本区 20,926 字、扩展 A 6,587 字，共 27,513 个统一汉字。扣除[原审查表](https://github.com/CTeX-org/yinshui/blob/39c0664c7ce8905f03bb2ccbdbf9e57acb9de3c8/quankai/review.tsv)已列的 2,606 个汉字，宋黑比对找到 5,781 字，按已有部件反查找到 3,616 字，扣除两者交集 1,821 字后得到 7,576 字。再按「倉」反查补入「賶、䢢、䤌」。

- 索引的「宋」「黑」分别表示在同一份 Noto Serif CJK、Noto Sans CJK 常规字重 TTC 内比较 SC 和 TC 字形编号的结果。`1` 表示不同，`0` 表示相同，`?` 表示缺字。校样上的「同形」仅指两款 Noto 各自的两个地区版本同形，并非左、右两字同形。
- [初筛全表](scan.tsv)记录追加「倉」之前的结果。[覆盖例外](coverage.tsv)单列 7 个兼容汉字，以及 Noto 黑体、所用 IDS 同时缺少的 11 个统一汉字。兼容字「龜」虽有地区差异，也不计入新增统一汉字。
- [部件检索表](families.tsv)列出主要和外围线索。按 CJKVI IDS 的大陆、台湾及未标地区分解递归反查；额外条件见 [scan.py](scan.py)。普通月、一般的几等不单独触发主清单。[外围字表](secondary.tsv)的 791 字另存，不计入 7,579 字。「字族线索」用于看图和排序，不说明 Noto 的差异就发生在这个部件上。
- 对草头关联字，取底本中分开的左右轮廓，先按位置、间隔、尺寸筛选，再各自归一到 32 × 32 像素，与已有草头修订字的**底本**轮廓比较。[轮廓配对表](grass-pairs.tsv)列出最相近的参照字、底本轮廓编号和控制框间距。两段合计 2,048 个像素中，差异不超过 200 的新增候选在校样上标「草」。这是看图的优先顺序，不适用于自动修改，也可能漏掉与邻笔共用轮廓的草头。

## 复现

在饮水仓库的基准提交 `39c0664c7ce8905f03bb2ccbdbf9e57acb9de3c8` 根目录操作。将本目录的 [scan.py](scan.py)、[pairs.py](pairs.py)、[proof.py](proof.py) 放在独立目录，以下用 `A` 指向该目录。不要把这些脚本放进 `quankai/` 或下载数据的目录。筛查用 Python 3.13、fontTools 4.69.1 和 Pillow 13.0.0；排版用 XeLaTeX，预览用 Poppler 的 `pdftoppm`。

先按[构建说明](https://github.com/CTeX-org/yinshui/blob/39c0664c7ce8905f03bb2ccbdbf9e57acb9de3c8/README.md)安装依赖并运行 `python build.py`。需要 `cache/TW-Kai-11512.1.ttf`、`dist/YinshuiQuanKai-Regular.ttf`、`dist/YinshuiSong-Regular.ttf`。另将以下三份筛查输入放在 `cache/`，脚本会校验底本和这些文件的 SHA-256：

- [CJKVI IDS 的 `ids.txt`](https://github.com/cjkvi/cjkvi-ids/blob/86b4d16159f0079437870408f0ca186e529015db/ids.txt)。
- [Noto CJK](https://github.com/notofonts/noto-cjk) 的 `NotoSerifCJK-Regular.ttc`（2.002）和 `NotoSansCJK-Regular.ttc`（2.004），使用常规字重的多地区集合，不是单地区字体或可变字体。

`scan.py` 新建输出目录 `tmp/issue-8-proof/`；若目录已存在，先另存原有材料。不要用 `-O` 关闭断言。

```sh
set -e
A=/path/to/gh-assets/issues/8
D=tmp/issue-8-proof
python -I "$A/scan.py"
python -I "$A/pairs.py"
python -I "$A/proof.py"
for name in highlights candidates; do
  xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error -output-directory="$D" "$D/$name.tex"
done
pdftoppm -png -scale-to 1800 "$D/highlights.pdf" "$D/highlights"
```

两份校样按索引核对了 64 对选例和 7,579 对候选字。第 95 页右侧宋体的「瑨」U+7468 经 `pdftotext` 可能提取为 U+24A01；两者在该宋体中均映射到 `uni7468`。左侧全楷仍为 U+7468。
