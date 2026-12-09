#!/bin/bash
# usage: new-story.sh <brand> <week> <key> [source-id]  -> scaffolds weeks/<week>/pieces/<brand>/_stories/<key>/{story.cjs,story.json}
# story.json sample texts: Spanish (template/story.json) when the brand's "language" in stories.json starts with "es", English (template/story.en.json) otherwise.
set -e
S="$(cd "$(dirname "$0")" && pwd)"; . "$S/config.sh"
sv_home || exit 1
brand=$1; week=$2; key=$3
[ -n "$key" ] || { sv_msg new_story_usage; exit 2; }
# Names go into paths and into sed: only lowercase letters, digits and hyphens (week: YYYY-Www).
valid() { [[ "$1" =~ ^[a-z0-9][a-z0-9-]*$ ]]; }
valid "$brand" || { sv_msg invalid_brand "$brand"; exit 2; }
valid "$key" || { sv_msg invalid_key "$key"; exit 2; }
[[ "$week" =~ ^[0-9]{4}-W[0-9]{2}$ ]] || { sv_msg invalid_week "$week"; exit 2; }
cfg="$REDES/brands/$brand/stories.json"
[ -f "$cfg" ] || { sv_msg brand_cfg_missing "$cfg"; exit 1; }
python3 -c 'import sys;sys.path.insert(0,sys.argv[1]);from sv_config import check_complete;check_complete(sys.argv[2])' "$S" "$cfg"
status=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["status"])' "$cfg")
case "$status" in ready) ;; *) sv_msg status_not_ready "$cfg" "$status"; exit 1;; esac
src=${4:-$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sources"][0]["id"])' "$cfg")}
[[ "$src" =~ ^[A-Za-z0-9_-]+$ ]] || { sv_msg invalid_source "$src"; exit 2; }
D="$REDES/weeks/$week/pieces/$brand/_stories/$key"
[ ! -e "$D/story.cjs" ] || { sv_msg story_exists "$D/story.cjs"; exit 1; }
mkdir -p "$D"
mdir=$(sv_path music.dir); track=$(ls "$mdir" 2>/dev/null | grep -iE '\.(mp3|m4a|wav|ogg|flac|aac)$' | head -1 | sed -E 's/\.[^.]+$//'); track=${track:-my-track}
track=$(printf '%s' "$track" | sed -e 's/[\\|&]/\\&/g')   # escaped for the sed replacement below
blang=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1])).get("language",""))' "$cfg")
tpl="$S/template/story.en.json"; case "$blang" in es*|ES*|Es*) tpl="$S/template/story.json";; esac
sed -e "s/__BRAND__/$brand/g" -e "s/__KEY__/$key/g" -e "s/__SOURCE__/$src/g" "$S/template/story.cjs" > "$D/story.cjs"
sed -e "s/__BRAND__/$brand/g" -e "s/__KEY__/$key/g" -e "s/__SOURCE__/$src/g" -e "s/__WEEK__/$week/g" -e "s|__TRACK__|$track|g" "$tpl" > "$D/story.json"
echo "$D"
