#!/bin/bash
# usage: render.sh <brand> <week> <key> [draft|delivery]   |   render.sh <story-folder> [draft|delivery]
# build.py + `npx hyperframes@0.10.25 render` -> <story>/out/<key>.raw.mp4, one render at a time on this machine (lock dir below).
# Stale lock (a crash left it behind): the lock holds a pid file; if that pid is not alive the lock is taken over automatically.
# Lock location: ${TMPDIR:-/tmp}/screen-stories-render.lock
# Manual recovery: `ls -la "${TMPDIR:-/tmp}/screen-stories-render.lock"; cat "${TMPDIR:-/tmp}/screen-stories-render.lock/pid"; kill -0 <pid>`; if dead: `rm -rf "${TMPDIR:-/tmp}/screen-stories-render.lock"`.
set -e
S="$(cd "$(dirname "$0")" && pwd)"
if [ -d "$1" ]; then D=$(cd "$1" && pwd); q=${2:-delivery}; else D=$(python3 "$S/build.py" --where "$1" "$2" "$3"); q=${4:-delivery}; fi
key=$(basename "$D"); LOCK="${TMPDIR:-/tmp}"; LOCK="${LOCK%/}/screen-stories-render.lock"
mkdir -p "$D/out"
python3 "$S/build.py" "$D"
cd "$D/build"
while ! mkdir "$LOCK" 2>/dev/null; do
  pid=$(cat "$LOCK/pid" 2>/dev/null || true)
  if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then echo "stale lock (pid $pid dead): taking over"; rm -rf "$LOCK"; continue; fi
  sleep 5
done
echo $$ > "$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT
set +e
npx -y hyperframes@0.10.25 render --quality "$q" --output "$D/out/$key.raw.mp4"
exit $?
