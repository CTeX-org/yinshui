#!/bin/sh
# Make the test fonts in work/fonts/.
# usage: fonts.sh YINSHUI_DIR SOURCE_HAN_DIR
#   YINSHUI_DIR     holds YinshuiSong-Regular.ttf and YinshuiHei-Regular.ttf (release 0.130)
#   SOURCE_HAN_DIR  holds SourceHanSerifSC-Regular.otf (2.003) and SourceHanSansSC-Regular.otf (2.005)
# Needs python3 with fontTools, and docker with the image yinshui-hinting built from docker/tools.Dockerfile.
# JOBS sets the number of processes Chlorophytum may use (default 4). Chlorophytum needs about 45 minutes of
# processor time for each of the two subsets.
set -e
yinshui=$(cd "$1" && pwd)
source_han=$(cd "$2" && pwd)
jobs=${JOBS:-4}
here=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$here/work/fonts"
cd "$here/work"
export SOURCE_DATE_EPOCH=1796083200

python3 ../scripts/subset.py "$yinshui/YinshuiSong-Regular.ttf" fonts/Song-none.ttf
python3 ../scripts/subset.py "$yinshui/YinshuiHei-Regular.ttf" fonts/Hei-none.ttf
python3 ../scripts/subset.py "$source_han/SourceHanSerifSC-Regular.otf" fonts/Song-cff.otf
python3 ../scripts/subset.py "$source_han/SourceHanSansSC-Regular.otf" fonts/Hei-cff.otf
python3 ../scripts/subset.py "$source_han/SourceHanSerifSC-Regular.otf" fonts/Song-cff0.otf nohint
python3 ../scripts/subset.py "$source_han/SourceHanSansSC-Regular.otf" fonts/Hei-cff0.otf nohint

docker run --rm --cpus "$jobs" -v "$here":/w -w /w/chlorophytum node:22-bookworm-slim sh -e -c "
  [ -d node_modules ] || npm ci --ignore-scripts --no-audit --no-fund >/dev/null
  for family in Song Hei; do
    node node_modules/@chlorophytum/cli/bin/_startup hint -c hani.json -h ../work/\$family.cache.gz --jobs $jobs \
      ../work/fonts/\$family-none.ttf ../work/\$family.hint.gz >/dev/null
    node node_modules/@chlorophytum/cli/bin/_startup instruct -c hani.json \
      ../work/fonts/\$family-none.ttf ../work/\$family.hint.gz ../work/fonts/\$family-chl.ttf >/dev/null
  done"

for family in Song Hei; do
  docker run --rm -v "$here":/w -w /w/work yinshui-hinting \
    ttfautohint -n fonts/$family-none.ttf fonts/$family-tta.ttf
  docker run --rm -v "$here":/w -w /w/work yinshui-hinting \
    fontforge -quiet -lang=py -script ../scripts/ff_instr.py fonts/$family-cff.otf fonts/$family-ffi.ttf 2>/dev/null
  python3 ../scripts/variants.py fonts $family
done
ls -l fonts
