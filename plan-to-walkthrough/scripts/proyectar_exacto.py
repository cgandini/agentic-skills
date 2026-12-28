#!/usr/bin/env python3
"""Carry the finish of a few finished stills onto every frame of a shot, with the exact geometry of the 3D model.

  python3 proyectar_exacto.py --pases <pases/T07> --base <3D frames folder> --cuadro 8:s.png --cuadro 60:s.png --cuadro 112:s.png --out out.mp4
      [--ver 6,60,112 hoja.jpg]  only those frames, as a sheet        [--agua 1.0]  moving water, 0 = still

--pases comes from pases.py (inside Blender). Every pixel of a frame is a known point of the model: it is looked up in the finished
stills where that same point is visible, and takes its finish. Nothing is guessed from the images, so windows, plain walls and mirrors
hold. What no still shows takes the average change of what is around it: add a still that shows it.
Each still must be a finished version of the 3D frame with that number, same framing. Transparent areas of a PNG still are not used: erase what it painted wrong.
A still made for ANOTHER shot also works: --cuadro 750:s.png@<its pases folder>@<its base folder>@88  = the finished frame 88 of that shot, used around
frame 750 of this one. The same still may be listed at several moments. This is how a long take reuses what is already finished. Uses numpy and opencv; about 1 s per frame.
"""
import argparse, glob, os, subprocess, sys
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('--pases', required=True); ap.add_argument('--base', required=True); ap.add_argument('--out', default='')
ap.add_argument('--solo-cerca', type=lambda v: {int(x.split(':')[0]): float((x + ':25').split(':')[1]) for x in v.split(',')}, default={}, help='0,191:50 = stills used only for what is near (25 m, or the distance given): their landscape is ignored')
ap.add_argument('--cuadro', action='append', required=True); ap.add_argument('--crf', default='12'); ap.add_argument('--agua', type=float, default=1.0)
ap.add_argument('--ver', nargs=2, metavar=('FRAMES', 'JPG')); ap.add_argument('--fps', default='24'); ap.add_argument('--hilos', type=int, default=5)
ap.add_argument('--margen', type=lambda v: {(int(x.split(':')[0]) if ':' in x else None): int(x.split(':')[-1]) for x in v.split(',')}, default={None: 9}, help='pixels of landscape ignored next to a window frame or wall that hides it; raise it (31) if the stills painted thicker window jambs than the model. 31,90:13 = 31, but 13 for still 90')
ap.add_argument('--png', default='', help='folder: write these --ver frames (or all) as PNG too')
ap.add_argument('--rango', default='', help='A:B = only these frames, as PNG into --png (a long take, in parts that run at the same time); what is already there is kept')
ap.add_argument('--lago', action='store_true', help='open water: where no still shows it, continue the tone and ripples of the finished water next to it, instead of the reflections of the 3D render')
ap.add_argument('--fondo', action='append', default=[], metavar='A:B:still.png@pases@base@N', help='one finished landscape, rendered without the house from inside the room, used as a backdrop behind every window from frame A to B, instead of what each still painted there')
ap.add_argument('--luz-fondo', type=float, default=.5, help='how much of the change of light of the 3D landscape the backdrop follows (0 = always as painted)')
a = ap.parse_args(); cv2.setNumThreads(2)

cam = np.load(os.path.join(a.pases, 'camara.npz')); POS, ROT, FOC = cam['pos'], cam['R'], np.ravel(cam['f']).astype(float); w, h = (int(v) for v in cam['tam'])
mv = os.path.join(a.pases, 'moviles.npz'); MOV = np.load(mv)['loc'] if os.path.exists(mv) else None
HAY_MOV = MOV is not None and np.isfinite(MOV).any() and np.nanstd(MOV, 0).max() > 1e-4
REPOSO = MOV[-1] if HAY_MOV and np.isfinite(MOV[-1]).all() else np.full(3, np.nan)      # where the moving part ends. A still from a shot where nothing moves shows it there
foco = lambda t, F=FOC: float(F[min(t, len(F) - 1)])                       # one lens for the whole shot, or one per frame
base = lambda t, d=a.base: cv2.imread(os.path.join(d, f'{t:04d}.png'))
n = max((int(os.path.basename(f)[:-4]) for f in glob.glob(os.path.join(a.base, '[0-9]*.png'))), default=-1) + 1        # the last frame number, not how many there are: a folder may have gaps
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
dirs = lambda F: np.dstack([(xx + .5 - w / 2) / F, -(yy + .5 - h / 2) / F, -np.ones_like(xx)])
K = np.ones((3, 3), np.uint8)
LOG = lambda im: np.log(im.astype(np.float32) + 6)


def pase(t, dp=a.pases):
    d = np.load(os.path.join(dp, f'{t:04d}.npz')); return d['z'], d['k']


def guiado(x, g, r, eps):
    g = g.astype(np.float32); m = lambda z: cv2.blur(z, (2 * r + 1, 2 * r + 1)); mg = m(g); vg = m(g * g) - mg * mg + eps
    o = []
    for i in range(x.shape[2]):
        mx = m(x[..., i]); A = (m(g * x[..., i]) - mg * mx) / vg; o.append(m(A) * g + m(mx - A * mg))
    return np.dstack(o)


def relleno(r, conf, g, q=4, niveles=9, sig=7):  # average change of what is near AND of similar brightness: sky never borrows from a roof
    d = (w // q, h // q); rr, cc = cv2.resize(r * conf[..., None], d, interpolation=cv2.INTER_AREA), cv2.resize(conf, d, interpolation=cv2.INTER_AREA)
    gg = cv2.resize(g, d, interpolation=cv2.INTER_AREA).astype(np.float32); ancho = 255 / (niveles - 1); num = np.zeros((h, w, 3), np.float32); den = np.zeros((h, w), np.float32)
    for i in range(niveles):
        p = np.exp(-((gg - i * ancho) / ancho) ** 2); a1 = b1 = 0
        for sg, peso in ((sig, 1.0), (sig * 6, .02)):
            a1 = a1 + peso * cv2.GaussianBlur(rr * p[..., None], (0, 0), sg); b1 = b1 + peso * cv2.GaussianBlur(cc * p, (0, 0), sg)
        P = np.exp(-((g.astype(np.float32) - i * ancho) / ancho) ** 2) + 1e-6
        num += cv2.resize(a1, (w, h)) * P[..., None]; den += cv2.resize(b1, (w, h)) * P
    return num / np.maximum(den, 1e-4)[..., None]


def suave(x, c, s):                             # blur that only listens to pixels with confidence c
    q = 4; d = (w // q, h // q); A = cv2.GaussianBlur(cv2.resize(x * c[..., None], d, interpolation=cv2.INTER_AREA), (0, 0), s / q)
    B = cv2.GaussianBlur(cv2.resize(c, d, interpolation=cv2.INTER_AREA), (0, 0), s / q); return cv2.resize(A / np.maximum(B, 1e-3)[..., None], (w, h))


def ref(par):                                   # finished still brought exactly onto its 3D frame
    k, path = par.split(':', 1); k = int(k); dp, db, j = a.pases, a.base, k
    if '@' in path: path, dp, db, j = path.split('@'); j = int(j)
    b = base(j, db); b = b if b.shape[1] == w else cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA); s = cv2.imread(path, cv2.IMREAD_UNCHANGED); tapa = None
    if s.ndim == 3 and s.shape[2] == 4: tapa = cv2.resize(s[..., 3], (w, h), interpolation=cv2.INTER_AREA) > 127; s = s[..., :3].copy()      # transparent areas of a still are not used
    s = cv2.resize(s, (w, h), interpolation=cv2.INTER_AREA if s.shape[1] > w else cv2.INTER_CUBIC)
    gr = lambda z: cv2.GaussianBlur(cv2.cvtColor(z, 6), (0, 0), 2).astype(np.float32)
    cc, M = cv2.findTransformECC(gr(b), gr(s), np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, (3, 80, 1e-5))
    s = cv2.warpAffine(s, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    eq = cv2.createCLAHE(3, (8, 8)); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1)
    f = d.calc(eq.apply(cv2.cvtColor(b, 6)), eq.apply(cv2.cvtColor(s, 6)), None)
    z = cv2.GaussianBlur(cv2.cvtColor(b, 6), (0, 0), 1).astype(np.float32); e = cv2.Sobel(z, 5, 1, 0) ** 2 + cv2.Sobel(z, 5, 0, 1) ** 2; e = e / (e + 400) + 1e-3
    e = e * np.exp(-(np.hypot(f[..., 0], f[..., 1]) / 6) ** 2) + 1e-4                                 # plain walls invent large shifts: they do not vote
    m3 = pase(j, dp)[1] == 3; rig = None
    if m3.mean() > .01:                         # parallel seams of a moving part fool the matching: it is moved as one rigid sheet, following only its outline
        q = (cv2.dilate(m3.astype(np.uint8), np.ones((13, 13), np.uint8)) != cv2.erode(m3.astype(np.uint8), np.ones((13, 13), np.uint8)))
        q[:12] = q[-12:] = False; q[:, :12] = q[:, -12:] = False; M3 = np.c_[xx[q] / w, yy[q] / h, np.ones(q.sum())]; Y = f[q]; ww = e[q].astype(np.float64)
        for _ in range(12):                     # robust: points that disagree lose their vote
            A3 = np.linalg.solve(M3.T @ (M3 * ww[:, None]) + 1e-6 * np.eye(3), M3.T @ (Y * ww[:, None])); ww = e[q] / (1 + (np.hypot(*(Y - M3 @ A3).T) / 1.0) ** 2)
        rig = (np.dstack([xx / w, yy / h, np.ones_like(xx)]) @ A3).astype(np.float32); print(f'still {k}: moving part shifted {np.abs(rig[m3]).max():.1f} px at most', flush=True)
    f = np.clip(np.dstack([cv2.GaussianBlur(cv2.medianBlur(f[..., i], 5) * e, (0, 0), 40) / cv2.GaussianBlur(e, (0, 0), 40) for i in (0, 1)]), -4, 4)
    if rig is not None: f = np.where(m3[..., None], np.clip(rig, -5, 5), f).astype(np.float32)
    s = cv2.remap(s, xx + f[..., 0], yy + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    Z, C = pase(j, dp); inv = 1 / Z                 # how much depth changes in one pixel on the same surface (edges do not count)
    pend = np.maximum(np.minimum(np.abs(inv - np.roll(inv, 1, 1)), np.abs(inv - np.roll(inv, -1, 1))), np.minimum(np.abs(inv - np.roll(inv, 1, 0)), np.abs(inv - np.roll(inv, -1, 0)))) / inv
    il = np.maximum(inv, 1 / 60.); ci = (C == 7).astype(np.uint8)                                 # beyond 60 m a jump in depth hides nothing: only the skyline counts
    salto = (((cv2.dilate(il, K) - cv2.erode(il, K)) / il > .06 + 4 * pend) | (cv2.dilate(ci, K) != cv2.erode(ci, K))).astype(np.uint8)       # real outlines: the finish there mixes two things
    ancho = np.where(Z > 40, np.maximum(cv2.dilate(salto, np.ones((9, 9), np.uint8)), cv2.dilate(salto * (cv2.erode(Z.astype(np.float32), K) < 8), np.ones((a.margen.get(k, a.margen.get(None, 9)),) * 2, np.uint8))), cv2.dilate(salto, np.ones((5, 5), np.uint8)))      # the still may have moved an outline by 2 to 4 px
    limpio = 1 - cv2.GaussianBlur(ancho.astype(np.float32), (0, 0), 1.2)
    limpio[:3] = limpio[-3:] = 0; limpio[:, :3] = limpio[:, -3:] = 0
    if tapa is not None: limpio = limpio * (1 - cv2.GaussianBlur(cv2.dilate((~tapa).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.2))
    if k in a.solo_cerca: limpio = np.where((Z > a.solo_cerca[k]) | np.isin(C, (1, 7)), 0, limpio)                # its landscape does not match the others
    dentro = lambda m, r: np.clip(cv2.distanceTransform(cv2.copyMakeBorder(m.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0), cv2.DIST_L2, 5)[1:-1, 1:-1] / (r * w), 0, 1)
    lej = (Z > 25) | np.isin(C, (1, 2, 7))       # the weight of a still fades towards what hides a surface, so the next still takes over gradually
    fin = np.where(lej, dentro(lej & (limpio > .3), .09), dentro(limpio > .3, .05))
    print(f'still {k}: match {cc:.3f}, fine shift median {np.median(np.hypot(f[..., 0], f[..., 1])):.1f} px', flush=True)
    co = np.load(os.path.join(dp, 'camara.npz')); mo = os.path.join(dp, 'moviles.npz'); mo = np.load(mo)['loc'][j] if os.path.exists(mo) else np.full(3, np.nan); quieta = not np.isfinite(mo).all() and dp != a.pases; mo = REPOSO if quieta else mo
    return k, dict(pos=co['pos'][j], rot=co['R'][j], f=foco(j, np.ravel(co['f']).astype(float)) * w / float(co['tam'][0]), mov=mo, quieta=quieta, s=LOG(s), b=LOG(b), z=Z, k=C, pend=pend.astype(np.float32), limpio=limpio.astype(np.float32), fin=fin.astype(np.float32), tapa=tapa)


def lago(X, c):                                 # X = finished frame (log), c = confidence on the water: tone from around, ripples mirrored along the row (same distance, same size)
    num = den = 0
    for sg, peso in ((6, 1.0), (24, .03), (90, .0006)):
        q = 4; d = (w // q, h // q); A = cv2.GaussianBlur(cv2.resize(X * c[..., None], d, interpolation=cv2.INTER_AREA), (0, 0), sg); C = cv2.GaussianBlur(cv2.resize(c, d, interpolation=cv2.INTER_AREA), (0, 0), sg)
        num = num + peso * cv2.resize(A, (w, h)); den = den + peso * cv2.resize(C, (w, h))
    tono = num / np.maximum(den, 1e-7)[..., None]; c1 = np.clip(c * 20, 0, 1).astype(np.float32); onda = np.clip(X - suave(X, c1, 8), -.25, .25); hay = c1 > .9; X0 = np.arange(w)
    izq = np.maximum.accumulate(np.where(hay, X0, -1), 1); der = np.minimum.accumulate(np.where(hay, X0, w)[:, ::-1], 1)[:, ::-1]; fil = np.arange(h)[:, None]
    o = np.zeros((h, w, 3), np.float32); pe = np.zeros((h, w), np.float32)
    for borde, m in ((izq, 2 * izq - X0), (der, 2 * der - X0)):
        ok = (borde >= 0) & (borde < w) & (m >= 0) & (m < w); mm = np.clip(m, 0, w - 1); ok &= hay[fil, mm]; g = np.where(ok, 1 / (1. + np.abs(X0 - borde)) ** 2, 0).astype(np.float32); o += onda[fil, mm] * g[..., None]; pe += g
    return tono + o / np.maximum(pe, 1e-9)[..., None]


REF = dict(ref(p) for p in a.cuadro); KS = sorted(REF)
FONDOS = [(int(x.split(':')[0]), int(x.split(':')[1]), ref('-1:' + x.split(':', 2)[2])[1]) for x in a.fondo]


def mira_fondo(t, r, z, kd):                    # where each pixel of frame t falls in the backdrop, and which ones show it
    P = POS[t] + (dirs(foco(t)) * z[..., None]) @ ROT[t].T; q = (P - r['pos']) @ r['rot']; zq = -q[..., 2]; bien = zq > .3; d = np.where(bien, zq, 1)
    u = (r['f'] * q[..., 0] / d + w / 2 - .5).astype(np.float32); v = (-r['f'] * q[..., 1] / d + h / 2 - .5).astype(np.float32)
    n = lambda m: cv2.remap(m, u, v, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    zk, kk = n(r['z']), n(r['k']); lejos = (z > 60) | np.isin(kd, (1, 7)); m = bien & np.where(lejos, (zk > 40) | np.isin(kk, (1, 7)), (kd == 0) & (z > 4) & (np.abs(d / np.maximum(zk, 1e-3) - 1) < .02 + 2 * n(r['pend'])))
    if r['tapa'] is not None: m &= n(cv2.erode(r['tapa'].astype(np.uint8), np.ones((7, 7), np.uint8))) > 0
    k7 = np.ones((9, 9), np.uint8); casi = bien & (lejos | ((kd == 0) & (z > 4) & (n(cv2.erode(r['z'].astype(np.float32), k7)) < d * 1.04) & (n(cv2.dilate(r['z'].astype(np.float32), k7)) > d * .96)))
    return u, v, m, casi & ~m & (cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8)) > 0), lejos      # fourth: thin gaps along a shore, to be closed with what is beside them


@lru_cache(None)
def luz_fondo(i, g):                            # light of the 3D landscape seen from frame g, against the backdrop: ONE number, so nothing flickers or stains
    r = FONDOS[i][2]; z, kd = pase(g); u, v, m, _, lejos = mira_fondo(g, r, z, kd); m = cv2.erode((m & lejos & (kd == 0)).astype(np.uint8), K) > 0
    if m.sum() < 300: return np.nan
    D = LOG(cv2.imread(os.path.join(a.base, f'{g:04d}.png'))) - cv2.remap(r['b'], u, v, cv2.INTER_LINEAR); return float(np.median(D.mean(2)[m]))


def fondo(t, B, z, kd):
    fL, fp, fc, hueco = 0, 0, np.zeros((h, w), np.float32), np.zeros((h, w), bool)
    for i, (i0, i1, r) in enumerate(FONDOS):
        x = np.clip(min(t - i0, i1 - t) / 12, 0, 1) if i0 <= t <= i1 else 0.; peso = float(x * x * (3 - 2 * x))      # comes in and goes out over 12 frames
        if not peso: continue
        u, v, m, hu, _ = mira_fondo(t, r, z, kd)
        if not m.any(): continue
        hueco |= hu
        G = np.arange(t // 12 * 12 - 36, t + 49, 12); G = G[(G >= i0) & (G <= min(i1, n - 1))]; y = np.array([luz_fondo(i, int(g)) for g in G]); ok = np.isfinite(y)
        e = np.exp(-((G - t) / 18.) ** 2) * ok; D = a.luz_fondo * float((np.nan_to_num(y) * e).sum() / e.sum()) if e.sum() else 0.
        orla = np.clip(np.minimum(np.minimum(u, w - 1 - u) / (.08 * w), np.minimum(v, h - 1 - v) / (.08 * h)), 0, 1); c = (m * orla).astype(np.float32); p = c * c + 1e-4 * (c > 0)
        s = cv2.remap(r['s'], u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); fL = fL + (s + np.clip(D, -.6, .3) - B) * p[..., None]; fp = fp + p; fc = np.maximum(fc, c * peso)
    if fc.max() < .05: return None
    fL = (fL / np.maximum(fp, 1e-9)[..., None]).astype(np.float32) + B; fc = np.clip(fc * 1.5, 0, 1); hueco &= fc < .5
    if hueco.any():
        g = cv2.GaussianBlur(fc, (0, 0), 3); x = cv2.GaussianBlur(fL * fc[..., None], (0, 0), 3) / np.maximum(g, 1e-3)[..., None]; q = hueco & (g > .08); fL = np.where(q[..., None], x, fL); fc = np.where(q, fc.max(), fc).astype(np.float32)
    return fL - B, fc


def olas(P, z, t):                              # slow ripples fixed to the water plane, larger near the camera: offset in pixels and light
    s = t / float(a.fps); x, y = P[..., 0], P[..., 1]; o = np.zeros((h, w, 2), np.float32); l = np.zeros((h, w), np.float32)
    for lam, ang, vel, am in ((.09, .4, .5, 1.0), (.055, -.7, .42, .8), (.031, 1.1, .34, .6), (.018, .1, .26, .45)):
        L = lam * np.maximum(z, 6)              # wavelength grows with distance, so it never gets finer than a few pixels
        q = np.log(np.maximum(z, 6)) / lam * 1.3 + (x * np.cos(ang) + y * np.sin(ang)) / L
        f = np.sin(2 * np.pi * (q - vel * s / lam * .12)); c = np.cos(2 * np.pi * (q * .73 + vel * s / lam * .09))
        o[..., 0] += am * f; o[..., 1] += .5 * am * c; l += am * f * c
    return o * a.agua, l * .03 * a.agua


def tiempo(t, k):                               # 1 at its own frame, fades towards the neighbours; the change happens in the middle half
    i = KS.index(k); lado = KS[i + 1] if t > k and i + 1 < len(KS) else KS[i - 1] if t < k and i else None
    lejania = max(abs(float(np.interp(t, KS, range(len(KS)))) - i), 1)      # in stills: 1 = the next one. A far still, seen at another angle, only fills what no nearer one shows
    if lado is None: return 1.0 if lejania <= 1 else 10 ** (-2 * lejania)
    u = np.clip((abs(t - k) / abs(lado - k) - .2) / .6, 0, 1); return max(float(1 - u * u * (3 - 2 * u)), 10 ** (-2 * lejania))


def turno(t, k):                                # like tiempo() without its floor: 0 for every still but the two around t. And how far away it is, in stills
    i = KS.index(k); lado = KS[i + 1] if t > k and i + 1 < len(KS) else KS[i - 1] if t < k and i else None; lej = max(abs(float(np.interp(t, KS, range(len(KS)))) - i), 1)
    if lado is None: return (1.0 if lej <= 1 else 0.0), 10 ** -lej
    u = np.clip((abs(t - k) / abs(lado - k) - .2) / .6, 0, 1); return float(1 - u * u * (3 - 2 * u)), 10 ** -lej


def cuadro(t):
    bt = base(t); B = LOG(bt); z, kd = pase(t); F = foco(t); P = POS[t] + (dirs(F) * z[..., None]) @ ROT[t].T; agua = kd == 1; visto = np.isin(kd, (1, 2))
    mov = kd == 3; num = np.zeros((h, w, 3)); den = np.zeros((h, w)); conf = np.zeros((h, w), np.float32)
    ol = olas(P, z, t) if a.agua and agua.any() else None; blando = (kd == 7) | (agua & a.lago); capas = []
    for k in KS:
        if len(KS) > 12 and tiempo(t, k) < 1e-8: continue             # a long take: stills five or more places away do not vote
        r = REF[k]; Q = P
        if HAY_MOV and mov.any(): Q = P + np.where(mov[..., None], r['mov'] - MOV[t] if np.isfinite(r['mov']).all() else 1e6, 0)
        q = (Q - r['pos']) @ r['rot']; zq = -q[..., 2]; bien = zq > .03; d = np.where(bien, zq, 1)
        u = (r['f'] * q[..., 0] / d + w / 2 - .5).astype(np.float32); v = (-r['f'] * q[..., 1] / d + h / 2 - .5).astype(np.float32)
        near = lambda m, modo=cv2.INTER_NEAREST: cv2.remap(m, u, v, modo, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        zk = near(r['z']); e = np.abs(d / np.maximum(zk, 1e-3) - 1) / (.012 + 1.5 * near(r['pend'])); kk = near(r['k'])
        c = np.where(bien & (zk > 0), np.exp(-np.maximum(e - .6, 0) ** 2 * 2), 0) * near(r['limpio'], cv2.INTER_LINEAR)
        c = np.where((kk == kd) | (mov & r['quieta'] & (kk == 0)) | ~(visto | (kd == 7) | mov | np.isin(kk, (1, 2, 3, 7))), c, 0).astype(np.float32)
        c = np.where((z > 60) & (kk == kd) & bien, np.maximum(c, near(r['limpio'], cv2.INTER_LINEAR) * (zk > 40)), c)     # far landscape: parallax is nothing
        if a.lago and agua.any():               # water seen almost flat is pale, from above it is deep: only stills that look at it at a similar angle
            pic = lambda o: np.log(np.maximum(o[2] - P[..., 2], .05) / np.linalg.norm(P - o, axis=-1)); c = np.where(agua, c * np.exp(-np.maximum(np.abs(pic(POS[t]) - pic(r['pos'])) - .35, 0) ** 2 / .06), c).astype(np.float32)
        c = np.minimum(c, cv2.GaussianBlur(cv2.erode(c, K), (0, 0), 1.2))
        if c.max() < .05: continue
        uu, vv = (u + ol[0][..., 0] * agua, v + ol[0][..., 1] * agua) if ol else (u, v)
        s = cv2.remap(r['s'], uu, vv, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); b = cv2.remap(r['b'], u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        D = B - b
        if HAY_MOV:                             # a shadow that moves: the sky of the 3D scene tints it blue-green, the finished stills do not
            lu = D.mean(2, keepdims=True); f = np.clip(-lu / .5, 0, 1); g3 = D[..., 1:2] - (D[..., :1] + D[..., 2:]) / 2; br = (D[..., :1] - D[..., 2:]) / 2 * (1 - .6 * f); g3 = g3 * (1 - .8 * f) - .03 * f
            D = np.concatenate([lu + br - g3 / 3, lu + g3 * 2 / 3, lu - br - g3 / 3], 2)
        bajo = suave(D, c, 28); alto = D - bajo
        if not HAY_MOV: alto = np.clip(alto, -.4, .4)             # fixed light: a big sudden change is a reflection that moved, not a surface
        else: c = c * np.exp(-np.maximum(np.abs(D).max(2) - .6, 0) * 1.5)      # moving shadow: prefer the still with the same light
        alto = np.where(visto[..., None], 0, alto)
        if a.lago and (c * agua).sum() > 50:    # the lake does not follow the reflections of the 3D render, only the exposure
            fijo = (c > .5) & ~visto & ~mov; bajo = np.where(agua[..., None], np.median(D[fijo][::7], 0) if fijo.sum() > 2000 else 0, bajo)
        L = s + bajo + alto - B
        if ol: L = L + (ol[1] * agua)[..., None]
        # where a still ends, its weight fades over a wide strip, so the next still takes over without a visible line
        orla = np.clip(np.minimum(np.minimum(u, w - 1 - u) / (.11 * w), np.minimum(v, h - 1 - v) / (.11 * h)), 0, 1)
        lejos = (z > 25) | visto                # sky, landscape and water: no outlines there to hide the border of a still, so its own finish fades too
        m = lejos & bien
        if m.any():                             # the strip is as wide as the piece of frame the still does not reach: none at its own frame, so nothing pops
            o = 1.0
            for x, lado in ((u, w), (w - 1 - u, w), (v, h), (h - 1 - v, h)): o = np.minimum(o, np.clip(x / np.clip(-2 * float(x[m].min()), .01, .07 * lado), 0, 1))
            c = np.where(lejos, np.minimum(c, o), c).astype(np.float32)
            if a.lago and (m & agua).any():     # two stills never paint exactly the same water: there the strip is much wider
                o = 1.0; ma = m & agua
                for x, lado in ((u, w), (w - 1 - u, w), (v, h), (h - 1 - v, h)): y = np.clip(x / np.clip(-14 * float(x[ma].min()), .01, .25 * lado), 0, 1); o = o * y * y * (3 - 2 * y)
                c = np.where(agua, np.minimum(c, o), c).astype(np.float32)
        c = np.where(c < .01, 0, c).astype(np.float32); p = c.astype(np.float64) * tiempo(t, k) * np.clip(z / d * r['f'] / F, .25, 1) ** 2 * 10 ** (-4 * (1 - np.minimum(orla, near(r['fin'], cv2.INTER_LINEAR)))); num += L * p[..., None]; den += p; conf = np.maximum(conf, c)
        if blando.any(): y = np.clip(np.minimum(orla, near(r['fin'], cv2.INTER_LINEAR)), 0, 1); capas.append((*turno(t, k), (c * y * y * (3 - 2 * y) * blando).astype(np.float32), L.astype(np.float32)))
    L = (num / np.maximum(den, 1e-60)[..., None]).astype(np.float32)
    if capas:                                   # sky and open water have no detail to hide a change of still: each one fades out long before its border and leaves its place to the next
        S = sum(T * q for T, _, q, _ in capas); D2 = np.maximum(sum(e * q for _, e, q, _ in capas), 1e-6); W = [q * (T + np.clip(1 - S, 0, 1) * e / D2) for T, e, q, _ in capas]
        sw = sum(W); v = np.clip(sw / .02, 0, 1)[..., None] * blando[..., None]; L = L * (1 - v) + sum(x[..., None] * l for x, (_, _, _, l) in zip(W, capas)) / np.maximum(sw, 1e-6)[..., None] * v; L = L.astype(np.float32)
    ff = fondo(t, B, z, kd) if FONDOS else None
    if ff: conf = np.where(ff[1] > .02, 0, conf).astype(np.float32)     # what the stills painted behind the glass does not count, not even to fill next to it
    g = cv2.cvtColor(bt, 6); cielo = kd == 7
    if cielo.any():                             # clouds have no outlines: a soft change hides the borders of each still
        cs = cv2.GaussianBlur(cv2.erode(conf * cielo, np.ones((9, 9), np.uint8)), (0, 0), 5) * cielo
        conf = np.where(cielo, np.minimum(conf, cs * 1.3), conf).astype(np.float32)
    if conf.max() > .05:                        # sky borrows from sky, water from water, hills from hills
        R = None; lejano = (z > 25) & ~cielo & ~agua
        for m in (cielo, agua, lejano):
            if m.mean() < .002 or m.all(): continue
            if (conf * m).sum() < .05 * m.sum(): continue
            if R is None: R = relleno(L, conf, g)
            R = np.where(m[..., None], relleno(L, conf * m, g), R)
        if a.lago and (conf * agua).sum() > max(.05 * agua.sum(), 50): R = np.where(agua[..., None], lago(B + L, conf * agua) - B, relleno(L, conf, g) if R is None else R)
        L = L * conf[..., None] + (relleno(L, conf, g) if R is None else R) * (1 - conf[..., None])
    if ff:
        fL, fc = ff; L = L * (1 - fc[..., None]) + fL * fc[..., None]; conf = np.maximum(conf, fc)
    im = np.exp(B + np.clip(L, -2.2, 2.2)) - 6
    if ff:                                      # one soft pixel where the backdrop meets a frame, a tap or a leaf
        m = (fc > .02).astype(np.uint8); o = cv2.GaussianBlur((cv2.dilate(m, K) - cv2.erode(m, K)).astype(np.float32), (0, 0), .6)[..., None]; im = im * (1 - .6 * o) + cv2.GaussianBlur(im, (0, 0), .7) * .6 * o
    return np.clip(im, 0, 255).astype(np.uint8), float((conf > .5).mean())


if a.png: os.makedirs(a.png, exist_ok=True)
if a.ver:
    fr = [int(x) for x in a.ver[0].split(',')]
    with ThreadPoolExecutor(a.hilos) as ex: R = list(ex.map(cuadro, fr))
    for t, (im, _) in zip(fr, R):
        if a.png: cv2.imwrite(os.path.join(a.png, f'{t:04d}.png'), im)
    W = 1920 // len(fr); H = W * h // w; r = lambda im, s: cv2.putText(cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA), s, (8, 22), 0, .6, (0, 0, 255), 2)
    cv2.imwrite(a.ver[1], np.vstack([np.hstack([r(base(t), f'3D {t}') for t in fr]), np.hstack([r(im, f'{t}: {100 * c:.0f}%') for t, (im, c) in zip(fr, R)])]), [1, 90])
    print('covered by a still:', ', '.join(f'{t}: {100 * c:.0f}%' for t, (_, c) in zip(fr, R))); sys.exit()
if a.rango:
    i0, i1 = (int(v) for v in a.rango.split(':')); cola = [t for t in range(i0, min(i1, n)) if not os.path.exists(os.path.join(a.png, f'{t:04d}.png'))]
    def uno(t):
        im, c = cuadro(t); cv2.imwrite(os.path.join(a.png, f'_{t:04d}.png'), im); os.replace(os.path.join(a.png, f'_{t:04d}.png'), os.path.join(a.png, f'{t:04d}.png')); return c
    with ThreadPoolExecutor(a.hilos) as ex: cob = list(ex.map(uno, cola))
    print(f'{i0}:{i1}', len(cola), 'frames done' + (f'; covered by a still: mean {100 * np.mean(cob):.0f}%, worst {100 * min(cob):.0f}% at frame {cola[int(np.argmin(cob))]}' if cola else '')); sys.exit()
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', a.fps, '-i', '-', '-c:v', 'libx264', '-crf', a.crf,
                      '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
cob = []
with ThreadPoolExecutor(a.hilos) as ex:
    for t, (im, c) in enumerate(ex.map(cuadro, range(n))):
        p.stdin.write(im.tobytes()); cob.append(c)
        if a.png: cv2.imwrite(os.path.join(a.png, f'{t:04d}.png'), im)
p.stdin.close(); p.wait()
print(n, 'frames; covered by a still: mean %.0f%%, worst %.0f%% at frame %d' % (100 * np.mean(cob), 100 * min(cob), int(np.argmin(cob))))
