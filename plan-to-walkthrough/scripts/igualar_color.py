#!/usr/bin/env python3
"""Give a Flow clip the colour and contrast of its finished stills (0 credits).

  python3 igualar_color.py clip.mp4 out.mp4 --par 93:still_93.png --par 176:still_176.png [--fuerza 1.0] [--crf 15]

Flow often keeps the geometry of the 3D base but finishes the clip more timidly than the still.
Each --par is <frame of the clip>:<finished still of that same frame>. One smooth colour curve is
fitted on all pairs and applied to every frame, so nothing flickers and no edge moves. It moves
colour only: it cannot add texture. Use the frame numbers of the clip BEFORE suavizar_flow.py and run
this one first. Needs ffmpeg, numpy, opencv.
"""
import argparse, subprocess
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('--par', action='append', required=True)
ap.add_argument('--fuerza', type=float, default=1.0); ap.add_argument('--crf', default='15')
a = ap.parse_args()
cap = cv2.VideoCapture(a.src); fps = cap.get(cv2.CAP_PROP_FPS); fr = []
while True:
    ok, f = cap.read()
    if not ok: break
    fr.append(f)
h, w = fr[0].shape[:2]


def feat(x):                       # cubic polynomial of B, G, R in 0..1
    b, g, r = x[:, 0], x[:, 1], x[:, 2]
    return np.stack([np.ones_like(b), b, g, r, b*b, g*g, r*r, b*g, b*r, g*r, b**3, g**3, r**3, b*b*g, b*b*r, g*g*b, g*g*r, r*r*b, r*r*g, b*g*r], 1)


X, Y = [], []
for p in a.par:
    n, path = p.split(':', 1); ref = fr[int(n)]
    img = cv2.resize(cv2.imread(path), (w, h), interpolation=cv2.INTER_CUBIC)
    gris = lambda z: cv2.GaussianBlur(cv2.cvtColor(z, 6), (0, 0), 2).astype(np.float32)
    cc, M = cv2.findTransformECC(gris(ref), gris(img), np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, (3, 80, 1e-5))
    img = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    print(f'frame {n}: match {cc:.3f}' + ('' if cc > .9 else '   LOW: is it the same frame?'))
    q = lambda z: cv2.resize(cv2.GaussianBlur(z, (0, 0), 1.5), (w // 4, h // 4), interpolation=cv2.INTER_AREA)[6:-6, 6:-6].reshape(-1, 3).astype(np.float64) / 255
    X.append(q(ref)); Y.append(q(img))
X, Y = np.vstack(X), np.vstack(Y); peso = np.ones(len(X))
for _ in range(4):                 # robust: pixels that differ in content, not in colour, count less
    A = feat(X) * peso[:, None]; D = feat(X); I = np.zeros((20, 3)); I[1, 0] = I[2, 1] = I[3, 2] = 1
    C = I + np.linalg.solve(A.T @ D + 1e-3 * len(X) * np.eye(20), A.T @ (Y - D @ I))      # pulled towards "no change"
    e = np.abs(D @ C - Y).max(1); peso = 1 / (1 + (e / .06) ** 2)
print(f'mean colour distance {np.abs(X - Y).mean() * 255:.1f} -> {np.abs(feat(X) @ C - Y).mean() * 255:.1f} of 255')
N = 33; g = np.linspace(0, 1, N); B, G, R = np.meshgrid(g, g, g, indexing='ij'); P = np.stack([B, G, R], -1).reshape(-1, 3)
lut = np.clip(P + a.fuerza * (feat(P) @ C - P), 0, 1).reshape(N, N, N, 3)
cube = a.dst + '.cube'
with open(cube, 'w') as fh:
    fh.write(f'LUT_3D_SIZE {N}\n')
    for i in range(N):
        for j in range(N):
            for k in range(N): fh.write('%.5f %.5f %.5f\n' % tuple(lut[i, j, k][::-1]))    # red varies fastest
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.src, '-vf', f"lut3d=file='{cube}':interp=tetrahedral", '-an', '-c:v', 'libx264', '-crf', a.crf,
                '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.dst], check=True)
print(len(fr), 'frames at', round(fps, 2), '->', a.dst)
