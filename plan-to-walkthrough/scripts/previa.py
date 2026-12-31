"""Clearance check, grey animatic and final base for the shots of a recorrido.json. Generic.

Inside Blender. A model made by modelo.py needs no --gancho: gancho_modelo.py is used and the .blend comes from "modelo" in the JSON.
Any other scene needs its own hook, a small .py with the project's functions:
    blender -b -P previa.py -- recorrido.json --gancho escena_x.py --suelo            measure the floor (once per model)
    blender -b -P previa.py -- recorrido.json --gancho escena_x.py --control          clearance only -> control.json
    blender -b -P previa.py -- recorrido.json --gancho escena_x.py --rendijas         gaps in the model seen from inside -> rendijas.jpg
    blender -b -P previa.py -- recorrido.json --gancho escena_x.py [--fotos 3]        grey frames (or only 3 stills per shot)
    blender -b -P previa.py -- recorrido.json --gancho escena_x.py --motor cycles --res 1280 --muestras 24     final base
  Common options: --tomas T03,T06   --cuadros DIR   A shot that fails limits or clearance is never rendered.
  Existing frames are kept, so a stopped batch resumes by running the same command. If the camera or any
  setting of a shot changed, its old frames are discarded. If the scene, the hook or its colours changed, add --rehacer once.
  --cuadro-medio 2 renders two consecutive middle frames: the second one's time is the cost of a frame without setup.
  On macOS "blender" is /Applications/Blender.app/Contents/MacOS/Blender.

Outside Blender (a python3 with numpy and Pillow, plus ffmpeg), from the frames already rendered:
    python3 previa.py recorrido.json --montar [--motor cycles --res 1280]     video, contact sheet and camera plan
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

import camara  # noqa: E402  (first: it explains a missing numpy)
import numpy as np  # noqa: E402

try:
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:
    bpy = None


def opciones() -> argparse.Namespace:
    argv = sys.argv[1:] if bpy is None else (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("recorrido")
    ap.add_argument("--gancho", default=os.path.join(AQUI, "gancho_modelo.py"), help="scene hook (.py); default: the one for models made by modelo.py")
    ap.add_argument("--motor", choices=("workbench", "cycles"), default="workbench")
    ap.add_argument("--res", type=int, default=960, help="width; height is 9/16 of it")
    ap.add_argument("--muestras", type=int, default=24)
    ap.add_argument("--tomas", default="", help="T01,T02 (default: all)")
    ap.add_argument("--fotos", type=int, default=0, help="only N evenly spaced stills per shot")
    ap.add_argument("--cuadro-medio", type=int, nargs="?", const=1, default=0, metavar="N",
                    help="only the middle frame of each shot; N consecutive ones to time a frame without the scene setup")
    ap.add_argument("--rango", default="", metavar="A:B", help="only frames A..B-1 of each shot: split a long take in lanes that run at the same time")
    ap.add_argument("--lista", default="", help="only these frames: 682,715,1022")
    ap.add_argument("--salto", type=int, default=1, help="only every Nth frame")
    ap.add_argument("--rehacer", action="store_true", help="discard existing frames (use it when the scene or its colours changed)")
    ap.add_argument("--suelo", action="store_true", help="measure the floor under the walk and exit")
    ap.add_argument("--control", action="store_true", help="clearance check only")
    ap.add_argument("--rendijas", action="store_true", help="look for gaps between walls, frames and ceiling, from every indoor shot")
    ap.add_argument("--montar", action="store_true", help="outside Blender: video, sheet and plan")
    ap.add_argument("--salida", default="previa")
    ap.add_argument("--cuadros", default="", help="frame folder (default: <salida>/cuadros)")
    return ap.parse_args(argv)


def carpeta_cuadros(a, proy) -> str:
    base = a.cuadros or os.path.join(proy["_dir"], a.salida, "cuadros")
    return os.path.join(base, f"{a.motor}-{a.res}" + (f"-{a.muestras}m" if a.motor == "cycles" else ""))


# ================================================================== Blender side
def malla(filtro, caja, moviles=None):
    """BVH of everything renderable that passes the filter and touches the box, plus the name of each triangle's owner."""
    dg = bpy.context.evaluated_depsgraph_get()
    (x0, y0, z0), (x1, y1, z1) = caja
    V, F, dueno, nombres, base = [], [], [], [], 0
    for inst in dg.object_instances:
        ob = inst.object
        o = ob.original
        if ob.type not in {"MESH", "CURVE"} or o.hide_render:
            continue
        mats = [m.name for m in (ob.data.materials or []) if m]
        if (moviles is not None and o.name not in moviles) or not filtro(o.name, mats):
            continue
        M = np.array(inst.matrix_world)
        esq = np.array([list(c) + [1.0] for c in ob.bound_box]) @ M.T
        if (esq[:, :3].max(0) < (x0, y0, z0)).any() or (esq[:, :3].min(0) > (x1, y1, z1)).any():
            continue
        me = ob.to_mesh()
        if me is None or not me.vertices:
            continue
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", tri)
        ob.to_mesh_clear()
        co, tri = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], tri.reshape(-1, 3)
        if not len(tri):
            continue
        q = co[tri]
        cerca = ((q.max(1) >= (x0, y0, z0)) & (q.min(1) <= (x1, y1, z1))).all(1)
        tri = tri[cerca]
        if not len(tri):
            continue
        usados, tri = np.unique(tri, return_inverse=True)
        V.append(co[usados])
        F.append(tri.reshape(-1, 3) + base)
        dueno.append(np.full(len(F[-1]), len(nombres), np.int32))
        nombres.append(o.name)
        base += len(usados)
    if not V:
        return None, None, []
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist(), all_triangles=True), np.concatenate(dueno), nombres


def medir_suelo(proy, gancho) -> None:
    """Height map of the walkable surfaces around every walking shot, saved next to the JSON."""
    pts = [p[:2] for t in proy["tomas"] if t["tipo"] == "pie" for p in t["puntos"]]
    pts = np.array(pts + [k["p"] for t in proy["tomas"] if t["tipo"] == "continuo" for k in t["paradas"] if len(k["p"]) == 2], float)     # [x, y] = on foot
    if not len(pts):
        sys.exit("[suelo] there are no walking shots or stops in \"tomas\" yet: design the camera first")
    h, (x0, y0), (x1, y1) = 0.05, pts.min(0) - 1.5, pts.max(0) + 1.5
    bvh, _, _ = malla(gancho.suelo, ((x0 - 1, y0 - 1, -50), (x1 + 1, y1 + 1, 50)))
    xs, ys = np.arange(x0, x1, h), np.arange(y0, y1, h)
    z = np.full((len(ys), len(xs)), np.nan, np.float32)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            p = bvh.ray_cast(Vector((x, y, proy.get("suelo_desde", 1.4))), Vector((0, 0, -1)))[0]
            if p is not None:
                z[j, i] = p.z
    def vecinos(a, f, r=2):                         # grey closing: a foot bridges the gaps between boards and treads
        b = np.pad(a, r, mode="edge")
        return f(np.stack([b[r + dj:b.shape[0] - r + dj, r + di:b.shape[1] - r + di] for dj in range(-r, r + 1) for di in range(-r, r + 1)]), axis=0)
    z = vecinos(vecinos(z, np.nanmax), np.nanmin)
    np.savez_compressed(os.path.join(proy["_dir"], proy["suelo"]), x0=x0, y0=y0, paso=h, z=z)
    print(f"[suelo] {z.shape} cells, {np.nanmin(z):.2f}..{np.nanmax(z):.2f} m", flush=True)


def obstaculos(proy, planes, gancho) -> dict:
    """Obstacle meshes shared by every shot: what never moves, and the movable parts at rest."""
    p = np.concatenate([q["pos"] for q in planes])
    caja = (p.min(0) - (2.5, 2.5, 2.5), p.max(0) + (2.5, 2.5, 1.0))
    mov = {n for t in proy["tomas"] for n in gancho.moviles(t)}
    gancho.cuadro({}, 0.0, 0.0)
    bpy.context.view_layer.update()
    return dict(fijo=malla(lambda n, ms: n not in mov and gancho.obstaculo(n, ms), caja), reposo=malla(gancho.obstaculo, caja, moviles=mov))


def holgura(proy, plan, gancho, obs) -> dict:
    """Distance from the walker to the evaluated scene: 36 horizontal rays at knee, waist and eye height every 0.1 s,
    and the straight line between consecutive positions must be free."""
    toma, lim, pos = plan["toma"], camara.limites(proy, plan["toma"]), plan["pos"]
    k = np.unique(np.r_[np.arange(0, plan["n"], max(1, int(proy["fps"] * 0.1))), plan["n"] - 1])
    p, u = pos[k], k / (plan["n"] - 1)
    alturas = [None] if plan["tipo"] == "continuo" else [lim["rodilla"], lim["cintura"], None]     # a continuous take glides over low furniture
    m = 2.5
    mov = set(gancho.moviles(toma))
    tramo = toma.get("techo") if isinstance(toma.get("techo"), list) else None      # [u0, u1]: before it the part is hidden, after it at rest
    rayos = [Vector((math.cos(a), math.sin(a), 0)) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)]
    puertas = proy.get("puertas", [])
    peor = {"libre": (9.0, None), "puerta": (9.0, None)}
    cruces, prev = [], None
    for i in range(len(k)):
        t, suelo = round(float(plan["t"][k[i]]), 1), plan["suelo"][k[i]]
        arboles = [obs["fijo"]]
        if tramo and u[i] < tramo[0]:
            pass
        elif mov and not (tramo and u[i] > tramo[1]):
            gancho.cuadro(toma, float(plan["t"][k[i]]), float(u[i]))
            bpy.context.view_layer.update()
            arboles.append(malla(lambda n, ms: True, (p[i] - m, p[i] + m), moviles=mov))
        else:
            arboles.append(obs["reposo"])
        puntos = [Vector((p[i][0], p[i][1], suelo + a if a else p[i][2])) for a in alturas if a is None or p[i][2] - suelo < 3.0]
        en_puerta = any(math.hypot(p[i][0] - q["centro"][0], p[i][1] - q["centro"][1]) <= q["radio"] for q in puertas)
        zona = "puerta" if en_puerta else "libre"
        for bvh, dueno, nombres in arboles:
            if bvh is None:
                continue
            for c in puntos:
                for r in rayos:
                    _, _, f, d = bvh.ray_cast(c, r, m)
                    if f is not None and d < peor[zona][0]:
                        peor[zona] = (d, dict(contra=nombres[dueno[f]], s=t, en=[round(float(v), 2) for v in c]))
            if prev and len(prev) == len(puntos):
                for a, b in zip(prev, puntos):
                    v = b - a
                    if v.length > 1e-6:
                        f = bvh.ray_cast(a, v.normalized(), v.length)[2]
                        if f is not None:
                            cruces.append(dict(contra=nombres[dueno[f]], s=t))
        prev = puntos
    r = dict(holgura_min_m=round(peor["libre"][0], 2) if peor["libre"][1] else ">2.5", limite_m=lim["holgura"], donde=peor["libre"][1])
    if peor["puerta"][1]:
        r.update(holgura_puerta_m=round(peor["puerta"][0], 2), limite_puerta_m=lim["holgura_puerta"], donde_puerta=peor["puerta"][1])
    r["atraviesa"] = cruces
    r["holgura_ok"] = not cruces and peor["libre"][0] >= lim["holgura"] and peor["puerta"][0] >= lim["holgura_puerta"]
    return r


def controlar(proy, planes, gancho, salida) -> dict:
    ruta = os.path.join(salida, "control.json")
    viejo = {}
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            viejo = {t["id"]: t for t in json.load(f)["tomas"]}
    obs = obstaculos(proy, planes, gancho)
    for p in planes:
        f = camara.fila(p)
        f["firma"] = p["firma"]
        f.update(holgura(proy, p, gancho, obs))
        viejo[p["id"]] = f
        print(f"[control] {p['id']} {f['dur_s']:.1f} s  clearance {f['holgura_min_m']} m" + (f", door {f['holgura_puerta_m']} m" if "holgura_puerta_m" in f else "")
              + ("" if f["ok"] and f["holgura_ok"] else f"  FAIL {f['fallas']} {f['donde']} {f.get('donde_puerta', '')} {f['atraviesa'][:3]}"), flush=True)
    filas = [viejo[t["id"]] for t in proy["tomas"] if t["id"] in viejo]
    os.makedirs(salida, exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(dict(fps=proy["fps"], total_s=round(sum(f["dur_s"] for f in filas), 2),
                       ok=all(f["ok"] and f["holgura_ok"] for f in filas) and len(filas) == len(proy["tomas"]), tomas=filas),
                  fh, ensure_ascii=False, indent=1)
    return {f["id"]: f for f in filas}


def rendijas(proy, planes, gancho, salida, ancho=192, fotos=5) -> int:
    """From inside a room, a ray may only leave it through glass or through a door listed in "puertas". Any other way out is a
    hole in the model: it shows as a bright line, and an AI finish fills it differently in every shot.
    Blind spot: a hole seen only through an open door counts as that door. modelo.py checks its own models without this limit."""
    alto, cuartos, puertas = ancho * 9 // 16, proy.get("cuartos", []), proy.get("puertas", [])
    es_vidrio = getattr(gancho, "vidrio", lambda n, ms: any(k in m.lower() for m in ms for k in ("vidrio", "glass")))
    gancho.cuadro({}, 0.0, 0.0)
    bpy.context.view_layer.update()
    esq = np.array([q for c in cuartos for q in c["poligono"]], float)          # rooms only: what is beyond them does not matter
    z = np.concatenate([p["pos"][:, 2] for p in planes])
    caja = ((*(esq.min(0) - 1.0), z.min() - 4.0), (*(esq.max(0) + 1.0), z.max() + 6.0))
    opaco, dueno, nombres = malla(lambda n, ms: gancho.obstaculo(n, ms) and not es_vidrio(n, ms), caja)
    vidrio = malla(es_vidrio, caja)[0]
    tiras, total = [], 0
    for p in planes:
        if p["tipo"] != "pie":                      # a camera in the air over a room is not inside it
            continue
        adentro = np.zeros(p["n"], bool)
        for c in cuartos:
            adentro |= camara.dentro(c["poligono"], p["pos"][:, 0], p["pos"][:, 1])
        k = np.flatnonzero(adentro)
        if not len(k):
            continue
        k = np.unique(k[np.linspace(0, len(k) - 1, fotos).astype(int)])
        f, fila_img, peor = ancho * p["lente"] / proy.get("sensor_mm", 36.0), [], (0, 0, None)
        for i in k:
            o = Vector(p["pos"][i])
            R = camara.matriz(p["rumbo"][i], p["cab"][i])
            pol = next(c["poligono"] for c in cuartos if camara.dentro(c["poligono"], np.array([o.x]), np.array([o.y]))[0])
            im, ejemplo = np.full((alto, ancho, 3), 235, np.uint8), None
            for y in range(alto):
                for x in range(ancho):
                    d = Vector(R @ np.array([(x + 0.5 - ancho / 2) / f, -(y + 0.5 - alto / 2) / f, -1.0])).normalized()
                    q = opaco.ray_cast(o, d, 14.0)
                    im[y, x] = 205 if q[0] is None else max(60, 235 - int(q[3] * 22))
                    fin = q[0] if q[0] is not None else o + d * 14.0
                    # 5 cm inwards: a hit on the outer face of the room's own wall is not an exit
                    if camara.dentro(pol, np.array([fin.x - d.x * 0.05]), np.array([fin.y - d.y * 0.05]))[0]:
                        continue
                    if vidrio is not None and vidrio.ray_cast(o, d, (fin - o).length)[0] is not None:
                        im[y, x] = (150, 195, 215)
                        continue
                    h2 = max(1e-9, d.x * d.x + d.y * d.y)
                    if any(math.hypot(o.x + d.x * s - g["centro"][0], o.y + d.y * s - g["centro"][1]) <= g.get("vano", g["radio"])
                           for g in puertas for s in [max(0.0, ((g["centro"][0] - o.x) * d.x + (g["centro"][1] - o.y) * d.y) / h2)]):
                        im[y, x] = (190, 215, 175)
                        continue
                    im[y, x] = (225, 30, 30)
                    ejemplo = ejemplo or [round(v, 2) for v in fin]
            n = int((im == (225, 30, 30)).all(2).sum())
            peor = max(peor, (n, int(i), ejemplo), key=lambda v: v[0])
            fila_img.append(im)
        while len(fila_img) < fotos:
            fila_img.append(np.full((alto, ancho, 3), 255, np.uint8))
        tiras.append(np.concatenate(fila_img, 1))
        total += peor[0]
        print(f"[rendijas] {p['id']} " + ("ok" if not peor[0] else f"GAP {100 * peor[0] / (alto * ancho):.2f}% of frame {peor[1]}, first exit at {peor[2]}"), flush=True)
    if tiras:
        t = np.concatenate(tiras)[::-1]
        img = bpy.data.images.new("rendijas", t.shape[1], t.shape[0])
        img.pixels.foreach_set(np.concatenate([t / 255.0, np.ones((*t.shape[:2], 1))], 2).astype(np.float32).ravel())
        img.filepath_raw, img.file_format = os.path.join(salida, "rendijas.jpg"), "JPEG"
        os.makedirs(salida, exist_ok=True)
        img.save()
        print("[rendijas] rendijas.jpg: red = hole, blue = glass, green = open door", flush=True)
    return 1 if total else 0


def preparar_gris(a) -> None:
    scn = bpy.context.scene
    scn.render.engine = "BLENDER_WORKBENCH"
    sh = scn.display.shading
    sh.light, sh.color_type, sh.background_type = "STUDIO", "MATERIAL", "WORLD"
    sh.show_cavity, sh.cavity_type = True, "BOTH"
    sh.cavity_ridge_factor, sh.cavity_valley_factor = 0.8, 1.2
    sh.show_shadows, sh.shadow_intensity = True, 0.35
    scn.display.light_direction = (0.45, 0.35, 0.82)
    scn.display.render_aa = "8"
    scn.world.color = (0.36, 0.45, 0.53)
    vs = scn.view_settings
    vs.view_transform, vs.look, vs.exposure, vs.gamma, vs.use_white_balance = "Standard", "None", 0.75, 1.0, False


def renderizar(a, proy, planes, gancho) -> None:
    """All pending frames go in ONE animation render: Blender builds the scene once instead of once per frame."""
    scn = bpy.context.scene
    base = carpeta_cuadros(a, proy)
    os.makedirs(base, exist_ok=True)
    with open(os.path.join(base, ".gitignore"), "w") as f:      # thousands of frames never belong in a repo
        f.write("*\n")
    ext = "jpg" if a.motor == "workbench" else "png"
    cola = []
    for p in planes:
        d = os.path.join(base, p["id"])
        os.makedirs(d, exist_ok=True)
        marca = os.path.join(d, "firma.txt")
        if a.rehacer or not os.path.exists(marca) or open(marca).read() != p["firma"]:
            for f in os.listdir(d):
                os.remove(os.path.join(d, f))
            with open(marca, "w") as fh:
                fh.write(p["firma"])
        n = p["n"]
        idx = range(n // 2, min(n, n // 2 + a.cuadro_medio)) if a.cuadro_medio else sorted({int(x + 0.5) for x in np.linspace(0, n - 1, a.fotos)}) if a.fotos else range(n)
        if a.rango:
            ini, fin = (int(v) if v else d for v, d in zip(a.rango.split(":"), (0, n)))
            idx = [i for i in idx if ini <= i < fin]
        idx = [i for i in idx if i % a.salto == 0] if a.salto > 1 else idx
        if a.lista:
            idx = [int(v) for v in a.lista.split(",") if int(v) < n]
        cola += [(p, i, os.path.join(d, f"{i:04d}.{ext}")) for i in idx if not os.path.exists(os.path.join(d, f"{i:04d}.{ext}"))]
    if not cola:
        print("[previa] nothing pending", flush=True)
        return
    if a.motor == "workbench":
        preparar_gris(a)
    gancho.preparar(a.motor, a.res, a.muestras)
    r = scn.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = a.res, int(round(a.res * 9 / 16)), 100
    r.use_persistent_data = True
    r.use_overwrite, r.use_placeholder = True, False
    r.image_settings.file_format = "JPEG" if ext == "jpg" else "PNG"
    if ext == "jpg":
        r.image_settings.quality = 95
    cd = bpy.data.cameras.new("CamaraTomas")
    cam = bpy.data.objects.new("CamaraTomas", cd)
    scn.collection.objects.link(cam)
    cd.sensor_width, cd.sensor_fit, cd.clip_start, cd.clip_end = proy.get("sensor_mm", 36.0), "HORIZONTAL", 0.05, 60000.0
    scn.camera = cam
    tmp = os.path.join(base, f"_tmp{os.getpid()}_")
    r.filepath = tmp
    scn.frame_start, scn.frame_end, scn.frame_step = 1, len(cola), 1
    reloj = {"t": time.time(), "s": []}

    def poner(escena, *_):
        p, i, _ = cola[min(max(escena.frame_current, 1), len(cola)) - 1]
        cam.location = p["pos"][i]
        cam.rotation_euler = (math.pi / 2 + p["cab"][i], 0.0, -p["rumbo"][i])
        cd.lens = float(np.ravel(p["lente"])[min(i, np.size(p["lente"]) - 1)])
        u = i / (p["n"] - 1)
        gancho.cuadro(p["toma"], float(p["t"][i]), u)
        if a.motor == "cycles":
            escena.view_settings.exposure = gancho.exposicion(p["toma"], u)

    def guardado(escena, *_):
        n = escena.frame_current
        p, i, destino = cola[n - 1]
        os.replace(f"{tmp}{n:04d}.{ext}", destino)
        ya = time.time()
        reloj["s"].append(ya - reloj["t"])
        reloj["t"] = ya
        if n <= 2 or n % 50 == 0 or n == len(cola) or a.motor == "cycles":
            print(f"[previa] {n}/{len(cola)} {p['id']} {i:04d} {reloj['s'][-1]:.2f} s", flush=True)

    bpy.app.handlers.frame_change_pre.append(poner)
    bpy.app.handlers.render_write.append(guardado)
    try:
        bpy.ops.render.render(animation=True)
    finally:
        bpy.app.handlers.frame_change_pre.remove(poner)
        bpy.app.handlers.render_write.remove(guardado)
    s = reloj["s"]
    print(f"[previa] {len(s)} frames in {sum(s):.0f} s: first {s[0]:.1f} s, then {np.mean(s[1:]) if len(s) > 1 else 0:.2f} s each", flush=True)


def cargar_gancho(ruta):
    spec = importlib.util.spec_from_file_location("gancho_escena", os.path.abspath(ruta))
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


def en_blender(a, proy) -> int:
    gancho = cargar_gancho(a.gancho)
    if hasattr(gancho, "configurar"):
        gancho.configurar(proy)
    if getattr(gancho, "BLEND", None) and bpy.data.filepath != gancho.BLEND:
        bpy.ops.wm.open_mainfile(filepath=gancho.BLEND)
    t0 = time.time()
    gancho.armar(a.motor)
    print(f"[previa] scene assembled in {time.time() - t0:.0f} s", flush=True)
    return trabajar(a, proy, gancho)


def trabajar(a, proy, gancho) -> int:
    solo = [t for t in a.tomas.split(",") if t]
    salida = os.path.join(proy["_dir"], a.salida)
    if a.suelo:
        medir_suelo(proy, gancho)
        return 0
    planes = camara.planear(proy, solo)
    if a.rendijas:
        return rendijas(proy, planes, gancho, salida)
    control = controlar(proy, planes, gancho, salida)
    buenas = [p for p in planes if control[p["id"]]["ok"] and control[p["id"]]["holgura_ok"]]
    for p in planes:
        if p not in buenas:
            print(f"[previa] {p['id']} NOT rendered: fix its path first", flush=True)
    if not a.control and buenas:
        renderizar(a, proy, buenas, gancho)
    return 0 if len(buenas) == len(planes) else 1


# ================================================================== outside Blender
def fuente(px, negrita=False):
    from PIL import ImageFont
    for f, i in (("/System/Library/Fonts/HelveticaNeue.ttc", 1 if negrita else 0), ("/System/Library/Fonts/Helvetica.ttc", 0),
                 ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0)):
        if os.path.exists(f):
            return ImageFont.truetype(f, px, index=i)
    return ImageFont.load_default(px)


def plano_en_camara(img, ap, plan, i, tam):
    """The floor plan, lying on the ground (z = 0), as this frame's camera sees it. Exact for any pose."""
    from PIL import Image
    W, H = tam
    f = W * plan["lente"] / 36.0
    R, c = camara.matriz(plan["rumbo"][i], plan["cab"][i]), plan["pos"][i]
    K = np.array([[1 / f, 0, -W / 2 / f], [0, -1 / f, H / 2 / f], [0, 0, -1.0]])
    D = R @ K                                                                # ray direction, linear in (px, py, 1)
    A = np.array([c[0] * D[2] - c[2] * D[0], c[1] * D[2] - c[2] * D[1], D[2]])   # ground point, homogeneous
    k, (ox, oy) = ap["px_m"], ap["origen"]
    P = np.array([k * (A[0] - ox * A[2]), k * (oy * A[2] - A[1]), A[2]])
    n = max(1, math.ceil(k * abs(c[2]) / f))                                     # supersampled: thin plan lines would shimmer otherwise
    P = P @ np.array([[1 / n, 0, (1 / n - 1) / 2], [0, 1 / n, (1 / n - 1) / 2], [0, 0, 1.0]])
    P = P / P[2, 2]
    g = img.transform((W * n, H * n), Image.Transform.PERSPECTIVE, P.ravel()[:8], Image.Resampling.BICUBIC, fillcolor=(255, 255, 255))
    return g if n == 1 else g.resize((W, H), Image.Resampling.BOX)


def cuadro_final(a, proy, plan, i, base, ext, apertura):
    """The frame as it goes to the video. On the opening shot the sheet turns into the model: "fijo_s" seconds of sheet alone, then the paper
    dissolves in "funde_s" while its lines stay drawn on the model, and "lineas_s" later (0) the lines are gone too."""
    from PIL import Image, ImageChops
    im = Image.open(os.path.join(base, plan["id"], f"{i:04d}.{ext}")).convert("RGB")
    ap = proy.get("apertura")
    if apertura is not None and ap["toma"] == plan["id"]:
        t = i / proy["fps"]
        papel = 1.0 - camara.suave3((t - ap["fijo_s"]) / ap["funde_s"])
        lineas = 1.0 - camara.suave3((t - ap["fijo_s"] - ap.get("lineas_s", 0.0)) / ap["funde_s"])
        if lineas > 0:
            hoja = plano_en_camara(apertura, ap, plan, i, im.size)
            im = Image.blend(im, ImageChops.multiply(im, hoja), float(lineas))
            im = Image.blend(im, hoja, float(max(papel, 0.0)))
    return im


def rotular(im, plan, i, fps):
    from PIL import ImageDraw
    e = im.width / 960
    d = ImageDraw.Draw(im, "RGBA")
    txt = f"{plan['id']}  {plan['nombre']}  {i / fps:.1f} / {plan['dur']:.1f} s"
    f = fuente(round(15 * e))
    w = d.textlength(txt, font=f)
    x, y = 14 * e, im.height - 36 * e
    d.rectangle((x, y, x + w + 16 * e, y + 24 * e), fill=(20, 20, 20, 170))
    d.text((x + 8 * e, y + 12 * e), txt, font=f, fill=(255, 255, 255, 255), anchor="lm")
    return im


def montar(a, proy) -> int:
    from PIL import Image, ImageDraw
    planes = camara.planear(proy, [t for t in a.tomas.split(",") if t])
    base, ext = carpeta_cuadros(a, proy), "jpg" if a.motor == "workbench" else "png"
    salida = os.path.join(proy["_dir"], a.salida)
    os.makedirs(salida, exist_ok=True)
    ap = proy.get("apertura")
    apertura = Image.open(os.path.join(proy["_dir"], ap["imagen"])).convert("RGB") if ap else None

    # Frames rendered with an older camera never reach the sheet or the video.
    def al_dia(p):
        f = os.path.join(base, p["id"], "firma.txt")
        return os.path.exists(f) and open(f).read() == p["firma"]
    viejas = [p["id"] for p in planes if not al_dia(p)]
    if viejas:
        print("[montar] outdated or missing, render them again:", ", ".join(viejas), flush=True)

    # contact sheet
    filas = [p for p in planes if al_dia(p) and all(os.path.exists(os.path.join(base, p["id"], f"{i:04d}.{ext}")) for i in (0, p["n"] // 2, p["n"] - 1))]
    if filas:
        tw, sep, izq = 480, 6, 130
        th = tw * 9 // 16
        hoja = Image.new("RGB", (izq + 3 * (tw + sep), 34 + len(filas) * (th + sep)), (250, 249, 246))
        d = ImageDraw.Draw(hoja)
        for c, r in enumerate(("Primer cuadro", "Cuadro del medio", "Último cuadro")):
            d.text((izq + c * (tw + sep), 9), r, font=fuente(16), fill=(60, 60, 60))
        for j, p in enumerate(filas):
            y = 34 + j * (th + sep)
            d.text((12, y + 6), p["id"], font=fuente(30, True), fill=(20, 20, 20))
            yy = y + 48
            linea = ""
            for w in p["nombre"].split() + [None]:
                if w is None or d.textlength(f"{linea} {w}", font=fuente(15)) > izq - 22:
                    d.text((12, yy), linea.strip(), font=fuente(15), fill=(40, 40, 40))
                    yy, linea = yy + 19, w or ""
                else:
                    linea += " " + w
            for t in (f"{p['dur']:.1f} s", f"{p['L']:.1f} m", f"máx {p['vmax']:.2f} m/s", f"giro {p['giro_total']:.0f}°", f"lente {p['lente']} mm"):
                yy += 18
                d.text((12, yy), t, font=fuente(14), fill=(110, 110, 110))
            for c, i in enumerate((0, p["n"] // 2, p["n"] - 1)):
                hoja.paste(cuadro_final(a, proy, p, i, base, ext, apertura).resize((tw, th), Image.Resampling.LANCZOS), (izq + c * (tw + sep), y))
        hoja.save(os.path.join(salida, "hoja.jpg"), quality=88)
        print("[montar] hoja.jpg", hoja.size, flush=True)

    dibujar_planta(proy, planes, os.path.join(salida, "planta-camara.png"))

    # video
    faltan = {p["id"]: p["n"] if not al_dia(p) else sum(not os.path.exists(os.path.join(base, p["id"], f"{i:04d}.{ext}")) for i in range(p["n"])) for p in planes}
    if any(faltan.values()):
        print("[montar] video skipped, frames missing:", {k: v for k, v in faltan.items() if v}, flush=True)
        return 1
    W, H = Image.open(os.path.join(base, planes[0]["id"], f"0000.{ext}")).size
    nombre = "animatic.mp4" if a.motor == "workbench" else "base.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(proy["fps"]),
                           "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                           os.path.join(salida, nombre)], stdin=subprocess.PIPE)
    for p in planes:
        for i in range(p["n"]):
            im = cuadro_final(a, proy, p, i, base, ext, apertura)
            ff.stdin.write((rotular(im, p, i, proy["fps"]) if a.motor == "workbench" else im).tobytes())
    ff.stdin.close()
    if ff.wait():
        return 1
    print(f"[montar] {nombre} {sum(p['n'] for p in planes) / proy['fps']:.2f} s", flush=True)
    return 0


def dibujar_planta(proy, planes, ruta) -> None:
    """The plan with every camera path: numbered start, arrow at the end, ticks where the camera looks, field of view at both ends.
    Outside "ventana" distances are compressed, so long approaches and aerial moves do not leave the sheet empty."""
    from PIL import Image, ImageDraw
    pl, k, apretar = proy["plano"], 75.0, 0.16
    vx0, vy0, vx1, vy1 = pl["ventana"]

    def eje(v, a, b):
        return a - (a - v) * apretar if v < a else b + (v - b) * apretar if v > b else v
    todo = np.concatenate([p["pos"][:, :2] for p in planes])
    borde = 0.85
    x0, x1 = min(vx0, eje(todo[:, 0].min(), vx0, vx1) - borde), max(vx1, eje(todo[:, 0].max(), vx0, vx1) + borde)
    y0, y1 = min(vy0, eje(todo[:, 1].min(), vy0, vy1) - borde), max(vy1, eje(todo[:, 1].max(), vy0, vy1) + borde)
    tam = (round((x1 - x0) * k), round((y1 - y0) * k))

    def P(x, y):
        return (eje(x, vx0, vx1) - x0) * k, (y1 - eje(y, vy0, vy1)) * k
    lienzo = Image.new("RGB", tam, (238, 236, 231))
    d = ImageDraw.Draw(lienzo, "RGBA")
    d.rectangle((*P(vx0, vy1), *P(vx1, vy0)), fill="white")
    im = Image.open(os.path.join(proy["_dir"], pl["imagen"])).convert("RGBA")
    e = k / pl["px_m"]
    im = im.resize((round(im.width * e), round(im.height * e)), Image.Resampling.LANCZOS)
    fondo = Image.new("RGBA", im.size, (255, 255, 255, 255))
    im = Image.blend(Image.alpha_composite(fondo, im), fondo, 0.35)
    lienzo.paste(im.convert("RGB"), tuple(round(q) for q in P(*pl["origen"])))
    colores = ["#C2410C", "#1D4ED8", "#15803D", "#7E22CE", "#B91C1C", "#0E7490", "#A16207", "#BE185D", "#4338CA", "#047857", "#9A3412", "#334155"]
    globos, fuera = [], []
    for j, p in enumerate(planes):
        c = colores[j % len(colores)]
        rgb = tuple(int(c[q:q + 2], 16) for q in (1, 3, 5))
        xy, n = p["pos"][:, :2], p["n"]
        if ((xy < (vx0, vy0)) | (xy > (vx1, vy1))).any():
            fuera.append(p["id"])
        pts = [P(*q) for q in xy[::3]] + [P(*xy[-1])]
        horiz = np.degrees(p["cab"]) > -75
        medio = math.atan(18 / p["lente"])
        for i in (0, n - 1):
            if horiz[i]:
                (x, y), r, largo = P(*xy[i]), p["rumbo"][i], 1.4 * k
                d.polygon([(x, y)] + [(x + largo * math.sin(r + q), y - largo * math.cos(r + q)) for q in np.linspace(-medio, medio, 13)],
                          fill=rgb + (46 if i else 26,))
        if math.dist(pts[0], pts[-1]) > 6:
            if p["tipo"] != "pie":
                for a, b in zip(pts[::4], pts[2::4]):
                    d.line([a, b], fill=rgb + (255,), width=4)
            else:
                d.line(pts, fill=rgb + (255,), width=5, joint="curve")
            fin, ant = np.array(pts[-1]), np.array(P(*xy[-max(2, n // 5)]))
            v = (fin - ant) / max(1e-6, math.dist(fin, ant))
            w = np.array([-v[1], v[0]])
            d.polygon([tuple(fin + v * 14), tuple(fin - v * 6 + w * 10), tuple(fin - v * 6 - w * 10)], fill=rgb + (255,))
        for i in np.linspace(0, n - 1, 7).astype(int)[1:-1]:
            if horiz[i]:
                (x, y), r = P(*xy[i]), p["rumbo"][i]
                d.line([(x, y), (x + 0.42 * k * math.sin(r), y - 0.42 * k * math.cos(r))], fill=rgb + (200,), width=3)
        globos.append((pts[0], c, str(int(re.sub(r"\D", "", p["id"]) or j + 1))))
    puestos = []
    for (x, y), c, t in globos:                                             # numbers never on top of each other
        for r, g in [(0, 0)] + [(r, g) for r in (40, 60, 80) for g in (90, 270, 0, 180, 45, 135)]:
            cx = min(max(x + r * math.cos(math.radians(g)), 20), tam[0] - 20)
            cy = min(max(y - r * math.sin(math.radians(g)), 20), tam[1] - 20)
            if all(math.hypot(cx - a, cy - b) >= 36 for a, b in puestos):
                break
        if r:
            d.line([(x, y), (cx, cy)], fill=c, width=2)
        puestos.append((cx, cy))
    for (x, y), (_, c, t) in zip(puestos, globos):
        d.ellipse((x - 17, y - 17, x + 17, y + 17), fill=c, outline="white", width=3)
        d.text((x, y), t, font=fuente(19, True), fill="white", anchor="mm")
    mitad = math.ceil(len(planes) / 2)
    final = Image.new("RGB", (tam[0], tam[1] + 86 + 27 * mitad), "white")
    final.paste(lienzo, (0, 0))
    d = ImageDraw.Draw(final)
    for j, p in enumerate(planes):
        x, y = 24 + (j // mitad) * tam[0] // 2, tam[1] + 18 + (j % mitad) * 27
        d.ellipse((x, y, x + 18, y + 18), fill=colores[j % len(colores)])
        d.text((x + 28, y + 9), f"{p['id']}  {p['nombre']}  ({p['dur']:.1f} s{', aérea' if p['tipo'] != 'pie' else ''})", font=fuente(17), fill=(40, 40, 40), anchor="lm")
    nota = "Número: arranque. Flecha: final. Rayitas: hacia dónde mira. Línea cortada: toma aérea."
    if fuera:
        nota += f" Zona gris: fuera de escala, distancias acortadas ({', '.join(fuera)})."
    renglon, y = "", tam[1] + 30 + 27 * mitad
    for w in nota.split() + [None]:
        if w is None or d.textlength(f"{renglon} {w}", font=fuente(15)) > tam[0] - 48:
            d.text((24, y), renglon.strip(), font=fuente(15), fill=(110, 110, 110))
            renglon, y = w or "", y + 21
        else:
            renglon += " " + w
    final.save(ruta)
    print("[montar] planta-camara.png", final.size, flush=True)


def main() -> int:
    a = opciones()
    proy = camara.cargar(a.recorrido)
    if bpy is None:
        if not a.montar:
            sys.exit("Outside Blender only --montar is available.")
        return montar(a, proy)
    return en_blender(a, proy)


if __name__ == "__main__":
    sys.exit(main())
