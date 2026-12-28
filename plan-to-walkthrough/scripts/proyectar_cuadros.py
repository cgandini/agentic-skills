#!/usr/bin/env python3
"""Carry the full finish of a few finished stills onto every frame of a shot (0 credits).

  python3 proyectar_cuadros.py --base <folder of 3D frames 0000.png... | base.mp4> --clip clip.mp4 \
      --cuadro 12:still_12.png --cuadro 93:still_93.png --cuadro 176:still_176.png --out out.mp4 [--fuerza 1.0]

--base gives the motion (clean 3D render), --clip is what gets finished: the Flow clip, or the 3D base
itself to skip Flow video. Each --cuadro is <frame>:<finished still of that frame>. For every frame the
pixel motion back to the nearest stills is measured on the 3D base; the difference still/clip (colour,
texture, water, sky) travels along it. Where a pixel was hidden in the still, the clip stays as it was.
The clip must match the base frame by frame (control_video.py lag 0). Stills every 2 to 4 s are enough
for a slow camera. Moving things (water, leaves) stay as still as in the clip.
"""
import argparse, glob, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--base', required=True); ap.add_argument('--clip', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--cuadro', action='append', required=True); ap.add_argument('--fuerza', type=float, default=1.0); ap.add_argument('--crf', default='15')
ap.add_argument('--redondeadas', action='store_true', help='stills are screen captures with rounded corners')
a = ap.parse_args(); cv2.setNumThreads(2)


def leer(p):
    if os.path.isdir(p): return [cv2.imread(f) for f in sorted(glob.glob(os.path.join(p, '[0-9]*.png')))]
    c = cv2.VideoCapture(p); o = []
    while True:
        ok, f = c.read()
        if not ok: return o
        o.append(f)


B, V = leer(a.base), leer(a.clip); n = min(len(B), len(V)); h, w = V[0].shape[:2]
G = [cv2.cvtColor(f, 6) for f in B[:n]]
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
mov = lambda im, fl, modo=cv2.INTER_LINEAR: cv2.remap(im, xx + fl[..., 0], yy + fl[..., 1], modo, borderMode=cv2.BORDER_REPLICATE)


def guiado(x, g, r, eps):                       # guided filter: smooths x but keeps the edges of the grey image g
    g = g.astype(np.float32); m = lambda z: cv2.blur(z, (2 * r + 1, 2 * r + 1)); mg = m(g); vg = m(g * g) - mg * mg + eps
    if x.ndim == 2: x = x[..., None]
    o = []
    for i in range(x.shape[2]):
        mx = m(x[..., i]); A = (m(g * x[..., i]) - mg * mx) / vg; o.append(m(A) * g + m(mx - A * mg))
    return np.dstack(o)


def relleno(r, conf, g, q=4, niveles=9, sig=9):  # average change of the visible pixels nearby AND of similar brightness (sky never borrows from roof)
    d = (w // q, h // q); rr, cc = cv2.resize(r * conf[..., None], d, interpolation=cv2.INTER_AREA), cv2.resize(conf, d, interpolation=cv2.INTER_AREA)
    gg = cv2.resize(g, d, interpolation=cv2.INTER_AREA).astype(np.float32); ancho = 255 / (niveles - 1); num = np.zeros((h, w, 3), np.float32); den = np.zeros((h, w), np.float32)
    for i in range(niveles):
        p = np.exp(-((gg - i * ancho) / ancho) ** 2); a1 = b1 = 0
        for sg, peso in ((sig, 1.0), (sig * 5, .02)):       # near neighbours first, far ones only where there is nothing near
            a1 = a1 + peso * cv2.GaussianBlur(rr * p[..., None], (0, 0), sg); b1 = b1 + peso * cv2.GaussianBlur(cc * p, (0, 0), sg)
        P = np.exp(-((g.astype(np.float32) - i * ancho) / ancho) ** 2) + 1e-6
        num += cv2.resize(a1, (w, h)) * P[..., None]; den += cv2.resize(b1, (w, h)) * P
    return num / np.maximum(den, 1e-4)[..., None]


def contorno(g):                                # 1 along strong outlines (roof on sky, frame on bright window), 0 elsewhere
    s = cv2.GaussianBlur(g, (0, 0), 1.6); k = np.ones((7, 7), np.uint8); d = cv2.dilate(s, k).astype(np.float32) - cv2.erode(s, k)
    return cv2.GaussianBlur(cv2.dilate(np.clip((d - 60) / 25, 0, 1), np.ones((5, 5))), (0, 0), 1.5)[..., None]


mg, rad, fd = (14, 26, 50) if a.redondeadas else (3, 0, 14)              # captures with rounded corners: fade well before the rim
_m = np.zeros((h + 2, w + 2), np.uint8); _m[mg:-mg, mg:-mg] = 1
if rad:
    for cy, cx in ((mg, mg), (mg, w - mg + 1), (h - mg + 1, mg), (h - mg + 1, w - mg + 1)): cv2.circle(_m, (cx, cy), rad, 0, -1)
BORDE = np.clip((cv2.distanceTransform(_m, cv2.DIST_L2, 5)[1:-1, 1:-1]) / fd, 0, 1)


def dis():
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); return d


def ref(par):                                   # finished still, brought exactly onto its frame; returns log ratio to the clip
    k, path = par.split(':', 1); k = int(k); s = cv2.resize(cv2.imread(path), (w, h), interpolation=cv2.INTER_CUBIC)
    g = lambda z: cv2.GaussianBlur(cv2.cvtColor(z, 6), (0, 0), 2).astype(np.float32)
    cc, M = cv2.findTransformECC(g(V[k]), g(s), np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, (3, 80, 1e-5))
    s = cv2.warpAffine(s, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    eq = cv2.createCLAHE(3, (8, 8)); f = dis().calc(eq.apply(cv2.cvtColor(V[k], 6)), eq.apply(cv2.cvtColor(s, 6)), None)
    z = cv2.GaussianBlur(cv2.cvtColor(V[k], 6), (0, 0), 1).astype(np.float32); e = cv2.Sobel(z, 5, 1, 0) ** 2 + cv2.Sobel(z, 5, 0, 1) ** 2; e = e / (e + 400) + 1e-3
    f = np.clip(np.dstack([cv2.GaussianBlur(cv2.medianBlur(f[..., i], 5) * e, (0, 0), 10) / cv2.GaussianBlur(e, (0, 0), 10) for i in (0, 1)]), -4, 4); s = mov(s, f, cv2.INTER_CUBIC)
    print(f'still {k}: match {cc:.3f}, fine shift median {np.median(np.hypot(f[..., 0], f[..., 1])):.1f} px', flush=True)
    r = np.log((s.astype(np.float32) + 6) / (V[k].astype(np.float32) + 6)); r = np.clip(r, -1.2, 1.2)
    g = cv2.cvtColor(V[k], 6); c = contorno(g); return k, (r * (1 - c) + guiado(r, g, 7, 150) * c).astype(np.float32)


R = dict(ref(p) for p in a.cuadro); K = sorted(R)


def cadena(arg):                                # motion of every frame back to still k, walking away from it
    k, paso, fin = arg; d = dis(); fl = np.zeros((h, w, 2), np.float32); out = {k: fl}; t = k
    while t != fin:
        t += paso; p = d.calc(G[t], G[t - paso], None); ini = p + mov(fl, p)
        fl = guiado(d.calc(G[t], G[k], ini.astype(np.float32)), G[t], 9, 60).astype(np.float32); out[t] = fl
    return k, out


tareas = []
for i, k in enumerate(K):
    if k < n - 1: tareas.append((k, 1, K[i + 1] - 1 if i + 1 < len(K) else n - 1))
    if k > 0: tareas.append((k, -1, K[i - 1] + 1 if i else 0))
F = {k: {} for k in K}
with ThreadPoolExecutor(5) as ex:
    for k, o in ex.map(cadena, [t for t in tareas if t[0] != t[2]]): F[k].update(o)
print('motion ready', flush=True)


def cuadro(t):
    num = np.zeros((h, w, 3), np.float32); den = np.zeros((h, w), np.float32); conf = np.zeros((h, w), np.float32)
    ant = [k for k in K if k <= t][-1:]; sig = [k for k in K if k > t][:1]
    for k in ant + sig:
        fl = F[k].get(t)
        if t == k: fl = np.zeros((h, w, 2), np.float32)
        if fl is None: continue
        e = cv2.absdiff(cv2.GaussianBlur(mov(B[k], fl), (0, 0), 1.5), cv2.GaussianBlur(B[t], (0, 0), 1.5)).max(2).astype(np.float32)
        dentro = cv2.remap(BORDE, xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        c = cv2.GaussianBlur(np.exp(-(e / 22) ** 2) * dentro, (0, 0), 2)
        otro = [q for q in ant + sig if q != k]; tiempo = 1 - abs(t - k) / abs(otro[0] - k) if otro else 1.0
        p = c * max(tiempo, .02); num += mov(R[k], fl) * p[..., None]; den += p; conf = np.maximum(conf, c)
    r = num / np.maximum(den, 1e-4)[..., None]; g = cv2.cvtColor(V[t], 6); r = r * conf[..., None] + relleno(r, conf, g) * (1 - conf[..., None])
    c = contorno(g); r = r * (1 - c) + guiado(r, g, 7, 150) * c
    return np.clip((V[t].astype(np.float32) + 6) * np.exp(a.fuerza * r) - 6, 0, 255).astype(np.uint8), float((conf > .5).mean())


p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', a.crf,
                      '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
cob = []
with ThreadPoolExecutor(6) as ex:
    for im, c in ex.map(cuadro, range(n)): p.stdin.write(im.tobytes()); cob.append(c)
p.stdin.close(); p.wait()
print(n, 'frames; covered by a still: mean %.0f%%, worst %.0f%% at frame %d' % (100 * np.mean(cob), 100 * min(cob), int(np.argmin(cob))))
