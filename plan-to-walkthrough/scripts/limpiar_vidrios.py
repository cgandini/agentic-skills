#!/usr/bin/env python3
"""Erase from a finished still the strip of landscape that touches window frames, taps, plants and every other near object.

    python3 limpiar_vidrios.py still.png pass.npz out.png [--ancho 14] [--lejos 8]

A generator repaints a tap or a window frame some pixels away from the model. The difference is invisible in the still, but the landscape behind is
far away, so when the camera moves it slides out from behind the frame as a ghost line or patch. The strip is saved transparent, and
proyectar_exacto.py does not use transparent areas: another still, or the toned 3D frame, shows there. For interior stills with a view.
Keep the original: write to another name or folder. --ancho: strip width in pixels of a 1280 wide frame. --lejos: metres from which it is landscape.
"""
import argparse, cv2, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('still'); ap.add_argument('pase'); ap.add_argument('out'); ap.add_argument('--ancho', type=int, default=14); ap.add_argument('--lejos', type=float, default=8); a = ap.parse_args()
im = cv2.imread(a.still, cv2.IMREAD_UNCHANGED); d = np.load(a.pase); far = ((d['z'] > a.lejos) | (d['k'] == 7)).astype(np.uint8); h, w = far.shape; r = round(a.ancho * w / 1280)
bien = cv2.erode(far, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)), borderValue=1); m = cv2.resize(np.where((far > 0) & (bien == 0), 0, 255).astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
if im.shape[2] == 4: m = np.minimum(m, im[..., 3])
cv2.imwrite(a.out, np.dstack([im[..., :3], m])); print(f'{a.out}: erased {(m == 0).mean():.1%} of the still')
