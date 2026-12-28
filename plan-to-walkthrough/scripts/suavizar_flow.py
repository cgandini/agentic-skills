#!/usr/bin/env python3
"""Remove the small camera skip that Flow ("Edit this video") leaves once per second.

  python3 suavizar_flow.py finished.mp4 smooth.mp4 [--ratio 1.35] [--crf 14]

Flow works in blocks of about 24 frames and drops part of a camera step between blocks, so one
step is up to twice as long as its neighbours. Where the median motion of a step is larger than
--ratio times the mean of its neighbours, this adds one motion-compensated frame in between.
Prints every step it filled. Drops the audio. Needs ffmpeg, numpy, opencv.
"""
import argparse, subprocess
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--ratio', type=float, default=1.35); ap.add_argument('--crf', default='14')
a = ap.parse_args()
cap = cv2.VideoCapture(a.src); fps = cap.get(cv2.CAP_PROP_FPS); fr = []
while True:
    ok, f = cap.read()
    if not ok: break
    fr.append(f)
h, w = fr[0].shape[:2]
gr = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in fr]
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def motion(i, j): return dis.calc(gr[i], gr[j], None)
small = [cv2.resize(g, (480, round(480 * h / w)), interpolation=cv2.INTER_AREA) for g in gr]
fast = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
def step(i):  # median motion in full-size pixels, measured on small frames
    return float(np.median(np.linalg.norm(fast.calc(small[i], small[i + 1], None), axis=2))) * w / 480
m = [step(i) for i in range(len(fr) - 1)]
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
def middle(i):
    f, b = motion(i, i + 1), motion(i + 1, i)
    p = cv2.remap(fr[i], xx - f[..., 0] / 2, yy - f[..., 1] / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    q = cv2.remap(fr[i + 1], xx - b[..., 0] / 2, yy - b[..., 1] / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(p, .5, q, .5, 0)
out, filled = [], []
for i, f in enumerate(fr):
    out.append(f)
    if 0 < i < len(m) - 1:
        near = (m[i - 1] + m[i + 1]) / 2
        if m[i] > a.ratio * near and m[i] - near > 1:
            out.append(middle(i)); filled.append((i + 1, round(m[i], 1), round(near, 1)))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'slow', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.dst], stdin=subprocess.PIPE)
for f in out: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait()
print(f'{len(fr)} frames in, {len(out)} out, {len(out)/fps:.2f} s. Filled (frame, step px, neighbours px): {filled}')
