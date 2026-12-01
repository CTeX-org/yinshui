#!/bin/sh
# Typeset test.tex with every test font under XeLaTeX and LuaLaTeX. Run in work/, which holds fonts/.
export SOURCE_DATE_EPOCH=1796083200 FORCE_SOURCE_DATE=1
mkdir -p pdf
for engine in xelatex lualatex; do
  for font in fonts/*.ttf fonts/*.otf; do
    name=$(basename "${font%.*}")
    $engine -interaction=batchmode -output-directory=pdf -jobname="$engine-$name" \
      "\def\FONT{$(basename "$font")}\input{../test}" >/dev/null 2>&1 || echo "FAILED: $engine $name"
  done
done
rm -f pdf/*.aux pdf/*.log
