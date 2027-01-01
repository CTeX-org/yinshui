# 饮水字体（Yinshui）

饮水字体是为 [ctex-kit](https://github.com/CTeX-org/ctex-kit) 准备的兜底中文字体，包含宋体、黑体、楷体、仿宋四种字形。名字取自“饮水思源”：宋体和黑体由 Adobe 的思源宋体、思源黑体转换而来；两款楷体分别来自霞鹜文楷 GB 轻便版和全字库正楷体；仿宋来自朱雀仿宋。文楷仍为默认楷体，全楷供显式选用，不改变 ctex 的字体映射。

本仓库存放构建脚本、打包脚本和文档的源文件。字体文件由 CI 构建，发布在 [Releases](https://github.com/CTeX-org/yinshui/releases)。

Yinshui is a set of fallback Chinese fonts for ctex-kit. Yinshui Song and Yinshui Hei are converted from Adobe's Source Han Serif and Source Han Sans; Yinshui WenKai and Yinshui ZhuqueFang are LXGW WenKai GB Lite and Zhuque Fangsong with their CJK glyphs moved up and slightly enlarged to match Yinshui Song. The em dash and the ellipsis are adjusted so that they come out the same under every TeX engine. Yinshui QuanKai is an alternative Kai family based on TW-Kai, with selected mainland forms and optical adjustments. WenKai remains the default. The five families comprise seven TrueType files.

## 字体

| 字体 | 文件 | 底本 |
|---|---|---|
| 饮水宋体（Yinshui Song） | `YinshuiSong-Regular.ttf`、`YinshuiSong-Bold.ttf` | 思源宋体 2.003（Source Han Serif SC）的 Regular、Bold |
| 饮水黑体（Yinshui Hei） | `YinshuiHei-Regular.ttf`、`YinshuiHei-Bold.ttf` | 思源黑体 2.005（Source Han Sans SC）的 Regular、Bold |
| 饮水文楷（Yinshui WenKai） | `YinshuiWenKai-Regular.ttf` | 霞鹜文楷 GB 轻便版 1.530（LXGW WenKai GB Lite）的 Regular |
| 饮水全楷（Yinshui QuanKai） | `YinshuiQuanKai-Regular.ttf` | [全字库正楷体](https://data.gov.tw/dataset/5961)（TW-Kai）11512.1 |
| 饮水朱雀仿宋（Yinshui ZhuqueFang） | `YinshuiZhuqueFang-Regular.ttf` | 朱雀仿宋 0.212（Zhuque Fangsong）的 Regular |

思源的底本是 Adobe 官方发布的静态简体中文版 OTF（`OTF/SimplifiedChinese`）。它是全量版，不是分区子集：文件里包含日本、韩国、大陆、台湾、香港五个地区的全部字形，共 65535 个，默认显示大陆的写法，其他地区的写法可以通过 OpenType 的语言标记（`locl` 特性）选用。朱雀仿宋 0.212 是上游的预发布版。

## 与底本的差别

### 五族字体共有的改动

- **名称**：字体名、PostScript 名、版本号、制造商和厂商标识改为饮水字体自己的；描述字段里写明底本的名称和版本。保留底本版权声明。
- **数字签名**：底本若带有 `DSIG` 表，删去，因为签名对修改后的文件不再有效。

思源和霞鹜文楷都声明了保留字体名，按 SIL OFL 的要求，修改后的字体不能沿用，所以必须改名。

### 宋体和黑体：轮廓转换成 TrueType

官方的思源字体是 CFF 轮廓的 OpenType 文件，pdfTeX 不能把它取子集嵌入。饮水宋体、饮水黑体把轮廓转换成 TrueType，使 pdfLaTeX 也能使用。

- **轮廓**：三次曲线转换成二次曲线，转换的误差上限是 0.5 个字体单位（UPM 为 1000），之后坐标取整。
- **竖排度量**：`VORG` 表只用于 CFF 轮廓的字体，转换后删去；`vmtx` 中的上边距按 TrueType 的规则重新计算，使每个字形的竖排原点保持不变。
- **hinting**：底本的 hinting 数据是 CFF 专用的，带不进 TrueType，所以这两款字体没有 hinting。打印和高分辨率屏幕不受影响。

保持不变的内容包括：字形数量和顺序、码位映射、字宽、OpenType 特性（`GSUB`、`GPOS`、`GDEF`、`BASE`）、UPM、行高相关的度量和字体的整体边界框。例外只有下文“破折号和省略号”一节列出的改动。

### 文楷和仿宋：调整中文字形的位置和大小

霞鹜文楷 GB 轻便版和朱雀仿宋本来就是 TrueType 轮廓，不需要转换。但它们的汉字在字框里的位置比思源低，字面也比思源小，和宋体、黑体排在同一行时会显得下沉。饮水文楷、饮水朱雀仿宋对此做了调整：

| 字体 | 中文字形上移 | 汉字和假名放大 |
|---|---|---|
| 饮水文楷 | 27 个字体单位 | 1.02 倍 |
| 饮水朱雀仿宋 | 43 个字体单位 | 1.04 倍 |

两款字体的 UPM 都是 1000，所以 27 个单位是 0.027 个字宽。

- **基准**：以 GB 2312 一级汉字（3755 个）的墨迹重心平均高度衡量，饮水宋体是 381 个单位，文楷原来是 354，朱雀仿宋原来是 337。上移之后都落在 381 附近。
- **上移的范围**：汉字、假名、注音符号、部首和笔画，中文标点和全角符号，以及它们的竖排形式和异体形式。西文字母、数字和西文标点不动，基线不变。
- **放大的范围**：只有汉字、假名、注音符号、部首和笔画，以字框的横向中心和上述基准高度为中心放大。标点和符号只上移，不放大。
- **放大的幅度**：这两款字体的长笔画本来就接近字框边缘，放大的余地很小。上表的倍数使相邻两字的平均间隙与饮水宋体相同，约 0.08 个字宽。
- **字形名**：`post` 表改成不带字形名的格式 3.0，和宋体、黑体一致。pdfTeX 每嵌入一个字体都要把字形名处理一遍，对这样大的字体要花一两秒；去掉之后，pdfLaTeX 下四种字形的耗时相同。
- **不变的内容**：所有字形的步进宽度、码位映射、OpenType 特性（`GSUB`、`GPOS`、`GDEF`）、行高相关的度量，都和底本相同。例外只有下文“破折号和省略号”一节列出的改动。
- **竖排**：带有 `vmtx` 表的饮水文楷保持每个字形的竖排原点不变，字形在竖排的字框里同样移向中心。
- **复合字形**：被调整的复合字形展开成普通轮廓，它引用的部件本身不受影响。

### 全楷：地区字形、字面和混排

全楷使用[底本归档](https://github.com/CTeX-org/yinshui/tree/upstream/tw-kai)中的 `TW-Kai-11512.1.ttf`（2026 年 12 月 28 日发布），不合并扩展字体。底本覆盖 GB 2312 的全部 6,763 个汉字。全楷不改码位映射，直接使用修订后的字形，不需要语言标记。

- **地区字形**：合计修订 6,002 个汉字和两个部首符号，轮廓取自底本或自行绘制。GB 2312 的 6,763 个汉字逐字与大陆楷体对照，修订其中 1,214 字；再按同样的规则核对基本区和扩展 A 中含有相同部件的字，修订 4,788 字。[审查表](quankai/review.tsv)逐字记录理由，也列出底本已相符和保留楷书笔势的字，不表示整套字体已经过规范认证。在 GB 2312 以外，「倉、飠、風、齒」等部件的地区差异还没有处理，进度见 [#8](https://github.com/CTeX-org/yinshui/issues/8)。
- **字面**：先按墨迹面积、重心和外框调整常规汉字的高低与大小，再与饮水宋体对齐。保留稀疏、扁窄字形的自然比例。全楷每 em 为 1024 个单位，不套用文楷和仿宋的参数。
- **标点**：调整横排「，。、；：！？」的位置，竖排通过 `vert` 使用原形。破折号占满字宽，破折号和两种省略号都移到汉字中部。

用 XeLaTeX 和 xeCJK 时，可在导言区写 `\newCJKfontfamily\quankai{YinshuiQuanKai-Regular.ttf}`，正文用 `前文{\quankai 饮水思源。}后文` 局部选用。

### 破折号和省略号

pdfLaTeX、dvipdfmx 和 upLaTeX 不处理 OpenType 特性，只按码位映射取字形；XeLaTeX 和 LuaLaTeX 处理特性，但结果取决于传给字体的文字和语言标记。要让各种编译方式排出相同的标点，码位映射给出的就必须是中文排版需要的字形。

**破折号（U+2014），宋体和黑体。** 思源的码位映射给出的是比例宽度的西文破折号，宽 0.89 个字宽，位置偏低；中文用的全角破折号要靠 `locl` 特性按语言替换，两个破折号连用时再由 `ccmp` 特性合成一个连体字形。饮水宋体、饮水黑体让 U+2014 直接指向一个新的字形：

- 它是一条横线，高度和粗细取自思源的全角破折号（U+2015 的字形），步进宽度是一个字宽。
- 横线恰好占满字框，从左边界到右边界，所以两个破折号连用时首尾相接，合起来占两个字宽。
- 它不参与 `locl`、`ccmp` 等特性，所以不随语言标记改变，两个破折号也不再合成连体字形。竖排时它和 U+2015 一样，换成竖排的破折号。

文楷和朱雀仿宋的 U+2014 本来就是全角字形，没有改动。

**居中省略号（U+22EF），宋体、黑体和仿宋。** 这三款的底本里，U+2026 和 U+22EF 共用一个字形，从 PDF 里复制省略号时可能得到 U+22EF。饮水字体给 U+22EF 一个单独的字形，轮廓和度量与省略号相同，竖排时换成同一个竖排字形。文楷的底本里两者本来就是分开的。

**新字形放在哪里。** 饮水宋体、饮水黑体的字形数已经是格式允许的上限 65535 个，新字形放在底本中空白的字形位置上：没有轮廓，没有宽度，没有码位，也没有被 `GSUB`、`GPOS`、`GDEF`、`BASE` 引用。饮水朱雀仿宋在末尾追加一个字形。

## 构建

正式构建包含全楷。单独试排、三列校样及审查表的复现步骤见[全楷指南](llmdoc/guides/quankai.md)。

需要 Python 3.11 或更高版本，依赖只有 fontTools。

```sh
pip install -r requirements.txt
python build.py
```

也可以用 `uv`：

```sh
uv run --with-requirements requirements.txt python build.py
```

脚本做三件事：

1. 把底本下载到 `cache/`，并校验 SHA-256。下载地址都固定在具体的版本上：思源宋体的 tag `2.003R`、思源黑体的 tag `2.005R`、霞鹜文楷 GB 轻便版的 Release `v1.530`、朱雀仿宋的 Release `v0.212`、全字库正楷体 11512.1 的固定归档提交。
2. 转换轮廓（宋体和黑体）或调整字形（楷体和仿宋）、改名，然后逐项和底本比较。
3. 全部检查通过后，把七个字体文件、`OFL.txt` 和 `SHA256SUMS` 写到 `dist/`。

同一版本的脚本和依赖，重复构建得到的文件逐字节相同。

## 构建时的检查

`build.py` 把每个结果和它的底本比较，任何一项不符就报错，并且不输出该字体。

全楷之外的字体：

- 版权声明、商标声明、设计者、许可说明与底本相同；字体名、PostScript 名等名称中不含底本的字体名和保留字体名。
- `head`、`OS/2` 中的数值相同，例外只有版本号和厂商标识。

宋体和黑体：

- `GPOS`、`GDEF`、`BASE` 三张表逐字节相同。
- 码位映射（包括异体字选择符）和 `GSUB` 除了下面“标点”一项列出的改动，与底本相同。
- `hhea`、`vhea`、`post` 中的数值相同，例外只有由上边距推算出来的三个 `vhea` 极值，以及记录末尾有多少个字形共用同一个步进宽度的两个计数。
- 每个字形的横向、纵向步进宽度相同，竖排原点相同，左边距等于轮廓的 `xMin`。
- 每个字形的轮廓数量相同；边界框各边的移动不超过 1 个单位；面积的变化折算成轮廓的平均偏移后不超过 1 个单位。

文楷和仿宋：

- `GPOS`、`GDEF` 等没有改动的表逐字节相同。
- 码位映射和 `GSUB` 除了下面“标点”一项列出的改动，与底本相同；没有标点改动的饮水文楷，`GSUB` 逐字节相同。
- `hhea`、`vhea`、`maxp`、`post` 中的数值相同，例外只有由轮廓推算出来的极值、字形的个数，以及 `post` 表的格式；`post` 表必须是格式 3.0。
- 每个字形的轮廓逐点核对：不调整的字形坐标与底本完全相同，调整的字形每个点都落在按上移量和放大倍数算出的位置。
- 每个字形的步进宽度相同，竖排原点相同，左边距等于轮廓的 `xMin`。
- 调整后，GB 2312 一级汉字的墨迹重心平均高度与基准相差不超过 1.5 个单位。
- 带有附加符号锚点的字形不在调整范围内。

全楷：

- 从底本的原始轮廓编号应用修改。核对字体名称、版权、版本、码位映射、字形顺序、横竖排原点和步进宽度，逐个核对修改后的轮廓和未修改的字形。
- 直接对 `dist/` 下的成品运行测试，核对地区修订与审查表、字面范围、混排重心及标点竖排原形。

宋体、黑体和仿宋的标点：

- U+2014 的新字形是预期的矩形，步进宽度和竖排原点与 U+2015 的字形相同。
- U+22EF 的新字形与 U+2026 的字形轮廓相同、度量相同，但不是同一个字形。
- 码位映射里只有这两个码位指向了别的字形，每张子表都是如此。
- 新字形占用的位置在底本里确实是空闲的；追加的字形排在原有字形之后。
- 新字形在 `GSUB` 里只出现在竖排特性中，替换结果与它对应的字形相同；去掉这几项之后，`GSUB` 与底本的编译结果相同。

## 发布

发布分两步：推送 tag 得到公测版，确认无误后再手动上传 CTAN。两步用的是同一个压缩包，不重新构建。

### 发布前的准备

- 把 `build.py` 里的 `VERSION` 改成新版本号。
- 在 [`CHANGELOG.md`](CHANGELOG.md) 里为这个版本加一节，用英文写。这一节同时用作 GitHub Release 的说明和 CTAN 的更新通告；缺少时构建失败。

### 第一步：推送 tag

推送名为 `v<版本号>` 的 tag（例如 `v0.160`）后，`build` 工作流会：

1. 构建并核对七个字体。tag 与 `VERSION` 不一致时构建失败。
2. 用刚构建的字体排版文档 `yinshui.pdf`，再打出 CTAN 的压缩包 `yinshui-<版本号>-ctan.zip`。
3. 把字体、`OFL.txt`、`SHA256SUMS` 和压缩包发布成 GitHub 的**预发布版**（prerelease）。

压缩包的顶层目录是 `yinshui/`，其中有七个字体、`README.md`（英文，取自 [`ctan/README.md`](ctan/README.md)）、`yinshui.pdf` 和它的源文件、`OFL.txt`、`LICENSE`、`CHANGELOG.md`、`build.py`、`requirements.txt`，以及 `quankai/` 下的构建模块、轮廓配方、筛选脚本、审查表和测试。主分支的每次推送和每个 PR 也会走到打包这一步，所以文档排不出来或压缩包不合规，在打 tag 之前就能发现。

### 第二步：上传 CTAN

在 GitHub 的 Actions 页面手动运行 `ctan-upload` 工作流，参数如下：

| 参数 | 含义 |
|---|---|
| `tag` | 要上传的版本的 tag，例如 `v0.160` |
| `uploader`、`email` | 上传者的姓名和邮箱，CTAN 的回信发到这个邮箱 |
| `note` | 给 CTAN 管理员的备注，可以不填，不会公开 |
| `announce` | 是否把 `CHANGELOG.md` 里这个版本的一节作为更新通告，默认是 |
| `dry_run` | 默认是。只让 CTAN 校验，不上传 |

工作流从对应的 Release 下载压缩包，交给 [`ctan.py`](ctan.py) 提交：

- 先查 CTAN 上有没有 `yinshui` 这个包，据此按新包或更新提交；这个版本已经在 CTAN 上时直接停止。
- 再把表单和压缩包发到 CTAN 的校验接口。CTAN 报错时停止，不上传。
- `dry_run` 关闭时才真的上传。上传成功后，对应的 Release 从预发布版改成正式版。

CTAN 的提交接口不需要账号或密钥，上传者的姓名和邮箱只作为工作流的参数传入，不写进仓库。上传之后由 CTAN 的管理员人工审核，结果用邮件通知上传者。

**第一次真正上传之前，要先在仓库的 Settings → Environments 里建好 `ctan-release` 这个 environment，并设置 required reviewers。** `dry_run` 关闭时，上传的 job 要等其中一位批准才会运行；工作流会先检查这个 environment 存在并且设了审批人，否则直接失败。

### 在本地运行

```sh
python build.py                 # 构建字体
python quankai/test_quankai.py --font dist/YinshuiQuanKai-Regular.ttf
(cd dist && sha256sum --check SHA256SUMS)
python ctan.py pack             # 排版文档并打包，需要 XeLaTeX
python ctan.py submit --archive dist/yinshui-0.160-ctan.zip --version 0.160 \
    --uploader "姓名" --email "邮箱"    # 只校验；加 --send 才上传
```

排版文档需要的 TeX Live 包列在 [`.github/tl_packages`](.github/tl_packages) 里。

## 许可证

- **字体**：SIL Open Font License 1.1。许可证全文和各底本的版权声明见 [`OFL.txt`](OFL.txt)，该文件随字体一起发布。
  - 思源宋体、思源黑体的版权属于 Adobe，保留字体名是“Source”。
  - 霞鹜文楷 GB 轻便版的版权属于 LXGW 和 The Klee Project Authors，保留字体名是“霞鹜”“霞鶩”“落霞孤鹜”“落霞孤鶩”和“LXGW”。
  - 全字库正楷体的版权属于台湾数字发展部（Ministry of Digital Affairs）。上游提供两种许可供选择，饮水全楷选用 SIL OFL 1.1。
  - 朱雀仿宋的版权属于 Zhejiang JadeFoci（璇玑造字），它的西文和符号取自 Alegreya，版权属于 The Alegreya Project Authors。
  - 朱雀仿宋目前是预发布版，上游请求在正式版发布前不要大量传播非朱雀团队修改字形设计的版本。饮水朱雀仿宋只为配合 ctex 的排版调整中文字形的位置和大小，并让 U+22EF 使用省略号字形的副本，没有新设计或替换的字形；这一用途已于 2026 年 11 月征得璇玑造字同意。按照他们的要求，与上游的关系和具体改动写在上文“文楷和仿宋：调整中文字形的位置和大小”和“破折号和省略号”两节，字体 `name` 表的描述字段里也有同样的说明。
  - 在饮水字体的基础上再修改并发布时，同样不能使用上述保留字体名。
- **构建脚本、打包脚本和文档**：Apache License 2.0，见 [`LICENSE`](LICENSE)。
