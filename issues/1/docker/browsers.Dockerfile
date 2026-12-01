FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium firefox-esr xvfb xauth x11-apps imagemagick xdotool ca-certificates python3-minimal && rm -rf /var/lib/apt/lists/*
