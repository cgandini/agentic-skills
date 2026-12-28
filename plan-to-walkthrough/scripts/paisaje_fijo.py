#!/usr/bin/env python3
"""One fixed landscape for the whole take: hills, lake and sky that do not change while the camera moves.

Stills finished one by one never share the same far landscape, so hills and water change texture and colour where one still fades
into the next. This tool takes the landscape from a few good frames (--fuentes) and, for every point of the world, always uses the
same mix of them, whatever the frame. Points are followed with the exact depth of the 3D passes.

  python3 paisaje_fijo.py --pases passes/C01 --video FRAMES --vidrios vidrios.npz --fuentes 1864,1894,1938 --rango 1828:2307 --png OUT

--fuentes  frames where one still rules alone; together they must see all the landscape. --relleno: one more frame every N, used
           only where those saw nothing. Only what is farther than --lejos metres, the water and the sky are touched.
--vidrios  panes of glass (vidrios.py). What is seen through one is neither used nor changed: the pane tints it.
--gancho   python file with cambiar(X, z, k) -> X, land, water, for places where the stills painted something the model denies.
Colour is joined over wide areas and detail over narrow ones, so there are no double images. It prints how much landscape no source
saw: there the frame keeps its own detail with the common colour. --seguir skips the frames already written."""
import argparse, importlib.util, os
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
ap = argparse.ArgumentParser(); A = ap.add_argument
for n in ('pases', 'video', 'fuentes', 'rango', 'png'): A('--' + n, required=True)
A('--vidrios', default=''); A('--gancho', default=''); A('--cuadros', default='', help='only these frames, for a test'); A('--seguir', action='store_true'); A('--hilos', type=int, default=6)
A('--relleno', type=int, default=20); A('--lejos', type=float, default=50); A('--suave', type=float, default=14); A('--entrada', type=int, default=0, help='frames of fade at the start'); A('--salida', type=int, default=0)
A('--orilla', type=float, default=900, help='land nearer than this painted blue, or water painted brown, contradicts the model and is not used (0 = off)')
a = ap.parse_args(); cv2.setNumThreads(1); os.makedirs(a.png, exist_ok=True); INF = 3e4; CAMBIAR = None
if a.gancho: sp = importlib.util.spec_from_file_location('gancho', a.gancho); md = importlib.util.module_from_spec(sp); sp.loader.exec_module(md); CAMBIAR = md.cambiar
c = np.load(os.path.join(a.pases, 'camara.npz')); O, R, F = c['pos'].astype(np.float32), c['R'].astype(np.float32), np.ravel(c['f']).astype(np.float32); t0, t1 = map(int, a.rango.split(':'))
VID = np.load(a.vidrios)['tri'].astype(np.float64) if a.vidrios else np.zeros((0, 3, 3))
H, W = cv2.imread(f'{a.video}/{t0:04d}.png').shape[:2]; x, y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); g = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)


def vidrio(t, z):
    """pixels where a pane of glass stands in front of what is seen"""
    s = np.zeros((H, W), np.uint8); f = float(F[t]); rx, ry = (x + .5 - W / 2) / f, -(y + .5 - H / 2) / f
    for T in (VID - O[t]) @ R[t].astype(np.float64):
        p = []                                                                       # the triangle, cut 5 cm in front of the lens
        for i in range(3):
            q, r = T[i], T[(i + 1) % 3]; dq, dr = -q[2] - .05, -r[2] - .05
            if dq > 0: p.append(q)
            if dq * dr < 0: p.append(q + (r - q) * dq / (dq - dr))
        if len(p) < 3: continue
        p = np.array(p); uv = np.stack([p[:, 0] / -p[:, 2] * f + W / 2 - .5, -p[:, 1] / -p[:, 2] * f + H / 2 - .5], 1)
        if uv[:, 0].max() < 0 or uv[:, 0].min() > W or uv[:, 1].max() < 0 or uv[:, 1].min() > H: continue
        b = np.zeros((H, W), np.uint8); cv2.fillPoly(b, [np.clip(uv, -2e4, 2e4).round().astype(np.int32)], 1); n = np.cross(T[1] - T[0], T[2] - T[0])
        with np.errstate(all='ignore'): d = (n @ T[0]) / (n[0] * rx + n[1] * ry - n[2])
        s |= b & ((d > 0) & (d < z - .02)).astype(np.uint8)
    return cv2.dilate(s, np.ones((5, 5))) > 0


def geo(t):
    q = np.load(f'{a.pases}/{t:04d}.npz'); z, k = q['z'].astype(np.float32), q['k']
    if z.shape != (H, W): z, k = (cv2.resize(v, (W, H), interpolation=cv2.INTER_NEAREST) for v in (z, k))
    z = np.minimum(np.where(k == 7, INF, z), INF).astype(np.float32); m = ((z > a.lejos) | (k == 1) | (k == 7)) & (k != 2) & (k != 3) & (k != 4)
    return z, k, m & ~vidrio(t, z) if len(VID) and m.any() else m


def bajo1(im, m): m = m.astype(np.float32); return g(im * m[..., None], a.suave) / np.maximum(g(m, a.suave), 1e-3)[..., None]
def azul(im, z, k): q = g(im, 2.5); return (q[..., 0] - q[..., 2] > -14) & ((k == 1) | (z < a.orilla))                    # painted water
def bajo(im, m, ag): return np.where(ag[..., None], bajo1(im, (m > 0) & ag), bajo1(im, (m > 0) & ~ag))                    # water and land each with their own wide light


def fuente(t, prio):
    im = cv2.imread(f'{a.video}/{t:04d}.png').astype(np.float32); z, k, m = geo(t); m = m.astype(np.uint8); ag = azul(im, z, k)
    mal = cv2.dilate((((k != 1) & (z < a.orilla) & (z > a.lejos) & ag) | ((k == 1) & ~ag)).astype(np.uint8), np.ones((7, 7)))
    if a.orilla and not CAMBIAR: m[mal > 0] = 0
    m = cv2.erode(m, np.ones((9, 9))); b = m.copy(); b[[0, -1]] = 0; b[:, [0, -1]] = 0; d = cv2.distanceTransform(b, cv2.DIST_L2, 5); L = bajo(im, m, ag); D = im - L; ae, te = (cv2.erode(v.astype(np.uint8), np.ones((7, 7))) for v in (ag, ~ag))
    V = [D, cv2.GaussianBlur(D, (0, 0), sigmaX=.4, sigmaY=1.3), cv2.GaussianBlur(D, (0, 0), sigmaX=.6, sigmaY=2.8)]
    return dict(t=t, ae=ae, te=te, mal=(mal if a.orilla else mal * 0).astype(np.uint8), z=z, agua=(k == 1).astype(np.uint8), ancho=(np.minimum(d, 160) / 160 * prio + 1e-6 * (d > 0)).astype(np.float32), L=L, V=V, prio=prio)


def uno(t):
    im = cv2.imread(f'{a.video}/{t:04d}.png'); z, k, m = geo(t); sale = f'{a.png}/{t:04d}.png'
    if m.sum() < 400: cv2.imwrite(sale, im, [16, 1]); return t, 0, 0, 0
    f0 = np.nonzero(m.any(1))[0]; y0, y1 = max(0, f0[0] - 45), min(H, f0[-1] + 46); todo = im; im = im[y0:y1].astype(np.float32); z, k, m = z[y0:y1], k[y0:y1], m[y0:y1]; h = y1 - y0; agua = k == 1      # only the strip with landscape
    X = (np.dstack([(x[y0:y1] + .5 - W / 2) / F[t], -(y[y0:y1] + .5 - H / 2) / F[t], -np.ones((h, W), np.float32)]) * z[..., None]) @ R[t].T + O[t]
    tierra = pint = np.zeros((h, W), bool)
    if CAMBIAR: X, tierra, pint = CAMBIAR(X, z, k); X = X.astype(np.float32)
    zona = tierra | pint; hz = zona.any(); nL, nD, vis = (np.zeros((h, W), np.float32) for _ in range(3)); sL, sD = (np.zeros((h, W, 3), np.float32) for _ in range(2)); falta = None
    for s in S:
        if s['prio'] < 1:                                                            # filler: only for points of the world that no main source saw
            if falta is None: falta = np.clip(1 - vis / .03, 0, 1) * m
            if falta.max() <= 0: break
        Y = (X - O[s['t']]) @ R[s['t']]; zz = -Y[..., 2]; f = F[s['t']]
        with np.errstate(all='ignore'): u = np.where(m & (zz > 1), Y[..., 0] / zz * f + W / 2 - .5, -9).astype(np.float32); v = np.where(m & (zz > 1), -Y[..., 1] / zz * f + H / 2 - .5, -9).astype(np.float32)
        ok = (u > 1) & (u < W - 2) & (v > 1) & (v < H - 2)
        if ok.sum() < 200: continue
        zs = cv2.remap(s['z'], u, v, cv2.INTER_NEAREST); ag = cv2.remap(s['agua'], u, v, cv2.INTER_NEAREST) > 0; dz = np.abs(zs - zz)
        ok &= np.where(z >= INF * .9, zs >= INF * .5, np.where(agua, ag, ~ag & ((dz < .06 * zz + 2) | (tierra & (dz < .25 * zz)))))
        if CAMBIAR: ok &= np.where(tierra, cv2.remap(s['te'], u, v, cv2.INTER_NEAREST) > 0, np.where(pint, cv2.remap(s['ae'], u, v, cv2.INTER_NEAREST) > 0, cv2.remap(s['mal'], u, v, cv2.INTER_NEAREST) == 0))
        w = cv2.remap(s['ancho'], u, v, 1) * ok
        if s['prio'] < 1: w = w * falta
        else: vis += w
        if w.max() <= 0: continue
        w5 = (w / s['prio']) ** 6 * s['prio'] ** 2; w = np.where(zona, w5, w); nL += w; sL += cv2.remap(s['L'], u, v, 1) * w[..., None]
        esc = np.abs(cv2.Sobel(v, cv2.CV_32F, 0, 1, ksize=3)) / 8; niv = np.clip(np.log2(np.maximum(esc, 1)) / 1.2, 0, 2)          # far water seen from lower down: smooth it, or it glitters
        if (niv[ok] > .2).any(): d = [cv2.remap(q, u, v, cv2.INTER_CUBIC if i == 0 else 1) for i, q in enumerate(s['V'])]; n = niv[..., None]; det = np.where(n < 1, d[0] * (1 - n) + d[1] * n, d[1] * (2 - n) + d[2] * (n - 1))
        else: det = cv2.remap(s['V'][0], u, v, cv2.INTER_CUBIC)
        nD += w5; sD += det * w5[..., None]
    e3 = np.ones((3, 3)); filo = cv2.dilate(z, e3) > 1.12 * cv2.erode(z, e3)                                     # outline of a hill: own detail, or it comes out dotted
    hayL, hayD = nL > np.where(zona, 1e-22, 1e-7), (nD > 1e-22) & (~filo | zona); L = sL / np.maximum(nL, 1e-24)[..., None]; D = sD / np.maximum(nD, 1e-24)[..., None]; Lo = bajo(im, m, azul(im, z, k))
    # where no source saw it: own detail, with the common colour carried from beside it
    p = hayL.astype(np.float32); dif = (L - Lo) * p[..., None]; dif = g(dif, 25) / np.maximum(g(p, 25), 1e-3)[..., None] * np.clip(g(p, 25) / .05, 0, 1)[..., None]
    q = g(cv2.erode(hayD.astype(np.uint8), np.ones((3, 3))).astype(np.float32), .8)[..., None]; pl = np.minimum(g(p, 3), p)[..., None]; nuevo = (L * pl + (Lo + dif) * (1 - pl)) + D * q + (im - Lo) * (1 - q)
    if hz: e = g((cv2.morphologyEx(tierra.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3))) * zona).astype(np.float32), .8)[..., None]; nuevo = nuevo * (1 - e) + g(nuevo.astype(np.float32), .9) * e
    mm = m.astype(np.float32); borde = np.minimum(g(mm, .7), mm); luz = np.clip((z - a.lejos) / (.4 * a.lejos), 0, 1); luz[agua] = 1; q = borde * luz
    if a.entrada: q = q * np.clip((t - t0) / a.entrada, 0, 1)
    if a.salida: q = q * np.clip((t1 - 1 - t) / a.salida, 0, 1)
    todo[y0:y1] = np.clip(im * (1 - q[..., None]) + nuevo * q[..., None] + .5, 0, 255).astype(np.uint8); cv2.imwrite(sale + '.tmp.png', todo, [16, 1]); os.replace(sale + '.tmp.png', sale)
    return t, int(m.sum()), float((m & ~hayD).sum() / m.sum()), int((zona & m & ~hayD).sum())


P = [int(v) for v in a.fuentes.split(',')]; Q = [t for t in range(t0, t1, a.relleno) if min(abs(t - p) for p in P) > 3] if a.relleno else []
T = [int(v) for v in a.cuadros.split(',')] if a.cuadros else range(t0, t1); T = [t for t in T if not (a.seguir and os.path.exists(f'{a.png}/{t:04d}.png'))]
with ThreadPoolExecutor(a.hilos) as e: S = list(e.map(lambda q: fuente(*q), [(t, 1.) for t in P] + [(t, .004) for t in Q])); r = [v for v in e.map(uno, T) if v[1]]
print(f'{a.rango}: {len(T)} frames, {len(r)} with landscape', end='')
if r: print(f', not seen by any source {100 * np.mean([v[2] for v in r]):.1f}% (worst {100 * max(v[2] for v in r):.0f}% at frame {max(r, key=lambda v: v[2])[0]})', end='')
if CAMBIAR and r: print(f'; places of the hook without a source: worst {max(v[3] for v in r)} px at frame {max(r, key=lambda v: v[3])[0]}', end='')
print()
