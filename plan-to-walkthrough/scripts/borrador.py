#!/usr/bin/env python3
"""Draft of a continuous take: grey frames -> video with the clock and the name of each stretch, so a correction can say "second 48".

    python3 borrador.py recorrido-continuo.json --cuadros previa/continuo/cuadros/workbench-640/C01 --out previa/continuo/borrador.mp4
"""
import argparse, glob, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camara
from previa import fuente

ap = argparse.ArgumentParser(); ap.add_argument("recorrido"); ap.add_argument("--cuadros", required=True); ap.add_argument("--out", required=True); ap.add_argument("--ancho", type=int, default=1280)
a = ap.parse_args(); proy = camara.cargar(a.recorrido); p = camara.planear(proy)[0]; ks = proy["tomas"][0]["paradas"]
faltan = [i for i in range(p["n"]) if not os.path.exists(f"{a.cuadros}/{i:04d}.jpg")]
if faltan: sys.exit(f"{len(faltan)} frames missing, first {faltan[0]}")
W, H = a.ancho, a.ancho * 9 // 16; f1, f2 = fuente(26, True), fuente(26)
nombres = [next(ks[j]["nombre"] for j in range(i, -1, -1) if ks[j]["nombre"]) for i in range(len(ks))]
out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(proy["fps"]), "-i", "-", "-c:v", "libx264", "-crf", "22", "-preset", "fast",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
for i in range(p["n"]):
    im = Image.open(f"{a.cuadros}/{i:04d}.jpg").resize((W, H), Image.Resampling.BICUBIC); d = ImageDraw.Draw(im, "RGBA")
    t = p["t"][i]; s, nom = f"{t:.0f} s", nombres[max(0, int(np.searchsorted(p["claves"], t, side="right")) - 1)]
    w = 78 + d.textlength(nom, font=f2) + 24; d.rectangle((24, H - 72, 24 + w, H - 24), fill=(0, 0, 0, 150)); d.text((40, H - 64), s, font=f1, fill="white"); d.text((40 + 72, H - 64), nom, font=f2, fill="white")
    out.stdin.write(im.tobytes())
out.stdin.close(); out.wait(); print(a.out, p["n"], "frames", f"{p['dur']:.1f} s", f"{os.path.getsize(a.out) / 1e6:.0f} MB")
