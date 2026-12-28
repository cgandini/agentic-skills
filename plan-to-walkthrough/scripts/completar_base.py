#!/usr/bin/env python3
"""Fill in the base frames that were not rendered, from the rendered ones next to them, with the exact depth of every frame.

    python3 completar_base.py --pases <pases/C01> --base <frames rendered every Nth> --out <folder with all of them> [--probar <folder with the true frames>]

No motion is guessed: every pixel is a known point of the model, looked up in the rendered frame before and in the one after. Rendering 1 of
every 4 frames costs a quarter of the time. The rendered frames are copied as they are. Moving parts (kind 3) follow moviles.npz.
"""
import argparse, glob, os, shutil, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('--pases', required=True); ap.add_argument('--base', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--probar', default='', help='folder with every true frame: prints the error instead of trusting it'); ap.add_argument('--cada', type=int, default=0, help='with --probar: pretend only every Nth frame was rendered')
ap.add_argument('--rango', default=''); ap.add_argument('--hilos', type=int, default=6); a = ap.parse_args(); cv2.setNumThreads(1)
c = np.load(a.pases + '/camara.npz'); POS, ROT, FOC = c['pos'], c['R'], np.ravel(c['f']).astype(float); w, h = (int(v) for v in c['tam']); n = len(POS)
foco = lambda t: float(FOC[min(t, len(FOC) - 1)]); mo = a.pases + '/moviles.npz'; MOV = np.load(mo)['loc'] if os.path.exists(mo) else np.full((n, 3), np.nan)
hay = np.array(sorted(int(os.path.basename(f)[:4]) for f in glob.glob(a.base + '/[0-9]*.png'))); hay = hay[hay % a.cada == 0] if a.cada else hay
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); os.makedirs(a.out, exist_ok=True)


def pase(t):
    d = np.load(f'{a.pases}/{t:04d}.npz'); return d['z'], d['k']


def limpio(z, k):                               # 0 on the outlines: there a pixel mixes two surfaces, and carried to another frame it draws a thin line beside them
    i = 1 / np.minimum(z, 60.).astype(np.float32); K = np.ones((3, 3), np.uint8); c = (k == 7).astype(np.uint8)
    i0 = cv2.dilate(i, K); pend = np.minimum(np.abs(i - np.roll(i, 1, 1)), np.abs(i - np.roll(i, -1, 1))) + np.minimum(np.abs(i - np.roll(i, 1, 0)), np.abs(i - np.roll(i, -1, 0)))
    return 1 - cv2.dilate((((i0 - cv2.erode(i, K)) / i0 > .06 + 4 * pend / i) | (cv2.dilate(c, K) != cv2.erode(c, K))).astype(np.uint8), K).astype(np.float32)


def hacer(t):
    dst = f'{a.out}/{t:04d}.png'
    if t in hay:
        if not a.probar: shutil.copyfile(f'{a.base}/{t:04d}.png', dst)
        return None
    i = int(np.searchsorted(hay, t)); vec = [int(hay[j]) for j in (i - 1, i, i - 2, i + 1) if 0 <= j < len(hay)]; z, kd = pase(t); F = foco(t)
    D = np.dstack([(xx + .5 - w / 2) / F, -(yy + .5 - h / 2) / F, -np.ones_like(xx)]); P = POS[t] + (D * z[..., None]) @ ROT[t].T; mov = kd == 3
    num = np.zeros((h, w, 3)); den = np.zeros((h, w)); flojo = np.zeros((h, w, 3)); dflojo = np.zeros((h, w)); hueco = abs(vec[0] - (vec[1] if len(vec) > 1 else vec[0])) or 1
    for m, k in enumerate(vec):
        if m > 1 and (den > .02).all(): break
        Q = P + np.where(mov[..., None], np.nan_to_num(MOV[k] - MOV[t], nan=1e6), 0) if mov.any() else P
        q = (Q - POS[k]) @ ROT[k]; d = np.maximum(-q[..., 2], .03); f = foco(k); zk, ck = pase(k); im = cv2.imread(f'{a.base}/{k:04d}.png').astype(np.float32)
        u = (f * q[..., 0] / d + w / 2 - .5).astype(np.float32); v = (-f * q[..., 1] / d + h / 2 - .5).astype(np.float32)
        s = cv2.remap(im, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); den_ = (u > 0) & (v > 0) & (u < w - 1) & (v < h - 1) & (-q[..., 2] > .03)
        e = np.full((h, w), 9., np.float32)     # the nearest depth in the 3x3 around: outlines are one pixel off between two frames
        for dx, dy in ((0, 0), (.7, 0), (-.7, 0), (0, .7), (0, -.7)): e = np.minimum(e, np.abs(d / np.maximum(cv2.remap(zk, u + dx, v + dy, 0, borderMode=cv2.BORDER_REPLICATE), 1e-3) - 1))
        ig = cv2.remap(ck, u, v, 0, borderMode=cv2.BORDER_REPLICATE) == kd; lejos = (z > 60) & (cv2.remap(zk, u, v, 0, borderMode=cv2.BORDER_REPLICATE) > 40)      # far land: its depth is loose, but the other frame must see far land there too, not a window post in front of it
        p = np.where(den_ & ((e < .03) | (lejos & ig)), 1.0, 0) * np.where(ig, 1, .3) * np.maximum(cv2.remap(limpio(zk, ck), u, v, 1, borderMode=cv2.BORDER_REPLICATE), .004); p = cv2.GaussianBlur(p.astype(np.float32), (3, 3), 0) * (p > 0)
        p = p * (max(1 - abs(t - k) / hueco, .02) if m < 2 else .001); num += s * p[..., None]; den += p
        g = np.where(den_, 1e-3, 1e-7) / (1 + abs(t - k)); flojo += s * g[..., None]; dflojo += g
    r = np.where(den[..., None] > 1e-6, num / np.maximum(den, 1e-9)[..., None], flojo / dflojo[..., None]); r = np.clip(r, 0, 255).astype(np.uint8); nadie = ((den <= 1e-6) & (z > 60)).astype(np.uint8)      # far land that no rendered frame sees: a few pixels, filled from around
    if nadie.any(): r = cv2.inpaint(r, cv2.dilate(nadie, np.ones((3, 3), np.uint8)) * (z > 60).astype(np.uint8), 3, cv2.INPAINT_TELEA)
    cv2.imwrite(dst, r, [cv2.IMWRITE_PNG_COMPRESSION, 2])
    if a.probar:
        v = cv2.imread(f'{a.probar}/{t:04d}.png').astype(np.float32); q = cv2.GaussianBlur(np.abs(r - v).mean(2), (0, 0), 6); return t, float(np.abs(r - v).mean()), float(q.max()), float((den > 1e-6).mean()), np.unravel_index(q.argmax(), q.shape)


r0, r1 = (int(v) for v in a.rango.split(':')) if a.rango else (0, n)
with ThreadPoolExecutor(a.hilos) as ex: R = [x for x in ex.map(hacer, range(r0, r1)) if x]
if a.probar:
    e = np.array([x[1] for x in R]); p = max(R, key=lambda x: x[2]); print(f'{len(R)} frames: mean error {e.mean():.2f} of 255, worst frame {e.max():.2f}, worst spot {p[2]:.0f} at frame {p[0]} (y,x)={tuple(int(v) for v in p[4])}, covered {min(x[3] for x in R):.1%} or more')
