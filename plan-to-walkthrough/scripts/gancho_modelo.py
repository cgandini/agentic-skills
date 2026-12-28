"""Scene hook for any model built by modelo.py. previa.py uses it when --gancho is not given.

The .blend comes from "modelo" in recorrido.json, relative to that file. modelo.py marks every object with custom properties:
    clase   muro, marco, hoja, vidrio, piso, cielo, techo, mueble, exterior, terreno, fondo
    suelo   a person can stand on it
    movil   "techo": it goes away with the roof (roof slabs, ceilings and furniture with "con_techo")

Per-shot settings in recorrido.json
    techo         "oculto", or [u0, u1] = part of the shot during which the roof falls into place
    techo_desde   metres above its place where the fall starts (10). It must be out of frame there, or the roof pops into view
    exposicion    [start, end] in stops, Cycles only. Default: 0 outside, 0.5 inside a room
Light of the rooms, Cycles only: "luz" at the top of recorrido.json. A photographer lights a room so that the view outside is not burnt; this does the same.
    ventana       watts per m2 of glass, a soft light just inside each window (8). It is what models the furniture
    cielorraso    watts per m2 of floor, soft fill from the ceiling (1.6). Too much of it makes the room flat
    color         [r, g, b] of both (warm white). blanco: white balance in kelvin (6500; higher = warmer picture)
    No light of these can be seen, neither directly nor in a reflection. {"ventana": 0, "cielorraso": 0} turns them off.
"""
from __future__ import annotations

import os
import sys

import bpy
import camara
from mathutils import Vector

BLEND = None
_cuartos: list = []
_techo: dict = {}           # name -> height of the object at rest
_estado = {"z": "sin fijar"}
_luz: dict = {}


def configurar(proy: dict) -> None:
    """Called by previa.py before opening the scene."""
    global BLEND
    if not proy.get("modelo"):
        sys.exit("recorrido.json has no \"modelo\": put there the .blend made by modelo.py, or give your own scene with --gancho")
    BLEND = os.path.normpath(os.path.join(proy["_dir"], proy["modelo"]))
    if not os.path.exists(BLEND):
        sys.exit(f"{BLEND} does not exist: run modelo.py first")
    _cuartos[:] = [c["poligono"] for c in proy.get("cuartos", [])]
    _luz.clear()
    _luz.update({"ventana": 8.0, "cielorraso": 1.6, "color": [1.0, 0.93, 0.85], "blanco": 6500, **proy.get("luz", {})})


def armar(motor: str) -> None:
    """The file is already complete: only the parts that move are looked up."""
    _techo.clear()
    _techo.update({o.name: o.location.z for o in bpy.data.objects if o.get("movil") == "techo"})
    cuadro({}, 0.0, 0.0)


def _es(nombre: str, *clases: str) -> bool:
    return bpy.data.objects[nombre].get("clase") in clases


def obstaculo(nombre: str, mats: list[str]) -> bool:
    return not _es(nombre, "fondo")


def suelo(nombre: str, mats: list[str]) -> bool:
    return bool(bpy.data.objects[nombre].get("suelo"))


def vidrio(nombre: str, mats: list[str]) -> bool:
    return _es(nombre, "vidrio") or (_es(nombre, "mueble") and bool(mats) and all(bpy.data.materials[m].get("vidrio") for m in mats))


def moviles(toma: dict) -> list[str]:
    return list(_techo) if toma.get("techo") else []


def cuadro(toma: dict, t: float, u: float) -> None:
    techo = toma.get("techo")
    if techo == "oculto":
        dz = None
    elif techo:
        p = min(1.0, (u - techo[0]) / (techo[1] - techo[0]))
        dz = None if p <= 0.0 else round(toma.get("techo_desde", 10.0) * (1.0 - max(p, 0.0) ** 2 if toma.get("techo_curva") == "golpe" else (1.0 - p) ** 2.5), 4)
    else:
        dz = 0.0
    if dz == _estado["z"]:              # touching the roof forces Blender to re-evaluate the whole scene
        return
    _estado["z"] = dz
    for nombre, z in _techo.items():
        ob = bpy.data.objects[nombre]
        ob.hide_render = dz is None
        ob.location.z = z + (dz or 0.0)


def exposicion(toma: dict, u: float) -> float:
    def segun(p):
        return 0.5 if any(camara.dentro(c, p[0], p[1]) for c in _cuartos) and toma["tipo"] == "pie" else 0.0
    ks = toma.get("exposicion_u")       # one long take: "expo" in each stop, joined by camara.py into [moment, stops]
    if ks:
        i = next((j for j in range(1, len(ks)) if ks[j][0] >= u), len(ks) - 1)
        (u0, a), (u1, b) = ks[i - 1], ks[i]
        return a + (b - a) * min(1.0, max(0.0, (u - u0) / max(u1 - u0, 1e-9)))
    a, b = toma.get("exposicion") or [segun(toma["puntos"][0]), segun(toma["puntos"][-1])]
    return a + (b - a) * u * u * (3.0 - 2.0 * u)


def _suave(nombre, lugar, hacia, ancho, alto, vatios) -> None:
    ld = bpy.data.lights.new(nombre, "AREA")
    ld.shape, ld.size, ld.size_y, ld.energy, ld.color = "RECTANGLE", ancho, alto, vatios, _luz["color"]
    ob = bpy.data.objects.new(nombre, ld)
    ob.location, ob.rotation_euler = lugar, (-Vector(hacia)).to_track_quat("Z", "Y").to_euler()
    ob.visible_camera = ob.visible_glossy = ob.visible_transmission = False
    bpy.context.scene.collection.objects.link(ob)


def iluminar() -> None:
    """Soft lights inside every room: one per window and a few under the ceiling."""
    if any(o.name.startswith("Suave ") for o in bpy.data.objects):
        return
    en_cuarto = lambda x, y: any(camara.dentro(c, x, y) for c in _cuartos)
    n = 0
    for ob in [o for o in bpy.data.objects if o.get("clase") == "vidrio" and o.type == "MESH" and _luz["ventana"] > 0]:
        q = [Vector(v) for v in ob.bound_box]
        lados = [max(v[i] for v in q) - min(v[i] for v in q) for i in range(3)]
        fino = min((0, 1), key=lambda i: lados[i])                          # the thin side of the pane is its normal
        c = ob.matrix_world @ (sum(q, Vector()) / 8)
        nor = (ob.matrix_world.to_3x3() @ Vector([float(i == fino) for i in range(3)])).normalized()
        dentro = [s for s in (1, -1) if en_cuarto(*(c + nor * s * 0.4).xy)]
        if len(dentro) != 1:                                                 # a pane between two rooms, or outside
            continue
        ancho, alto = lados[1 - fino], lados[2]
        _suave(f"Suave ventana {ob.name}", c + nor * dentro[0] * 0.10, nor * dentro[0], ancho, alto, _luz["ventana"] * ancho * alto)
        n += 1
    dg = bpy.context.evaluated_depsgraph_get()
    for i, c in enumerate(_cuartos if _luz["cielorraso"] > 0 else []):
        xs, ys = [p[0] for p in c], [p[1] for p in c]
        area = abs(sum(c[k - 1][0] * c[k][1] - c[k][0] * c[k - 1][1] for k in range(len(c)))) / 2
        nx, ny = max(1, round((max(xs) - min(xs)) / 2.0)), max(1, round((max(ys) - min(ys)) / 2.0))
        P = [(min(xs) + (max(xs) - min(xs)) * (a + 0.5) / nx, min(ys) + (max(ys) - min(ys)) * (b + 0.5) / ny) for a in range(nx) for b in range(ny)]
        P = [p for p in P if camara.dentro(c, *p)] or [(sum(xs) / len(xs), sum(ys) / len(ys))]
        for j, (x, y) in enumerate(P):
            ok, pt, *_ = bpy.context.scene.ray_cast(dg, Vector((x, y, 1.9)), Vector((0, 0, 1)), distance=6.0)
            _suave(f"Suave cielo {i} {j}", (x, y, (pt.z if ok else 2.6) - 0.10), (0, 0, -1), 1.2, 1.2, _luz["cielorraso"] * area / len(P))
            n += 1
    print(f"[luz] {n} soft lights in {len(_cuartos)} rooms", flush=True)


def preparar(motor: str, res: int, muestras: int) -> None:
    if motor != "cycles":
        return                          # grey preview: modelo.py already gave every material its flat colour
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    prefs, c = bpy.context.preferences.addons["cycles"].preferences, scn.cycles
    c.device = "CPU"
    for tipo in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = tipo
        except TypeError:               # not available in this build
            continue
        prefs.get_devices()
        gpu = [d for d in prefs.devices if d.type == tipo]
        if gpu:
            for d in prefs.devices:
                d.use = d.type == tipo
            c.device = "GPU"
            break
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = muestras, True, 0.02
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 10, 6, 4, 6, 16
    c.sample_clamp_indirect = 6.0
    scn.view_settings.view_transform, scn.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scn.view_settings.use_white_balance, scn.view_settings.white_balance_temperature = True, _luz.get("blanco", 6500)
    iluminar()
