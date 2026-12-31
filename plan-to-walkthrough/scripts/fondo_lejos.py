"""fondo_lejos.py : a far landscape that jumps from one frame to the next, taken from later frames where it is right.
What is very far away does not move when the camera walks, only when it turns, so turning the view is exact. Nothing near is touched.

    P fondo_lejos.py --cuadros DIR --pases DIR --rango 2396:2416 --desde 2420,2428,2436 --out DIR

--rango A:B   frames to repair (B not included)
--desde       good frames, in order of preference
--clase       kind of surface in the passes (default 7 = beyond the house: sky and landscape)
Points that no good frame shows stay as they were: the number printed is how many were repaired.
Only for what is seen beyond about 100 m. For the whole take use paisaje_fijo.py; this is for a window that jumps in one place."""
import argparse, os
import cv2, numpy as np
a = argparse.ArgumentParser(); [a.add_argument('--' + k, required=True) for k in ('cuadros', 'pases', 'rango', 'desde', 'out')]
a.add_argument('--clase', type=int, default=7); a = a.parse_args()

def leer(d, t, ext):
    for n in (f'{t}', f'{t:04d}'):
        for e in ext:
            if os.path.exists(f'{d}/{n}.{e}'): return f'{d}/{n}.{e}'
    raise SystemExit(f'frame {t} is not in {d}')
cuadro = lambda t: cv2.imread(leer(a.cuadros, t, ('png', 'jpg'))).astype(np.float32)
lejos = lambda t: np.load(leer(a.pases, t, ('npz',)))['k'] == a.clase
if os.path.realpath(a.out) == os.path.realpath(a.cuadros): raise SystemExit('--out must be another folder')
A, B = map(int, a.rango.split(':')); os.makedirs(a.out, exist_ok=True)
c = np.load(a.pases + '/camara.npz'); F = np.ravel(c['f']).astype(float); H, W = cuadro(A).shape[:2]
if lejos(A).shape != (H, W): raise SystemExit('frames and passes have different sizes')
x, y = np.meshgrid(np.arange(W), np.arange(H))
S = [(s, cuadro(s), cv2.erode(lejos(s).astype(np.uint8), np.ones((5, 5)))) for s in map(int, a.desde.split(','))]
for t in range(A, B):
    I, m = cuadro(t), lejos(t); N = np.zeros_like(I); ok = np.zeros(m.shape, bool)
    D = np.dstack([(x + .5 - W / 2) / F[t], -(y + .5 - H / 2) / F[t], -np.ones_like(x, float)]) @ c['R'][t].T
    for s, J, M in S:
        q = D @ c['R'][s]
        with np.errstate(divide='ignore', invalid='ignore'):
            u, v = (q[..., 0] / -q[..., 2] * F[s] + W / 2 - .5).astype(np.float32), (-q[..., 1] / -q[..., 2] * F[s] + H / 2 - .5).astype(np.float32)
        g = (cv2.remap(M, u, v, cv2.INTER_NEAREST) > 0) & (q[..., 2] < 0) & m & ~ok
        N[g] = cv2.remap(J, u, v, cv2.INTER_LINEAR)[g]; ok |= g
    hueco = (cv2.dilate(ok.astype(np.uint8), np.ones((9, 9))) > 0) & m & ~ok          # thin rim beside frames and plants
    if hueco.any():
        w = cv2.GaussianBlur(ok.astype(np.float32), (0, 0), 3) + 1e-5
        N[hueco] = np.dstack([cv2.GaussianBlur(N[..., i] * ok, (0, 0), 3) / w for i in range(3)])[hueco]; ok |= hueco
    I[ok] = N[ok]; cv2.imwrite(f'{a.out}/{t}.png', I.clip(0, 255).astype(np.uint8)); print(t, int(ok.sum()), end=' ', flush=True)
print()
