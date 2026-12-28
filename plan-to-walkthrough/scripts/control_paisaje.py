#!/usr/bin/env python3
"""Does the far landscape (hills, water, sky) stay the same while the camera moves? control_luz.py only looks at the house.

  python3 control_paisaje.py --pases passes/C01 --video FRAMES|clip.mp4 [--rango 1828:2307] [--lejos 50] [--hilos 4]

Follows every far point with the exact depth and compares it with itself one second later: colour over wide areas (0-255) and
likeness of the detail (1 = the same). Good: colour under 1.5 and detail over 0.95. Look by eye at the seconds it lists: water that
goes from teal to grey as the camera comes down, or a hill that comes out from behind a pane of glass, are not faults."""
import argparse, os
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
ap = argparse.ArgumentParser(); A = ap.add_argument
A('--pases', required=True); A('--video', required=True); A('--rango', default=''); A('--lejos', type=float, default=50); A('--fps', type=int, default=24); A('--hilos', type=int, default=4)
a = ap.parse_args(); cv2.setNumThreads(1); w, h, INF = 640, 360, 3e4; x, y = np.meshgrid(np.arange(w), np.arange(h)); g = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)
c = np.load(os.path.join(a.pases, 'camara.npz')); O, R, F, esc = c['pos'].astype(float), c['R'].astype(float), np.ravel(c['f']).astype(float), float(c['tam'][0]) / w
t0, t1 = map(int, a.rango.split(':')) if a.rango else (0, len(F)); T = list(range(t0, t1 - a.fps, a.fps // 2)); quiero = sorted(set(T) | {t + a.fps for t in T}); Q = {}
if os.path.isdir(a.video): lee = lambda t: cv2.imread(f'{a.video}/{t:04d}.png')
else:
    v = cv2.VideoCapture(a.video); s = set(quiero)
    for t in range(max(quiero) + 1):
        if not v.grab(): break
        if t in s: Q[t] = cv2.resize(v.retrieve()[1], (w, h), interpolation=cv2.INTER_AREA)
    lee = Q.get


def cuadro(t):
    im = lee(t); q = np.load(f'{a.pases}/{t:04d}.npz'); z, k = (cv2.resize(v, (w, h), interpolation=cv2.INTER_NEAREST) for v in (q['z'].astype(np.float32), q['k'])); z = np.minimum(np.where(k == 7, INF, z), INF)
    m = cv2.erode((((z > a.lejos) | (k == 1) | (k == 7)) & (k != 2) & (k != 3) & (k != 4)).astype(np.uint8), np.ones((5, 5))).astype(np.float32); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    lo = g(im * m[..., None], 8) / np.maximum(g(m, 8), 1e-3)[..., None]; return z, m, lo, g(im - lo, 1)


def par(t):
    z, m, lo, de = cuadro(t); b = t + a.fps
    if m.mean() < .02: return
    X = (np.dstack([(x + .5 - w / 2) * esc / F[t], -(y + .5 - h / 2) * esc / F[t], -np.ones((h, w))]) * z[..., None]) @ R[t].T + O[t]; Y = (X - O[b]) @ R[b]; zz = np.maximum(-Y[..., 2], .01)
    u, v = (Y[..., 0] / zz * F[b] / esc + w / 2 - .5).astype(np.float32), (-Y[..., 1] / zz * F[b] / esc + h / 2 - .5).astype(np.float32); z2, m2, lo2, de2 = cuadro(b)
    ok = (m > 0) & (u > 1) & (u < w - 2) & (v > 1) & (v < h - 2) & (cv2.remap(m2, u, v, 0) > 0)
    if ok.sum() < 2500: return
    return t, float(np.abs(cv2.remap(lo2, u, v, 1) - lo)[ok].mean()), float(np.corrcoef(de[ok].ravel(), cv2.remap(de2, u, v, 1)[ok].ravel())[0, 1])


with ThreadPoolExecutor(a.hilos) as e: r = [v for v in e.map(par, T) if v]
if not r: print('no landscape in this range'); raise SystemExit
mal = [v for v in r if v[1] > 1.5 or v[2] < .95]; print(f'landscape seen in {len(r)} moments: colour median {np.median([v[1] for v in r]):.1f}, detail median {np.median([v[2] for v in r]):.2f} ->', 'OK' if not mal else f'LOOK at {len(mal)}')
for t, l, q in sorted(mal, key=lambda v: -v[1])[:15]: print(f'  second {t / a.fps:5.1f} (frame {t}): colour {l:.1f}, detail {q:.2f}')
