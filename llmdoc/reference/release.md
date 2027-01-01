# 打包与发布

## 本地核对

[build.py](../../build.py) 的 `VERSION`、[更新日志](../../CHANGELOG.md) 的英文版本条目和标签 `v<版本号>` 必须对应。完成[字体构建](../architecture/font-build.md)后，在仓库根目录运行：

```sh
python ctan.py notes
python ctan.py pack
```

`notes` 提取本版说明。`pack` 需要 XeLaTeX，依赖见 [TeX Live 包清单](../../.github/tl_packages)。`--fonts` 指定字体来源，`--out` 指定压缩包目录，默认都是 `dist/`。

[ctan.py](../../ctan.py) 的 `pack` 按 `build.FONTS` 检查文件及字体内部版本，填入[手册模板](../../ctan/yinshui.tex)的参数，排版并检查 PDF 嵌入的字体。日期优先取 `SOURCE_DATE_EPOCH`，否则取最近一次提交的 UTC 日期。

`yinshui-<版本号>-ctan.zip` 以 `yinshui/` 为唯一顶层目录。`check_archive` 核对归档。成员来自以下清单，不是整个输出目录：

- `FONTS` 的七个 TTF，以及生成的 `yinshui.tex`、`yinshui.pdf`。
- `PACKAGED_FILES` 指定的[包 README](../../ctan/README.md)、`OFL.txt`、`LICENSE`、`CHANGELOG.md`、`build.py`、`requirements.txt`。
- `PACKAGED_FILES` 还列出 `quankai/` 下的十三个文件：`build.py`、`mainland.py`、`optical.py`、`strokes.tsv`、`extended.tsv`、`feet.tsv`、`moon.tsv`、`rain.tsv`、`grass.tsv`、`dots.tsv`、`candidates.py`、`test_quankai.py` 和 `review.tsv`。`pack` 会检查 `mainland.py` 读取的每张 TSV 表都已列入。压缩包不含校样脚本、样章、`SHA256SUMS` 或 `ctan.py`。

## 从预发布到 CTAN

1. [build 工作流](../../.github/workflows/build.yml)在推送到 `main`、推送 `v*` 标签、PR 或手动触发时构建和打包。CI 用 `python quankai/test_quankai.py --font dist/YinshuiQuanKai-Regular.ttf` 测试正式输出，在 `dist/` 中用 `sha256sum --check SHA256SUMS` 核对摘要，再收集 `dist/`；版本标签还须匹配 `VERSION`，随后用 `dist/*` 创建 GitHub 预发布版。与 CTAN 压缩包不同，这里没有按字体清单筛选文件。
2. [ctan-upload 工作流](../../.github/workflows/ctan-upload.yml)单独手动触发，按标签下载已有 Release 的压缩包，不重新构建。默认 `dry_run` 只做远端校验。`submit` 检查是否已有同版，区分新包与更新，校验失败则停止。
3. 关闭 `dry_run` 时，工作流先检查 `ctan-release` 环境及必需审批人，获批后才上传。成功后将 Release 改为正式版并标为最新。CTAN 仍需人工审核，上传成功不等于已经收录。

本地 `ctan.py submit` 默认也会联网校验，加 `--send` 才提交；本地调用不经过工作流审批，也不会自动修改 GitHub Release。以上是脚本行为，不代表任何版本的远端状态。再次提交前应核对 Release、运行记录及 CTAN 回信。
