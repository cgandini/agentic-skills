#!/bin/bash
# usage: new-story.sh <brand> <week> <key> [source-id]  -> scaffolds weeks/<week>/pieces/<brand>/_stories/<key>/{story.cjs,story.json}
set -e
S="$(cd "$(dirname "$0")" && pwd)"; . "$S/config.sh"
REDES="${REDES:-${SOCIAL_OPS_HOME:?Falta SOCIAL_OPS_HOME: exportá la ruta de tu carpeta de trabajo (la que tiene config.json y brands/)}}"
brand=$1; week=$2; key=$3
[ -n "$key" ] || { echo "usage: new-story.sh <brand> <week> <key> [source-id]"; exit 2; }
# Names go into paths and into sed: only lowercase letters, digits and hyphens (week: YYYY-Www).
valid() { [[ "$1" =~ ^[a-z0-9][a-z0-9-]*$ ]]; }
valid "$brand" || { echo "brand '$brand' no es válido: solo minúsculas, números y guiones"; exit 2; }
valid "$key" || { echo "key '$key' no es válido: solo minúsculas, números y guiones"; exit 2; }
[[ "$week" =~ ^[0-9]{4}-W[0-9]{2}$ ]] || { echo "week '$week' no es válida: tiene que ser AAAA-Wss, por ejemplo 2026-W48"; exit 2; }
cfg="$REDES/brands/$brand/stories.json"
[ -f "$cfg" ] || { echo "No existe $cfg. Copiá stories.example.json de la skill a esa ruta y completalo."; exit 1; }
python3 -c 'import sys;sys.path.insert(0,sys.argv[1]);from sv_config import check_complete;check_complete(sys.argv[2])' "$S" "$cfg"
status=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["status"])' "$cfg")
case "$status" in ready) ;; *) echo "El status de $cfg es '$status': completá lo que falta y poné \"status\": \"ready\"."; exit 1;; esac
src=${4:-$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sources"][0]["id"])' "$cfg")}
[[ "$src" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "source id '$src' no es válido: solo letras, números, guiones y guiones bajos"; exit 2; }
D="$REDES/weeks/$week/pieces/$brand/_stories/$key"
[ ! -e "$D/story.cjs" ] || { echo "$D/story.cjs exists, not overwriting"; exit 1; }
mkdir -p "$D"
mdir=$(sv_path music.dir); track=$(ls "$mdir" 2>/dev/null | grep -iE '\.(mp3|m4a|wav|ogg|flac|aac)$' | head -1 | sed -E 's/\.[^.]+$//'); track=${track:-mi-pista}
track=$(printf '%s' "$track" | sed -e 's/[\\|&]/\\&/g')   # escaped for the sed replacement below
sed -e "s/__BRAND__/$brand/g" -e "s/__KEY__/$key/g" -e "s/__SOURCE__/$src/g" "$S/template/story.cjs" > "$D/story.cjs"
sed -e "s/__BRAND__/$brand/g" -e "s/__KEY__/$key/g" -e "s/__SOURCE__/$src/g" -e "s/__WEEK__/$week/g" -e "s|__TRACK__|$track|g" "$S/template/story.json" > "$D/story.json"
echo "$D"
