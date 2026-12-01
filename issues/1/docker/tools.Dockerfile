FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends fontforge-nox python3-fontforge ttfautohint python3-fonttools && rm -rf /var/lib/apt/lists/*
