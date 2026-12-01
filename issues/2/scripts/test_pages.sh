#!/bin/sh
# Set up the directory in which the test pages are typeset, and typeset them.
# usage: test_pages.sh YINSHUI_DIR BOLD_DIR
#   YINSHUI_DIR  the six fonts of release 0.130
#   BOLD_DIR     YinshuiWenKai-Bold.ttf and YinshuiZhuqueFang-Bold.ttf, written by make_bold.sh
# The fontset files come from the gh-assets branch of ctex-kit, issues/1131/engine/.
set -e
yinshui=$(cd "$1" && pwd)
bold=$(cd "$2" && pwd)
here=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$here/work"
cd "$here/work"
base=https://raw.githubusercontent.com/CTeX-org/ctex-kit/gh-assets/issues/1131/engine
for file in ctex-fontset-yinshui.def ctex-zhmap-yinshui.tex ctexspa-yinshui.def; do
  [ -f $file ] || curl -sfLO $base/$file
done
ln -sf "$yinshui"/Yinshui*.ttf "$bold"/Yinshui*-Bold.ttf .
ln -sf ../tex/*.tex .
../scripts/typeset.sh line text
