#!/usr/bin/env python3
"""One light for the whole take: every point of the house keeps the same brightness and colour from the first frame where it is seen to the last.
The stills finished one by one never have exactly the same light, so a wall drifts from warm to grey while the camera moves. Here, for every point of
the house (exact depth from pases.py), the finish is compared with the 3D render, whose light does not drift; the average of the whole take is what stays.
  luz_fija.py medir  --pases DIR --base DIR --video finished.mp4|DIR --mapa luz.npz [--voxel 0.12] [--paso 4]
  luz_fija.py aplicar --pases DIR --base DIR --video finished.mp4|DIR --mapa luz.npz --rango A:B --png DIR [--fuerza 1]
Only the light changes, never a texture or an edge. Water, mirrors, plants, glass, shine and what is farther than --lejos metres stay as they are. With a folder, frames are 0000.png."""
import argparse, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('modo', choices=('medir', 'aplicar')); ap.add_argument('--pases', required=True); ap.add_argument('--base', required=True); ap.add_argument('--video', required=True); ap.add_argument('--mapa', required=True)
ap.add_argument('--voxel', type=float, default=.12); ap.add_argument('--paso', type=int, default=4); ap.add_argument('--lejos', type=float, default=60); ap.add_argument('--rango', default=''); ap.add_argument('--png', default='')
ap.add_argument('--suave', type=float, default=6, help='width of the light that is compared, in pixels of a quarter-size frame: 6 = light of a wall, 2 = shadow of one stone'); ap.add_argument('--fuerza', type=float, default=1.0); ap.add_argument('--fps', type=float, default=24); ap.add_argument('--hilos', type=int, default=6); ap.add_argument('--piso', type=float, default=.35, help='share of the correction on the floor, whose shine changes with the view'); ap.add_argument('--alto-piso', type=float, default=.06); ap.add_argument('--desde', type=int, default=0, help='frame number of the first frame of the video')
a = ap.parse_args(); cv2.setNumThreads(1)
c = np.load(os.path.join(a.pases, 'camara.npz')); POS, ROT, F = c['pos'], c['R'], np.ravel(c['f']).astype(float); W, H = (int(v) for v in c['tam']); N = len(POS); Q = 4; w, h = W // Q, H // Q
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
LOG = lambda im: np.log(im.astype(np.float32) + 6)


def pase(t):
    d = np.load(os.path.join(a.pases, f'{t:04d}.npz')); z, k = d['z'][Q // 2::Q, Q // 2::Q], d['k'][Q // 2::Q, Q // 2::Q]
    return z, ((k == 0) & (z < a.lejos)).astype(np.float32)


def mundo(t, z):
    f = F[min(t, len(F) - 1)] / Q
    return np.dstack([(xx + .5 - w / 2) / f, -(yy + .5 - h / 2) / f, -np.ones_like(xx)]) * z[..., None] @ ROT[t].T + POS[t]


def bajo(D, m, z, s=None):                                 # blur that stays on its own surface: neighbours at another depth do not count
    s = s or a.suave; sal = np.zeros_like(D); peso = np.zeros(m.shape, np.float32); lz = np.log(np.clip(z, .1, 500)); capas = np.arange(np.floor(lz[m > 0].min() / .18), np.ceil(lz[m > 0].max() / .18) + 1) if (m > 0).any() else []
    for q in capas:                                     # soft depth layers
        v = m * np.clip(1 - abs(lz / .18 - q), 0, 1)
        if v.max() <= 0: continue
        g = cv2.GaussianBlur(v, (0, 0), s); D1 = cv2.GaussianBlur(D * v[..., None], (0, 0), s) / np.maximum(g, 1e-4)[..., None]; sal += D1 * v[..., None]; peso += v
    return sal / np.maximum(peso, 1e-4)[..., None]


def chica(im): return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
def base(t): return chica(cv2.imread(os.path.join(a.base, f'{t:04d}.png'), cv2.IMREAD_REDUCED_COLOR_2))


def cuadros(L):                                         # finished frames, full size, in order
    if os.path.isdir(a.video): yield from ((t, cv2.imread(os.path.join(a.video, f'{t:04d}.png'))) for t in L); return
    i0 = L[0] - a.desde; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{max(0, i0 - .25) / a.fps:.5f}', '-i', a.video, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-'], stdout=subprocess.PIPE); S = set(L)
    for t in range(L[0], L[-1] + 1):
        r = p.stdout.read(W * H * 3)
        if len(r) < W * H * 3: break
        if t in S: yield t, np.frombuffer(r, np.uint8).reshape(H, W, 3)
    p.kill()


def razon(t, im):
    z, m = pase(t); fin = chica(im).astype(np.float32); b = base(t).astype(np.float32)
    m = m * ((fin.max(2) < 246) & (b.max(2) < 246))     # burnt pixels say nothing
    lb = np.log(b + 6); return z, m, bajo(np.dstack([np.log(fin + 6) - lb, lb.mean(2)]), m, z)       # 4th channel: light of the 3D render itself


A, B = (int(v) for v in a.rango.split(':')) if a.rango else (0, N)
CLAVE = lambda I: (I[..., 0] + 2048) * (1 << 24) + (I[..., 1] + 2048) * (1 << 12) + (I[..., 2] + 2048)
if a.modo == 'medir':
    K, V = [], []
    def uno(p):
        t, im = p; z, m, D = razon(t, im); q = m > 0; k = CLAVE(np.floor(mundo(t, z)[q] / a.voxel).astype(np.int64)); u, i = np.unique(k, return_inverse=True); n = np.bincount(i)
        peso = np.minimum(n, 12).astype(np.float32)     # a close-up does not outvote the other views
        return u, np.c_[[np.bincount(i, D[q][:, j]) / n * peso for j in range(4)]].T, peso
    with ThreadPoolExecutor(a.hilos) as ex: R = list(ex.map(uno, cuadros(list(range(A, B, a.paso)))))
    k = np.concatenate([r[0] for r in R]); u, i = np.unique(k, return_inverse=True); p = np.concatenate([r[2] for r in R]); s = np.concatenate([r[1] for r in R])
    P = np.bincount(i, p); M = np.c_[[np.bincount(i, s[:, j]) / P for j in range(4)]].T.astype(np.float32)
    np.savez_compressed(a.mapa, k=u, m=M, p=P.astype(np.float32), voxel=a.voxel); print(f'{len(u)} points of the house, seen in {len(R)} frames')
else:
    d = np.load(a.mapa); KK, MM, PP, vx = d['k'], d['m'], d['p'], float(d['voxel']); os.makedirs(a.png, exist_ok=True)

    def mapa(X):
        G = X / vx - .5; I = np.floor(G).astype(np.int64); f = (G - I).astype(np.float32); s = np.zeros((*X.shape[:2], MM.shape[1]), np.float32); p = np.zeros(X.shape[:2], np.float32)
        for o in range(8):
            v = np.array([o & 1, o >> 1 & 1, o >> 2 & 1]); k = CLAVE(I + v); j = np.minimum(np.searchsorted(KK, k), len(KK) - 1); q = (KK[j] == k) * np.prod(np.where(v, f, 1 - f), axis=2) * np.minimum(PP[j], 40); s += MM[j] * q[..., None]; p += q
        return s / np.maximum(p, 1e-6)[..., None], p > 1e-3

    def uno(q):
        t, im = q; z, m, D = razon(t, im); X = mundo(t, z); M, hay = mapa(X); m2 = m * hay; E = (M - D)[..., :3]
        cree = np.clip((.5 - np.abs(M - D)[..., 3]) / .3, 0, 1) * np.clip((.7 - np.abs(E).max(2)) / .35, 0, 1)                    # glass and shine: the render itself changes with the view there, so it is not drift
        E = E * (cree * np.where(X[..., 2] < a.alto_piso, a.piso, 1) * np.clip((a.lejos - z) / (.3 * a.lejos), 0, 1))[..., None]; C = bajo(E, m2, z, min(2, a.suave / 2)) * a.fuerza
        g = cv2.GaussianBlur(m2, (0, 0), 2); zz = np.load(os.path.join(a.pases, f'{t:04d}.npz')); Z, k = zz['z'], zz['k']; m1 = ((k == 0) & (Z < a.lejos)).astype(np.float32)
        S = np.zeros((H, W, 3), np.float32); peso = np.zeros((H, W), np.float32); lz, lZ = np.log(np.clip(z, .1, 500)), np.log(np.clip(Z, .1, 500))      # back to full size without crossing an edge
        for dy in (0, 1):
            for dx in (0, 1):
                X = (np.arange(W) + .5) / Q - .5; Y = (np.arange(H) + .5) / Q - .5; ix = np.clip(np.floor(X).astype(int) + dx, 0, w - 1); iy = np.clip(np.floor(Y).astype(int) + dy, 0, h - 1); fx = X - np.floor(X); fy = Y - np.floor(Y)
                e = np.outer(fy if dy else 1 - fy, fx if dx else 1 - fx).astype(np.float32) * m2[iy][:, ix] * np.exp(-(abs(lz[iy][:, ix] - lZ) / .04) ** 2) + 1e-7 * m2[iy][:, ix]; S += C[iy][:, ix] * e[..., None]; peso += e
        S = S / np.maximum(peso, 1e-9)[..., None] * (m1 * (peso > 0))[..., None]
        S *= cv2.GaussianBlur(np.clip((250 - im.max(2).astype(np.float32)) / 22, 0, 1), (0, 0), 9)[..., None]      # burnt whites get no correction: fade it out before them, or its edge shows as a torn line
        sal = np.exp(LOG(im) + S) - 6; cv2.imwrite(os.path.join(a.png, f'{t:04d}.png'), np.clip(sal + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1]); return float(np.abs(C).mean())
    from collections import deque
    with ThreadPoolExecutor(a.hilos) as ex:
        cola, v = deque(), []
        for q in cuadros(list(range(A, B, a.paso if a.paso != 4 else 1))):
            cola.append(ex.submit(uno, (q[0], q[1].copy())))
            if len(cola) > 3 * a.hilos: v.append(cola.popleft().result())
        v += [x.result() for x in cola]
    print(f'{len(v)} frames, mean change of light {np.mean(v):.3f}')
