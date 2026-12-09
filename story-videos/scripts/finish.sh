#!/bin/bash
# usage: finish.sh <brand> <week> <key>   |   finish.sh <story-folder>
# out/<key>.raw.mp4 -> out/<key>.mp4 (H.264 + AAC, loudness matched to the brand's target_mean_volume_db, poster baked into frame 0)
# + out/<key>-poster.jpg, and one row in redes/music-log.csv (status pilot) if the piece is not logged yet.
set -e
S="$(cd "$(dirname "$0")" && pwd)"
if [ -d "$1" ]; then D=$(cd "$1" && pwd); else D=$(python3 "$S/build.py" --where "$1" "$2" "$3"); fi
key=$(basename "$D"); . "$S/config.sh"; REDES="${REDES:-${SOCIAL_OPS_HOME:?Falta SOCIAL_OPS_HOME: exportá la ruta de tu carpeta de trabajo (la que tiene config.json y brands/)}}"
read -r brand target ps track start < <(python3 - "$D" "$REDES" <<'PY'
import json,sys
D,R=sys.argv[1:]; s=json.load(open(f'{D}/story.json')); c=json.load(open(f'{R}/brands/{s["brand"]}/stories.json'))
print(s['brand'],c['audio']['target_mean_volume_db'],s.get('poster_s',2.5),s['music']['track'],s['music']['start'])
PY
)
raw="$D/out/$key.raw.mp4"
mean=$(ffmpeg -i "$raw" -af volumedetect -f null - 2>&1 | grep mean_volume | sed 's/.*mean_volume: \(.*\) dB/\1/')
gain=$(python3 -c "print(round($target-($mean),2))")
echo "raw mean $mean dB -> gain $gain dB (target $target)"
# poster baked into frame 0: the grid/preview shows a designed frame instead of the first (often blank) frame
ffmpeg -loglevel error -y -ss "$ps" -i "$raw" -frames:v 1 -q:v 2 "$D/out/$key-poster.jpg"
ffmpeg -loglevel error -y -i "$raw" -i "$D/out/$key-poster.jpg" -filter_complex "[0:v][1:v]overlay=0:0:enable='eq(n,0)'[v]" -map "[v]" -map 0:a -af "volume=${gain}dB" -c:v libx264 -crf 17 -preset slow -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -movflags +faststart "$D/out/$key.mp4"
ffmpeg -i "$D/out/$key.mp4" -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
ffmpeg -i "$D/out/$key.mp4" -af ebur128=peak=true -f null - 2>&1 | grep -A12 Summary | grep "I:" || true
# music log (status pilot until the owner approves; the skill never marks approved)
week=$(echo "$D" | sed -E 's#.*/weeks/([^/]+)/.*#\1#')
LOG="${MUSIC_LOG:-$(sv_path music.log)}"; LOG="${LOG:-$REDES/music-log.csv}"
python3 - "$LOG" "$brand" "$week-$brand-$key" "$track" "$start" <<'PY'
import sys,csv,datetime
f,brand,piece,track,start=sys.argv[1:]
import os
os.makedirs(os.path.dirname(os.path.abspath(f)),exist_ok=True)
if not os.path.exists(f): open(f,'w').write('date,brand,piece,track,start_s,status\n')
rows=list(csv.reader(open(f)))
if any(len(r)>2 and r[2]==piece and r[3]==track and r[4]==start for r in rows): print('music-log: already logged'); sys.exit()
open(f,'a').write(f'{datetime.date.today()},{brand},{piece},{track},{start},pilot\n'); print('music-log: appended',piece,track,start)
PY
