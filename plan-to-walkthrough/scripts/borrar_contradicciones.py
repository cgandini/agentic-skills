#!/usr/bin/env python3
"""Erases (transparent) in a finished still what contradicts the 3D at the water's edge. The holes are then filled by the neighbouring stills or by the 3D frame.
  P borrar_contradicciones.py STILL.png=PASS.npz ... [--orilla 45] [--agua 330] [--copias folder]
Solid of the model painted as water (a shrub that turned into a pale blue cut-out), and water of the model painted as land (a tuft that floats).
--orilla: metres up to which a solid counts as the near shore. --agua: metres up to which the water is checked. The first version of each still is kept in --copias.
Look at the result (transparent = magenta) before computing the shot: `az` below is blue minus red, and a lake at sunset may need other limits."""
import argparse, os, shutil
import cv2, numpy as np
a = argparse.ArgumentParser(); a.add_argument('fotos', nargs='+'); a.add_argument('--orilla', type=float, default=45); a.add_argument('--agua', type=float, default=330)
a.add_argument('--limites', default='-20,-36', help='blue minus red: solid is water above the first, water is land below the second'); a.add_argument('--copias'); a = a.parse_args()
l1, l2 = map(float, a.limites.split(','))
for x in a.fotos:
    f, p = x.rsplit('=', 1); n = os.path.basename(f)[:-4]; dc = a.copias or os.path.join(os.path.dirname(f), 'originales'); os.makedirs(dc, exist_ok=True); o = os.path.join(dc, n + '-antes-orilla.png')
    if not os.path.exists(o): shutil.copy2(f, o)
    A = cv2.imread(o, -1); h, w = A.shape[:2]; e = w / 1280
    if A.shape[2] == 3: A = np.dstack([A, np.full((h, w), 255, np.uint8)])
    q = np.load(p); z = cv2.resize(q['z'].astype(np.float32), (w, h), interpolation=0); k = cv2.resize(q['k'], (w, h), interpolation=0)
    c = cv2.GaussianBlur(A[:, :, :3], (0, 0), 1.2).astype(int); az = c[:, :, 0] - c[:, :, 2]; agua = k == 1; y = np.arange(h)[:, None] > h * .5
    al = cv2.dilate((agua & (z < 600)).astype(np.uint8), np.ones((int(15 * e), int(41 * e)))) > 0
    m1 = (k == 0) & (z > 4) & (z < a.orilla) & al & (az > l1) & y; m2 = agua & (z < a.agua) & (az < l2) & y
    m = cv2.dilate(cv2.morphologyEx((m1 | m2).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2))), np.ones((5, 5))) > 0
    A[m, 3] = 0; cv2.imwrite(f, A); print(n, 'solid painted as water', int(m1.sum()), '| water painted as land', int(m2.sum()))
