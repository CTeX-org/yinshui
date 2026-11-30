# 饮水字体（Yinshui）

饮水字体是为 [ctex-kit](https://github.com/CTeX-org/ctex-kit) 准备的兜底中文字体，名字取自“饮水思源”：它由 Adobe 的思源宋体、思源黑体转换而来。

本仓库只存放构建脚本。字体文件由 CI 构建，发布在 [Releases](https://github.com/CTeX-org/yinshui/releases)。

Yinshui is a set of fallback Chinese fonts for ctex-kit, converted from Adobe's Source Han Serif and Source Han Sans. This repository holds the build script only; the font files are published as release assets.

## 字体

| 字体 | 文件 | 底本 |
|---|---|---|
| 饮水宋体（Yinshui Song） | `YinshuiSong-Regular.ttf`、`YinshuiSong-Bold.ttf` | 思源宋体 CN 2.003（Source Han Serif CN）的 Regular、Bold |
| 饮水黑体（Yinshui Hei） | `YinshuiHei-Regular.ttf`、`YinshuiHei-Bold.ttf` | 思源黑体 CN 2.005（Source Han Sans CN）的 Regular、Bold |

底本是 Adobe 官方发布的静态简体子集 OTF（`SubsetOTF/CN`）。

## 与思源的差别

官方的思源字体是 CFF 轮廓的 OpenType 文件，pdfTeX 不能把它取子集嵌入。饮水字体把轮廓转换成 TrueType，使 pdfLaTeX 也能使用。除下面几项之外，其余内容都和底本相同。

- **轮廓**：三次曲线转换成二次曲线，转换的误差上限是 0.5 个字体单位（UPM 为 1000），之后坐标取整。
- **名称**：思源声明了保留字体名“Source”，按 SIL OFL 的要求，修改后的字体不能沿用原名，所以改名为 Yinshui。版权声明、设计者、许可说明保持原样。
- **竖排度量**：`VORG` 表只用于 CFF 轮廓的字体，转换后删去；`vmtx` 中的上边距按 TrueType 的规则重新计算，使每个字形的竖排原点保持不变。
- **数字签名**：`DSIG` 表对转换后的文件不再有效，删去。
- **hinting**：底本的 hinting 数据是 CFF 专用的，带不进 TrueType，所以饮水字体没有 hinting。打印和高分辨率屏幕不受影响。

保持不变的内容包括：字形数量和顺序、码位映射、字宽、OpenType 特性（`GSUB`、`GPOS`、`GDEF`、`BASE`）、UPM、行高相关的度量和字体的整体边界框。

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

1. 从 Adobe 的仓库下载四个底本文件到 `cache/`，并校验 SHA-256。下载地址固定在具体的 tag 上（思源宋体 `2.003R`、思源黑体 `2.005R`）。
2. 转换轮廓、改名，然后逐项和底本比较。
3. 全部检查通过后，把四个字体文件、`OFL.txt` 和 `SHA256SUMS` 写到 `dist/`。

同一版本的脚本和依赖，重复构建得到的文件逐字节相同。

## 构建时的检查

`build.py` 把每个转换结果和它的底本比较，任何一项不符就报错，并且不输出该字体。

- `GSUB`、`GPOS`、`GDEF`、`BASE` 四张表逐字节相同；码位映射（包括异体字选择符）相同。
- `head`、`hhea`、`vhea`、`OS/2`、`post` 中的数值相同。例外只有版本号、厂商标识，以及由上边距推算出来的三个 `vhea` 极值。
- 每个字形的横向、纵向步进宽度相同，竖排原点相同，左边距等于轮廓的 `xMin`。
- 每个字形的轮廓数量相同；边界框各边的移动不超过 1 个单位；面积的变化折算成轮廓的平均偏移后不超过 1 个单位。
- 版权声明、商标声明、设计者、许可说明与底本相同；字体名、PostScript 名等名称中不含保留字体名。

## 发布

版本号写在 `build.py` 的 `VERSION` 里。推送名为 `v<版本号>` 的 tag（例如 `v0.100`）后，CI 会构建字体，并把 `dist/` 中的文件上传到对应的 Release。tag 与 `VERSION` 不一致时构建失败。

## 许可证

- **字体**：SIL Open Font License 1.1，全文和 Adobe 的版权声明见 [`OFL.txt`](OFL.txt)，该文件随字体一起发布。思源宋体、思源黑体的版权属于 Adobe，保留字体名是“Source”。在饮水字体的基础上再修改并发布时，同样不能使用这个保留字体名。
- **构建脚本**：Apache License 2.0，见 [`LICENSE`](LICENSE)。
