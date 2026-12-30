# 项目概览

饮水字体为 ctex-kit 提供兜底中文字体。仓库维护转换、验证和打包脚本及文档源码；发布的字体使用 TrueType 轮廓，便于 pdfTeX 取子集嵌入。这里不负责 TeX 宏包如何选择字体。

| 饮水字体 | 底本 | 正式字重 |
| --- | --- | --- |
| 宋体 | 思源宋体 SC，全量静态 OTF | Regular、Bold |
| 黑体 | 思源黑体 SC，全量静态 OTF | Regular、Bold |
| 文楷 | 霞鹜文楷 GB 轻便版 | Regular |
| 全楷 | 全字库正楷体（TW-Kai） | Regular |
| 朱雀仿宋 | 朱雀仿宋 | Regular |

文楷仍是默认楷体。全楷提供另一种选择，地区字形修订和混排调整见[全楷修订与校样](../guides/quankai.md)。

底本版本、来源和摘要见 [build.py](../../build.py) 的字体族定义和 `FONTS`。转换与度量要求见[字体构建与验证](../architecture/font-build.md)。

## 说明写在哪里

- [根 README](../../README.md)：项目介绍、与底本的差异、检查依据和维护者的构建发布步骤。
- [包 README](../../ctan/README.md)：CTAN 包内的英文入口，说明文件、许可和开发地址，不是根 README 的副本。
- [用户手册模板](../../ctan/yinshui.tex)：样张、用法、改动和构建说明。打包时填入版本、日期及调整参数，生成随包分发的源码和 PDF。
- [更新日志](../../CHANGELOG.md)：按版本写英文发布说明，供 GitHub Release 和 CTAN 通告使用。

## 授权范围

字体适用 SIL OFL 1.1，版权声明与全文见 [OFL.txt](../../OFL.txt)。修改版不得沿用底本的保留字体名。朱雀仿宋预发布版的上游要求及同意的调整范围见[根 README 的许可证说明](../../README.md#许可证)，不要把现有同意推及其他字形设计。脚本和文档适用 [Apache License 2.0](../../LICENSE)。
