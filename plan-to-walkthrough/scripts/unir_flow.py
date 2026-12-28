#!/usr/bin/env python3
"""Join the pieces of one take that came back from Flow, without a cut.
  unir_flow.py --entrada DIR --tramos 0:a.mp4 336-500:b.mp4 ... --png DIR [--rango A:B] [--detalle 0.5] [--cruce 24]
DIR holds the frames that were sent (0000.png, light already fixed with luz_fija.py); each piece starts at the frame written before its name
(336-500 = use it only up to frame 499).
Every finished frame is (1) moved back onto the frame that was sent (Flow drops part of a camera step now and then), (2) given its light and colour,
measured wide, so all the pieces share one light, (3) given back part of the fine grain, (4) checked: where Flow moved or
invented something, the frame that was sent stays, and (5) faded into the next piece where they overlap.
Prints how much each piece moved, its difference of light, and how different the two pieces are at each join."""
import argparse, os, sys
from concurrent.futures import ThreadPoolExecutor
from collections import deque
import cv2, numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--entrada', required=True); ap.add_argument('--tramos', nargs='+', required=True); ap.add_argument('--png', required=True); ap.add_argument('--rango', default=''); ap.add_argument('--pases', default='', help='exact depth per frame (pases.py): on lake, sky, hills and plants only the wide light is matched, so what Flow cleaned stays clean')
ap.add_argument('--detalle', type=float, default=.5); ap.add_argument('--cruce', type=int, default=24); ap.add_argument('--enviado', default='', help='folder with the frames really sent to Flow, if --entrada was corrected afterwards: what changed between the two does not come from Flow'); ap.add_argument('--tolera', type=float, default=.25, help='difference from the frame that was sent (natural log of the light) above which the sent frame stays'); ap.add_argument('--hilos', type=int, default=4); ap.add_argument('--borde', type=int, default=2, help='frames at the end of a piece that are not used')
a = ap.parse_args(); cv2.setNumThreads(1); os.makedirs(a.png, exist_ok=True)
TR = []
for t in a.tramos:
    i, v = t.split(':', 1); i, _, fin = i.partition('-'); c = cv2.VideoCapture(v); n = int(c.get(7)); assert n, f'cannot read {v}'; TR.append((int(i), min(n, int(fin) - int(i)) if fin else n, v))
TR.sort(); FIN = max(i + n for i, n, _ in TR); A, B = (int(x) for x in a.rango.split(':')) if a.rango else (TR[0][0], FIN)


def peso(j, t):                                         # share of piece j at frame t: a smooth fade in the last --cruce frames of the overlap
    i, n, _ = TR[j]; p = 1.0
    if not i <= t < i + n: return 0.0
    if j and t < TR[j - 1][0] + TR[j - 1][1]: p = min(p, sube(j, t))
    if j + 1 < len(TR) and t >= TR[j + 1][0]: p = min(p, 1 - sube(j + 1, t))
    return p


def sube(j, t):
    ini = TR[j][0]; fin = TR[j - 1][0] + TR[j - 1][1] - a.borde; c = min(a.cruce, fin - ini); ini = ini + (fin - ini - c) // 2; x = np.clip((t - ini + .5) / max(c, 1), 0, 1); return float(x * x * (3 - 2 * x))


def lum(im): return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)


def casa(t):                                            # 1 on the house, 0 on lake, sky, hills, plants
    if not a.pases: return None
    d = np.load(os.path.join(a.pases, f'{t:04d}.npz')); m = ((d['k'] == 0) & (d['z'] < 45)).astype(np.float32); return cv2.GaussianBlur(m, (0, 0), 2.5)


def llevar(ent, fl, m, viejo=None):                                 # ent, fl: uint8 full size
    H, W = ent.shape[:2]; dis = cv2.DISOpticalFlow_create(1); g = cv2.resize(lum(ent), (W // 2, H // 2), interpolation=3); f = cv2.resize(lum(fl), (W // 2, H // 2), interpolation=3)
    v = dis.calc(g, f, None); v = cv2.GaussianBlur(np.clip(v, -6, 6), (0, 0), 14); v = cv2.resize(v, (W, H)) * 2; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    fl = cv2.remap(fl, xx + v[..., 0], yy + v[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); e = ent.astype(np.float32)
    q = lambda x: cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA); le, lf = np.log(q(e) + 6), np.log(q(fl) + 6); guia = le.mean(2); d = le - lf; r = 14
    b = lambda x: cv2.blur(x, (2 * r + 1, 2 * r + 1))      # guided filter: the light of a wall does not leak over its edge
    mg = b(guia); vg = b(guia * guia) - mg * mg; C = []
    for k in range(3):
        md = b(d[..., k]); s = (b(guia * d[..., k]) - mg * md) / (vg + .02); C.append(b(s) * guia + b(md - s * mg))
    C = np.dstack(C).astype(np.float32); det = a.detalle
    if m is not None:
        n = 1 - cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(n, (0, 0), 30); an = cv2.GaussianBlur(d * n[..., None], (0, 0), 30) / np.maximum(g, 1e-3)[..., None]; C = C * (1 - n[..., None]) + an * n[..., None]; det = (det * (.4 + .6 * m))[..., None]
    C = np.clip(cv2.resize(C, (W, H), interpolation=cv2.INTER_CUBIC), -.5, .5); sal = np.exp(np.log(fl + 6) + C) - 6
    if a.detalle: sal += det * ((e - cv2.GaussianBlur(e, (0, 0), 1.3)) - (sal - cv2.GaussianBlur(sal, (0, 0), 1.3)))
    y = lambda x: cv2.GaussianBlur(np.log(q(np.clip(x, 0, 255)).mean(2) + 12), (0, 0), 1.5); w = np.clip((np.abs(y(e) - y(sal)) - a.tolera) / a.tolera, 0, 1); w = np.maximum(w, np.clip((np.abs(y(e) - y(viejo.astype(np.float32))) - .1) / .15, 0, 1)) if viejo is not None else w; w = cv2.dilate(w, np.ones((5, 5))); w = cv2.GaussianBlur(w, (0, 0), 2.5)
    mal = float((w > .5).mean()); w = cv2.resize(w, (W, H))[..., None]; sal = sal * (1 - w) + e * w
    return sal, float(np.hypot(v[..., 0], v[..., 1]).mean()), float(np.abs(C).mean()), mal


def uno(t, L):
    ent = cv2.imread(os.path.join(a.entrada, f'{t:04d}.png'))
    if not L: sal = ent.astype(np.float32); inf = []
    else:
        m = casa(t); viejo = cv2.imread(os.path.join(a.enviado, f'{t:04d}.png')) if a.enviado else None; R = [(j, p, *llevar(ent, im, m, viejo)) for j, p, im in L]; s = sum(r[1] for r in R); sal = sum(r[2] * r[1] for r in R) / s; inf = [(r[0], r[3], r[4], r[5], t) for r in R]
        if len(R) == 2: inf.append((-R[1][0], float(np.abs(cv2.GaussianBlur(R[0][2] - R[1][2], (0, 0), 2)).mean()), 0, 0, t))
    cv2.imwrite(os.path.join(a.png, f'{t:04d}.png'), np.clip(sal + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1]); return inf


VID = {}
def leer(j, t):
    if j not in VID: c = cv2.VideoCapture(TR[j][2]); c.set(1, t - TR[j][0]); VID[j] = c
    ok, im = VID[j].read(); assert ok, f'{TR[j][2]} frame {t - TR[j][0]}'; return im


INF = []; cola = deque()
with ThreadPoolExecutor(a.hilos) as ex:
    for t in range(A, B):
        L = []
        for j in range(len(TR)):
            p = peso(j, t)
            if TR[j][0] <= t < TR[j][0] + TR[j][1] and (p > 0 or j in VID): im = leer(j, t); L += [(j, p, im)] if p > 0 else []
        cola.append(ex.submit(uno, t, L))
        if len(cola) > 3 * a.hilos: INF += cola.popleft().result()
    for x in cola: INF += x.result()
for j in range(len(TR)):
    r = [x for x in INF if x[0] == j and x[2]]
    if r: print(f'piece {j} (from {TR[j][0]}): moved {np.mean([x[1] for x in r]):.2f} px (worst {max(x[1] for x in r):.2f}), light {np.mean([x[2] for x in r]):.3f}, sent frame kept in {100 * np.mean([x[3] for x in r]):.1f}% (worst {100 * max(x[3] for x in r):.0f}% at frame {max(r, key=lambda x: x[3])[4]})')
for j in range(1, len(TR)):
    r = [x[1] for x in INF if x[0] == -j and not x[2]]
    if r: print(f'join {j} at {TR[j][0]}: difference {np.mean(r):.1f} of 255 (worst {max(r):.1f})')
