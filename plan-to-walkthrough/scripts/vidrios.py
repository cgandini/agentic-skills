"""Exact position of every pane of glass, for paisaje_fijo.py --vidrios: a landscape seen through a tinted pane is not the landscape seen directly.

    blender -b -P vidrios.py -- recorrido.json --gancho escena_x.py --salida previa      -> previa/vidrios.npz  (tri = triangles in metres, nombre)"""
import os, re, sys
import bpy
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camara, previa  # noqa: E402
NOMBRE = re.compile(r"vidrio|glass", re.I)                 # same rule as pases.py

a = previa.opciones(); proy = camara.cargar(a.recorrido); g = previa.cargar_gancho(a.gancho)
if hasattr(g, "configurar"): g.configurar(proy)
if getattr(g, "BLEND", None) and bpy.data.filepath != g.BLEND: bpy.ops.wm.open_mainfile(filepath=g.BLEND)
g.armar("cycles"); mov = {n for p in camara.planear(proy, []) for n in g.moviles(p["toma"])}; T, N = [], []
for ob in bpy.data.objects:
    if ob.type != "MESH" or ob.hide_render: continue
    ks = [(g.clase(ob, s.material.name) if hasattr(g, "clase") and s.material else None) or ("vidrio" if s.material and NOMBRE.search(s.material.name) else None) for s in ob.material_slots]
    if "vidrio" not in ks: continue
    me = ob.data; me.calc_loop_triangles(); M = ob.matrix_world; n = 0
    for t in me.loop_triangles:
        if t.material_index < len(ks) and ks[t.material_index] == "vidrio": T.append([M @ me.vertices[i].co for i in t.vertices]); N.append(ob.name); n += 1
    print("[vidrios]", ob.name, n, "triangles", "MOVES" if ob.name in mov else "", flush=True)
np.savez_compressed(os.path.join(a.salida, "vidrios.npz"), tri=np.array(T, np.float32).reshape(-1, 3, 3), nombre=np.array(N)); print("[vidrios]", len(T), "triangles", flush=True)
