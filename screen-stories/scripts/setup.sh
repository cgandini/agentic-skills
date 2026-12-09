#!/bin/bash
# One-time setup: downloads GSAP 3.15.1 (pinned) from npm into scripts/template/ (it is NOT shipped in this repository).
# GSAP is free to use under the GSAP Standard License (https://gsap.com/standard-license); it is not open source.
set -e
S="$(cd "$(dirname "$0")" && pwd)"; T="$S/template"; . "$S/config.sh"
command -v npm >/dev/null || { sv_msg setup_no_npm; exit 1; }
command -v ffmpeg >/dev/null || sv_msg setup_no_ffmpeg
command -v python3 >/dev/null || sv_msg setup_no_python
if [ ! -f "$T/gsap.min.js" ]; then
  npm install --prefix "$T" gsap@3.15.1 --save-exact --no-audit --no-fund --silent
  cp "$T/node_modules/gsap/dist/gsap.min.js" "$T/gsap.min.js"
fi
[ -f "$T/gsap.min.js" ] && echo "OK: $T/gsap.min.js ($(node -e "console.log(require('$T/node_modules/gsap/package.json').version)" 2>/dev/null || echo gsap))"
sv_msg setup_next
