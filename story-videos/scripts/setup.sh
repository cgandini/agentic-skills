#!/bin/bash
# One-time setup: downloads GSAP 3.15.1 (pinned) from npm into scripts/template/ (it is NOT shipped in this repository).
# GSAP is free to use under the GSAP Standard License (https://gsap.com/standard-license); it is not open source.
set -e
S="$(cd "$(dirname "$0")" && pwd)"; T="$S/template"
command -v npm >/dev/null || { echo "Falta npm: instalá Node.js (https://nodejs.org) y volvé a correr setup.sh."; exit 1; }
command -v ffmpeg >/dev/null || echo "Aviso: no encuentro ffmpeg (brew install ffmpeg). Lo vas a necesitar para armar el video."
command -v python3 >/dev/null || echo "Aviso: no encuentro python3."
if [ ! -f "$T/gsap.min.js" ]; then
  npm install --prefix "$T" gsap@3.15.1 --save-exact --no-audit --no-fund --silent
  cp "$T/node_modules/gsap/dist/gsap.min.js" "$T/gsap.min.js"
fi
[ -f "$T/gsap.min.js" ] && echo "OK: $T/gsap.min.js ($(node -e "console.log(require('$T/node_modules/gsap/package.json').version)" 2>/dev/null || echo gsap))"
echo "Siguiente paso: instalá Playwright si no lo tenés (npm i playwright && npx playwright install chromium) y poné la ruta de su node_modules en tools.node_path de config.json."
