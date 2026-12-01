#!/bin/sh
# Open the XeLaTeX test PDFs in Chromium and in Firefox under Xvfb (96 dpi, scale factor 1, zoom 100%)
# and save the screen. Runs inside the image built from docker/browsers.Dockerfile, with work/ mounted at /w.
export DISPLAY=:99
Xvfb :99 -screen 0 1100x1300x24 -dpi 96 >/dev/null 2>&1 &
sleep 2
mkdir -p /w/png
for v in "$@"; do
  chromium --no-sandbox --disable-gpu --disable-dev-shm-usage --no-first-run --user-data-dir=/tmp/c-$v \
    --disable-lcd-text --force-device-scale-factor=1 --window-position=0,0 --window-size=1100,1300 --kiosk \
    "file:///w/pdf/xelatex-Song-$v.pdf#toolbar=0&navpanes=0&zoom=100" >/dev/null 2>&1 &
  pid=$!
  sleep 12
  import -window root /w/png/chromium-Song-$v.png
  kill $pid; sleep 2; pkill -9 chromium 2>/dev/null; sleep 1
  mkdir -p /tmp/f-$v
  cat > /tmp/f-$v/user.js <<'PREFS'
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("browser.aboutwelcome.enabled", false);
user_pref("pdfjs.defaultZoomValue", "100");
user_pref("pdfjs.sidebarViewOnLoad", 0);
user_pref("layout.css.devPixelsPerPx", "1.0");
PREFS
  firefox-esr --no-remote --profile /tmp/f-$v --kiosk "file:///w/pdf/xelatex-Song-$v.pdf" >/dev/null 2>&1 &
  pid=$!
  sleep 18
  import -window root /w/png/firefox-Song-$v.png
  kill $pid; sleep 2; pkill -9 firefox 2>/dev/null; sleep 1
done
