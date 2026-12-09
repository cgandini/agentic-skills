# Audio

Mix: music bed (`audio.music_volume`, trimmed with a 0.5 s fade in and 3 s fade out) + one soft click per real tap (`audio.click_volume`, `scripts/template/click.mp3`, generated with ffmpeg: see `scripts/template/click-SOURCE.md`). No voice by default; voice is a decision per series.

## Your music
No music ships with this skill. Put tracks you have the right to use (your own, or with a licence that allows it in social posts) in the folder named by `music.dir` in `$WEEKLY_SOCIAL_HOME/config.json` (mp3, m4a, wav, ogg, flac or aac). If `music.dir` is empty or the folder has no audio, `build.py` stops and tells you so. In `story.json`, `music.track` is the file name with or without extension (a part of the name is enough if it is unique) or an absolute path; `music.start` is the second of the track where the clip starts.

## Rotation and log
Log: `music.log` in `config.json` (default `$WEEKLY_SOCIAL_HOME/music-log.csv`; the `MUSIC_LOG` environment variable overrides it). Columns: `date,brand,piece,track,start_s,status`.
1. See what the brand used recently: `grep ",<brand>," "<music.log>" | sort | tail -8`.
2. Pick a track not among the most recent ones for that brand, and not the same as the other stories of the week; vary `start` so the opening differs.
3. finish.sh appends the row (`piece = <week>-<brand>-<key>`, status `pilot`) if the same piece+track+start is not logged. The status stays `pilot` until a person approves the story; the skill never writes `approved`/`scheduled`.

## Loudness
finish.sh measures the raw render's mean volume and applies a gain so the final MP4 hits `audio.target_mean_volume_db` (-27 dB mean is a good starting point for stories). QA: `ffmpeg -i out/<key>.mp4 -af volumedetect -f null -` must read within +-1 dB of the target.
