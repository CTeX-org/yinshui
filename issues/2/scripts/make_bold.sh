#!/bin/sh
# Make an emboldened copy of a TrueType font: FontForge computes the outlines, fontTools puts them into the font.
# usage: make_bold.sh REGULAR.ttf BOLD.ttf AMOUNT [quadratic|cubic]
# Needs docker with the image yinshui-hinting (FontForge 20230101) and python3 with fontTools.
# One process; prints the time FontForge took and how many internal errors it reported.
set -e
regular=$(realpath "$1")
bold=$(realpath -m "$2")
amount=$3
curves=${4:-cubic}
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d "$(dirname "$bold")/.embolden.XXXXXX")
cp "$regular" "$tmp/in.ttf"
docker run --rm --cpus 1 -v "$tmp":/t -v "$here":/s:ro yinshui-hinting \
  nice -n 10 fontforge -quiet -lang=py -script /s/embolden.py /t/in.ttf /t/out.jsonl "$amount" "$curves" \
  > "$tmp/log" 2>&1
echo "FontForge internal errors: $(grep -c 'Internal Error' "$tmp/log" || true)"
python3 "$here/transplant.py" "$regular" "$tmp/out.jsonl" "$bold"
# Glyphs that came out with a spike are tried again on the other kind of curves.
python3 "$here/spikes.py" "$regular" "$bold" "$amount" --list 0 --gids "$tmp/gids"
if [ -s "$tmp/gids" ]; then
  case $curves in cubic) other=quadratic ;; *) other=cubic ;; esac
  docker run --rm --cpus 1 -v "$tmp":/t -v "$here":/s:ro yinshui-hinting \
    nice -n 10 fontforge -quiet -lang=py -script /s/embolden.py /t/in.ttf /t/retry.jsonl "$amount" $other \
    "$(cat "$tmp/gids")" > "$tmp/log2" 2>&1
  python3 "$here/transplant.py" "$regular" "$tmp/out.jsonl" "$bold" "$tmp/retry.jsonl"
  python3 "$here/spikes.py" "$regular" "$bold" "$amount" --list 0
fi
rm -rf "$tmp"
