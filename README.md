# 饮水字体（Yinshui）

饮水字体是为 [ctex-kit](https://github.com/CTeX-org/ctex-kit) 准备的兜底中文字体，包含宋体、黑体、楷体、仿宋四种字形。名字取自“饮水思源”：宋体和黑体由 Adobe 的思源宋体、思源黑体转换而来，楷体和仿宋分别来自霞鹜文楷 GB 轻便版和朱雀仿宋。

本仓库只存放构建脚本。字体文件由 CI 构建，发布在 [Releases](https://github.com/CTeX-org/yinshui/releases)。

Yinshui is a set of fallback Chinese fonts for ctex-kit. Yinshui Song and Yinshui Hei are converted from Adobe's Source Han Serif and Source Han Sans; Yinshui WenKai and Yinshui ZhuqueFang are renamed copies of LXGW WenKai GB Lite and Zhuque Fangsong. This repository holds the build script only; the font files are published as release assets.

## 字体

| 字体 | 文件 | 底本 |
|---|---|---|
| 饮水宋体（Yinshui Song） | `YinshuiSong-Regular.ttf`、`YinshuiSong-Bold.ttf` | 思源宋体 CN 2.003（Source Han Serif CN）的 Regular、Bold |
| 饮水黑体（Yinshui Hei） | `YinshuiHei-Regular.ttf`、`YinshuiHei-Bold.ttf` | 思源黑体 CN 2.005（Source Han Sans CN）的 Regular、Bold |
| 饮水文楷（Yinshui WenKai） | `YinshuiWenKai-Regular.ttf` | 霞鹜文楷 GB 轻便版 1.530（LXGW WenKai GB Lite）的 Regular |
| 饮水朱雀仿宋（Yinshui ZhuqueFang） | `YinshuiZhuqueFang-Regular.ttf` | 朱雀仿宋 0.212（Zhuque Fangsong）的 Regular |

思源的底本是 Adobe 官方发布的静态简体子集 OTF（`SubsetOTF/CN`）。朱雀仿宋 0.212 是上游的预发布版。

## 与底本的差别

### 四款字体共有的改动

- **名称**：字体名、PostScript 名、版本号、制造商和厂商标识改为饮水字体自己的；描述字段里写明底本的名称和版本。版权声明、商标声明、设计者、许可说明保持原样。
- **数字签名**：底本若带有 `DSIG` 表，删去，因为签名对修改后的文件不再有效。

思源和霞鹜文楷都声明了保留字体名，按 SIL OFL 的要求，修改后的字体不能沿用，所以必须改名。

### 宋体和黑体：轮廓转换成 TrueType

官方的思源字体是 CFF 轮廓的 OpenType 文件，pdfTeX 不能把它取子集嵌入。饮水宋体、饮水黑体把轮廓转换成 TrueType，使 pdfLaTeX 也能使用。

- **轮廓**：三次曲线转换成二次曲线，转换的误差上限是 0.5 个字体单位（UPM 为 1000），之后坐标取整。
- **竖排度量**：`VORG` 表只用于 CFF 轮廓的字体，转换后删去；`vmtx` 中的上边距按 TrueType 的规则重新计算，使每个字形的竖排原点保持不变。
- **hinting**：底本的 hinting 数据是 CFF 专用的，带不进 TrueType，所以这两款字体没有 hinting。打印和高分辨率屏幕不受影响。

保持不变的内容包括：字形数量和顺序、码位映射、字宽、OpenType 特性（`GSUB`、`GPOS`、`GDEF`、`BASE`）、UPM、行高相关的度量和字体的整体边界框。

### 楷体和仿宋：字形不变

霞鹜文楷 GB 轻便版和朱雀仿宋本来就是 TrueType 轮廓。除上面“共有的改动”涉及的 `name`、`OS/2`、`head` 三张表之外，其余各表都从底本逐字节复制，字形、度量和 OpenType 特性完全不变。

## 构建

需要 Python 3.10 或更高版本，依赖只有 fontTools。

```sh
pip install -r requirements.txt
python build.py
```

也可以用 `uv`：

```sh
uv run --with-requirements requirements.txt python build.py
```

脚本做三件事：

1. 把底本下载到 `cache/`，并校验 SHA-256。下载地址都固定在具体的版本上：思源宋体的 tag `2.003R`、思源黑体的 tag `2.005R`、霞鹜文楷 GB 轻便版的 Release `v1.530`、朱雀仿宋的 Release `v0.212`。
2. 转换轮廓（只对宋体和黑体）、改名，然后逐项和底本比较。
3. 全部检查通过后，把六个字体文件、`OFL.txt` 和 `SHA256SUMS` 写到 `dist/`。

同一版本的脚本和依赖，重复构建得到的文件逐字节相同。

## 构建时的检查

`build.py` 把每个结果和它的底本比较，任何一项不符就报错，并且不输出该字体。

所有字体：

- 版权声明、商标声明、设计者、许可说明与底本相同；字体名、PostScript 名等名称中不含底本的字体名和保留字体名。
- `head`、`OS/2` 中的数值相同，例外只有版本号和厂商标识。

宋体和黑体：

- `GSUB`、`GPOS`、`GDEF`、`BASE` 四张表逐字节相同；码位映射（包括异体字选择符）相同。
- `hhea`、`vhea`、`post` 中的数值相同，例外只有由上边距推算出来的三个 `vhea` 极值。
- 每个字形的横向、纵向步进宽度相同，竖排原点相同，左边距等于轮廓的 `xMin`。
- 每个字形的轮廓数量相同；边界框各边的移动不超过 1 个单位；面积的变化折算成轮廓的平均偏移后不超过 1 个单位。

楷体和仿宋：

- 除 `name`、`OS/2`、`head` 之外的所有表逐字节相同。

## 发布

版本号写在 `build.py` 的 `VERSION` 里。推送名为 `v<版本号>` 的 tag（例如 `v0.110`）后，CI 会构建字体，并把 `dist/` 中的文件上传到对应的 Release。tag 与 `VERSION` 不一致时构建失败。

## 许可证

- **字体**：SIL Open Font License 1.1。许可证全文和各底本的版权声明见 [`OFL.txt`](OFL.txt)，该文件随字体一起发布。
  - 思源宋体、思源黑体的版权属于 Adobe，保留字体名是“Source”。
  - 霞鹜文楷 GB 轻便版的版权属于 LXGW 和 The Klee Project Authors，保留字体名是“霞鹜”“霞鶩”“落霞孤鹜”“落霞孤鶩”和“LXGW”。
  - 朱雀仿宋的版权属于 Zhejiang JadeFoci（璇玑造字），它的西文和符号取自 Alegreya，版权属于 The Alegreya Project Authors。
  - 在饮水字体的基础上再修改并发布时，同样不能使用上述保留字体名。
- **构建脚本**：Apache License 2.0，见 [`LICENSE`](LICENSE)。
