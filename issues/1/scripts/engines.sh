#!/bin/sh
# Compile the five-engine test of CTeX-org/ctex-kit#1131 (gh-assets of ctex-kit, issues/1131/engine/) twice:
# with the released fonts, and with YinshuiSong-Regular.ttf replaced by its Chlorophytum-hinted version.
# usage: engines.sh DIR...   each DIR holds engine.tex, the fontset files and the six fonts.
# Prints the time of the second run and the size of the PDF.
for dir in "$@"; do
  (
    cd "$dir" || exit 1
    for engine in pdflatex latex uplatex xelatex lualatex; do
      for pass in 1 2; do
        start=$(date +%s.%N)
        $engine -interaction=batchmode -jobname=engine-$engine \
          "\def\FS{yinshui}\def\ENG{$engine}\input{engine}" >/dev/null 2>&1 || echo "FAILED: $engine"
        case $engine in latex | uplatex) dvipdfmx -q engine-$engine.dvi 2>/dev/null ;; esac
        end=$(date +%s.%N)
      done
      printf '%-6s %-9s %5.1f s %8d B\n' "$(basename "$dir")" $engine "$(echo "$end - $start" | bc)" \
        "$(stat -c %s engine-$engine.pdf)"
    done
  )
done
