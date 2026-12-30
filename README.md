# 全字库正楷体底本

本分支保存[全字库官方数据集](https://data.gov.tw/dataset/5961)的原始正楷体。文件取自 [Fonts_Kai.zip](https://data.cns11643.gov.tw/opendata/Fonts_Kai.zip) 中的 `TW-Kai.ttf`，只改文件名，不修改内容。

| 字体版本 | 发布日期 | 文件 | SHA-256 |
|---|---|---|---|
| 11512.1 | 2026-12-28 | [TW-Kai-11512.1.ttf](TW-Kai-11512.1.ttf) | `535a4061443e1cc2ef9cb714653d536076aa73d239a391bf8b43d142a99b4724` |

字体版本取自 `name` 表的版本字符串（name ID 5）。发布日期取自官方 [release.txt](https://data.cns11643.gov.tw/opendata/release.txt) 中这一版 `Fonts_Kai.zip` 的更新日期。该压缩包的 SHA-256 为 `adabef0b95ea06cc203c6e6a93fe406f6f8992ff8b910b34b7692ea51f5320b9`。

新增版本时保留历史文件，补充表格，并将相对符号链接 `TW-Kai-latest.ttf` 指向最新版。饮水全楷的构建按提交和带版本号的文件名取用，不跟随该链接。

Copyright (c) 2026 Ministry of Digital Affairs. 本副本选用 [SIL Open Font License 1.1](OFL.txt)。官方数据集提供两种授权，使用者可择一使用。
