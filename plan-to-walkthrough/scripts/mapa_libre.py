"""Where a person can walk: free-space map and floor height of the whole plan. Runs inside Blender.

    blender -b -P mapa_libre.py -- recorrido.json --gancho escena_x.py --zona x0,y0,x1,y1 --out mapa.npz

One load of the scene, then the camera path is designed outside Blender in seconds against the saved map (camara.py reads it).
Saves: x0, y0, paso, z (floor height), ocupado (something between the knee and the eyes in that cell), dist (metres to it).
"""
import argparse
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector
import camara
import previa

ap = argparse.ArgumentParser()
ap.add_argument("recorrido")
ap.add_argument("--gancho", default=os.path.join(previa.AQUI, "gancho_modelo.py"))
ap.add_argument("--zona", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--paso", type=float, default=0.05)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
proy, g = camara.cargar(a.recorrido), previa.cargar_gancho(a.gancho)
if getattr(g, "BLEND", None) and bpy.data.filepath != g.BLEND:
    bpy.ops.wm.open_mainfile(filepath=g.BLEND)
if hasattr(g, "configurar"):
    g.configurar(proy)
g.armar("workbench")
x0, y0, x1, y1 = map(float, a.zona.split(","))
h, zs = a.paso, proy.get("suelo_z", 0.0)
xs, ys = np.arange(x0, x1, h), np.arange(y0, y1, h)
piso = previa.malla(g.suelo, ((x0 - 1, y0 - 1, -50), (x1 + 1, y1 + 1, 50)))[0]
z = np.full((len(ys), len(xs)), np.nan, np.float32)
for j, y in enumerate(ys):
    for i, x in enumerate(xs):
        p = piso.ray_cast(Vector((x, y, proy.get("suelo_desde", 1.4))), Vector((0, 0, -1)))[0]
        if p is not None:
            z[j, i] = p.z
def vecinos(m, f, r=2):
    b = np.pad(m, r, mode="edge")
    return f(np.stack([b[r + dj:b.shape[0] - r + dj, r + di:b.shape[1] - r + di] for dj in range(-r, r + 1) for di in range(-r, r + 1)]), axis=0)
z = vecinos(vecinos(z, np.nanmax), np.nanmin)
obst = previa.malla(g.obstaculo, ((x0 - .5, y0 - .5, -1), (x1 + .5, y1 + .5, 3)))[0]
oc = np.zeros(z.shape, bool)
base = np.where(np.isfinite(z), z, zs)
for j, y in enumerate(ys):
    for i, x in enumerate(xs):
        f = float(base[j, i])
        if obst.ray_cast(Vector((x, y, f + 1.75)), Vector((0, 0, -1)), 1.5)[0] is not None:   # tops of things, 25 cm to 1.75 m
            oc[j, i] = True
            continue
        for a_ in (0.3, 0.6, 1.0, 1.4, 1.65):                                                 # vertical faces crossing the cell
            if obst.ray_cast(Vector((x, y, f + a_)), Vector((1, 0, 0)), h)[0] is not None or obst.ray_cast(Vector((x, y, f + a_)), Vector((0, 1, 0)), h)[0] is not None:
                oc[j, i] = True
                break
np.savez_compressed(a.out, x0=x0, y0=y0, paso=h, z=z, ocupado=oc)
print(f"[mapa] {z.shape} cells, occupied {oc.mean():.1%}, floor {np.nanmin(z):.2f}..{np.nanmax(z):.2f}", flush=True)
