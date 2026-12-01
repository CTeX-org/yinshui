#!/bin/sh
# Open PDFs in Chromium and in Firefox under Xvfb (96 dpi, scale factor 1, zoom 100%) and save the screen.
# usage: browsers.sh NAME...      opens /w/pdf/NAME.pdf, writes /w/png/chromium-NAME.png and /w/png/firefox-NAME.png
# Runs inside the image built from docker/browsers.Dockerfile of issues/1, with the work directory mounted at /w.
export DISPLAY=:99
Xvfb :99 -screen 0 1100x700x24 -dpi 96 >/dev/null 2>&1 &
sleep 2
mkdir -p /w/png
for name in "$@"; do
  chromium --no-sandbox --disable-gpu --disable-dev-shm-usage --no-first-run --user-data-dir=/tmp/c-$name \
    --force-device-scale-factor=1 --window-position=0,0 --window-size=1100,700 --kiosk \
    "file:///w/pdf/$name.pdf#toolbar=0&navpanes=0&zoom=100" >/dev/null 2>&1 &
  pid=$!
  sleep 12
  import -window root /w/png/chromium-$name.png
  kill $pid; sleep 2; pkill -9 chromium 2>/dev/null; sleep 1
  mkdir -p /tmp/f-$name
  cat > /tmp/f-$name/user.js <<'PREFS'
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("browser.aboutwelcome.enabled", false);
user_pref("pdfjs.defaultZoomValue", "100");
user_pref("pdfjs.sidebarViewOnLoad", 0);
user_pref("layout.css.devPixelsPerPx", "1.0");
PREFS
  firefox-esr --no-remote --profile /tmp/f-$name --kiosk "file:///w/pdf/$name.pdf" >/dev/null 2>&1 &
  pid=$!
  sleep 18
  import -window root /w/png/firefox-$name.png
  kill $pid; sleep 2; pkill -9 firefox 2>/dev/null; sleep 1
done
