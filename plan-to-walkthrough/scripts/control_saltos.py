#!/usr/bin/env python3
"""Look for pops and flicker: change between neighbouring frames of the finished clip that the 3D frames do not have.

  python3 control_saltos.py <3D frames folder or mp4> <finished.mp4>
A peak above about 2.5 times the median, or a brightness step above about 1.5 (of 255), deserves a look at that frame: it can be
a pop, or simply a window that comes into view. It does not judge the picture, only its continuity.
"""
import os, sys
import cv2, numpy as np

base, clip = sys.argv[1:3]
vb = None if os.path.isdir(base) else cv2.VideoCapture(base); vc = cv2.VideoCapture(clip); chico = lambda z: cv2.resize(z, (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32)
pf = pb = None; J, L, i = [], [], 0
while True:
    ok, f = vc.read()
    if not ok: break
    b = cv2.imread(os.path.join(base, f'{i:04d}.png')) if vb is None else vb.read()[1]
    if b is None: break
    f, b = chico(f), chico(b)
    if pf is not None:
        J.append(np.percentile(np.abs((f - pf) - (b - pb)).mean(2), 99)); L.append(abs(f.mean() - pf.mean() - (b.mean() - pb.mean())))
    pf, pb = f, b; i += 1
J, L = np.array(J), np.array(L); m = float(np.median(J)); peor = [int(x) + 1 for x in np.argsort(-J)[:4]]
print(f"{'LOOK' if J.max() > 2.5 * m or L.max() > 1.5 else 'OK'}  {i} frames  change: median {m:.1f}, max {J.max():.1f} at frames {peor}  brightness step: max {L.max():.2f} at frame {int(L.argmax()) + 1}")
