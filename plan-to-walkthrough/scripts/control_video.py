#!/usr/bin/env python3
"""Check that an AI-finished clip follows its 3D base: same camera, same time, same edges.

  python3 control_video.py base.mp4 finished.mp4 [--out report.json] [--sheet sheet.jpg]

For each sampled frame of the finished clip it finds the base frame whose edges match best
(within +-1 s). A clip that follows the camera matches the same instant; a clip that lags
or invents matches another one, or none.
Exit 0 = follows, 1 = does not. Needs ffmpeg, numpy, Pillow.
"""
import argparse, json, subprocess, sys
import numpy as np
from PIL import Image

W, H, FPS = 192, 108, 12
MAX_LAG = 0.25      # seconds
MIN_SCORE = 0.30    # edge correlation at the same instant
MAX_BAD = 0.05      # share of the clip allowed outside those limits


def frames(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},scale={W}:{H}",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)


def blur(a):
    for ax in (1, 2):
        a = (np.roll(a, 1, ax) + 2 * a + np.roll(a, -1, ax)) / 4
    return a


def edges(f):
    # log first: a relit clip keeps its edges even if exposure changes
    f = blur(np.log1p(f))
    gy, gx = np.gradient(f, axis=(1, 2))
    e = blur(blur(np.sqrt(gx * gx + gy * gy))).reshape(len(f), -1)
    e -= e.mean(1, keepdims=True)
    return e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base"); ap.add_argument("finished")
    ap.add_argument("--out"); ap.add_argument("--sheet")
    a = ap.parse_args()
    A, B = frames(a.base), frames(a.finished)
    n = min(len(A), len(B))
    S = edges(B[:n]) @ edges(A[:n]).T
    rows = []
    for i in range(n):
        lo, hi = max(0, i - FPS), min(n, i + FPS + 1)
        j = lo + int(np.argmax(S[i, lo:hi]))
        # a still camera matches many instants equally well: only count a lag that clearly wins
        lag = (i - j) / FPS if S[i, j] - S[i, i] > 0.03 else 0.0
        rows.append(dict(t=round(i / FPS, 2), lag=round(lag, 2), score=round(float(S[i, i]), 3), best=round(float(S[i, j]), 3)))
    bad = [r for r in rows if abs(r["lag"]) > MAX_LAG or r["score"] < MIN_SCORE]
    ok = len(bad) <= MAX_BAD * n
    rep = dict(ok=ok, seconds=round(n / FPS, 2), bad_share=round(len(bad) / n, 3),
               max_lag=max((abs(r["lag"]) for r in rows), default=0),
               mean_score=round(float(np.mean([r["score"] for r in rows])), 3),
               bad_times=[r["t"] for r in bad], frames=rows)
    late = sum(abs(r["lag"]) > MAX_LAG for r in rows) / n
    rep["late_share"] = round(late, 3)
    rep["changed_share"] = round(sum(r["score"] < MIN_SCORE for r in rows) / n, 3)
    print(f"{'OK  ' if ok else 'FAIL'} {rep['seconds']} s  outside limits {rep['bad_share']*100:.0f}%  "
          f"(late {late*100:.0f}%, picture changed {rep['changed_share']*100:.0f}%)  max lag {rep['max_lag']} s  mean score {rep['mean_score']}")
    if bad:
        print("  bad from", bad[0]["t"], "to", bad[-1]["t"], "s:", " ".join(str(r["t"]) for r in bad[:24]))
    if a.out:
        json.dump(rep, open(a.out, "w"), indent=1)
    if a.sheet:
        idx = np.linspace(0, n - 1, 8).astype(int)
        im = Image.new("L", (W * 8, H * 2))
        for k, i in enumerate(idx):
            im.paste(Image.fromarray(A[i].astype(np.uint8)), (k * W, 0))
            im.paste(Image.fromarray(B[i].astype(np.uint8)), (k * W, H))
        im.save(a.sheet, quality=88)
    sys.exit(0 if ok else 1)


main()
