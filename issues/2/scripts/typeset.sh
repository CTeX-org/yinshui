#!/bin/sh
# Typeset bold.tex under the five ways of compiling, in each mode that exists for the engine.
# usage: typeset.sh BODY...      run in the directory that holds bold.tex, the fontset files and the fonts
# Writes pdf/<body>-<engine>-<mode>.pdf. One process at a time.
# KAI and FANG in the environment set the width of the fake bold stroke, in hundredths of an em (default 4).
export SOURCE_DATE_EPOCH=1796083200 FORCE_SOURCE_DATE=1
mkdir -p pdf
for body in "$@"; do
  for engine in xelatex lualatex pdflatex latex uplatex; do
    case $engine in xelatex | lualatex) modes="now code file" ;; *) modes="now file" ;; esac
    for mode in $modes; do
      job=$body-$engine-$mode
      $engine -interaction=batchmode -output-directory=pdf -jobname=$job \
        "\def\MODE{$mode}\def\BODY{body-$body}\def\KAI{${KAI:-4}}\def\FANG{${FANG:-4}}\input{bold}" >/dev/null 2>&1 || echo "FAILED: $job"
      case $engine in
        latex | uplatex) dvipdfmx -q -o pdf/$job.pdf pdf/$job.dvi 2>/dev/null || echo "FAILED: dvipdfmx $job" ;;
      esac
    done
  done
done
rm -f pdf/*.aux pdf/*.dvi
