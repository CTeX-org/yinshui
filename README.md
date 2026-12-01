# gh-assets

本分支是**孤儿分支**（orphan branch），与 `main` 的历史没有共同提交，专门存放 issue 和 PR 讨论里引用的图片，以及生成这些图片的脚本和数据。字体的构建脚本在 `main` 分支，字体文件在 [Releases](https://github.com/CTeX-org/yinshui/releases)。

This is an orphan branch that shares no history with `main`. It holds the images referred to in issues and pull requests, with the scripts and data they were made from.

## 引用格式

```
https://raw.githubusercontent.com/CTeX-org/yinshui/gh-assets/issues/<issue 号>/<文件名>
```

## 目录

- `issues/<issue 号>/`：按 issue 或 PR 的编号归档，每个目录里有一份 `README.md` 说明文件和复现方法。

## 添加文件

```sh
git fetch origin gh-assets
git worktree add --detach ../yinshui-gh-assets origin/gh-assets
cd ../yinshui-gh-assets
# 放入文件后提交
git push origin HEAD:gh-assets
```

提交信息沿用 `main` 的写法，类型用 `chore`，范围用 `assets`。不要把字体文件放进本分支。
