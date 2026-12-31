# GB 2312 内待修的结构差异

这份清单是修订前的记录。后来把 GB 2312 的 6,763 字全部对照了一遍，共修订 529 字，见 [gb-forms](../gb-forms/README.md)。清单里的「赢」底本已合大陆写法，没有改动，其余 36 字都已修订。

[议题 #8](https://github.com/CTeX-org/yinshui/issues/8) 的补充清单：GB 2312 内还有 37 个字，饮水全楷的部件写法与大陆字形不同，尚未修订。清单是目前查到的，不保证完整。

- [对照图](structure.png)：每格从左到右为饮水全楷、饮水文楷和饮水宋体，格子上方写明差异所在。文楷和宋体只用来核对结构。
- [逐字索引](characters.tsv)：码位、差异、此前的记录和 [CJKVI IDS](https://github.com/cjkvi/cjkvi-ids/blob/86b4d16159f0079437870408f0ca186e529015db/ids.txt) 分解，顺序与对照图相同。IDS 后的 G、T 表示大陆和台湾的分解。

## 怎样查到的

Noto 的宋体、黑体给大陆和台湾字体分配同一字形时，原来的比对会显示「相同」。简化字在台湾字体里常直接借用大陆字形，所以这个结果不能说明底本合乎大陆写法。这次改为逐字递归展开 IDS 的 G、T 分解，取两地不同的 GB 2312 字，再与大陆楷体逐字对照。「归」没有被分解数据标出，是对照「师」时发现的。

「原记录」一列说明每个字此前在哪里：

- 未列入：13 字，既不在审查表，也不在 #8 的候选里。
- #8 的 285 字：6 字，看图时漏掉了。
- 审查表：18 字，审查时没有看出这里列的差异。

## 复现

字体取自 [`630b0d3`](https://github.com/CTeX-org/yinshui/commit/630b0d332828ee54361210a35d5060b796b88a85) 的 `python build.py`，这 37 字与 [#7 合并版](https://github.com/CTeX-org/yinshui/commit/39c0664c7ce8905f03bb2ccbdbf9e57acb9de3c8)相同。制图使用 Pillow 13.0.0。

```sh
python -I sheet.py "$new/dist" proof
```
