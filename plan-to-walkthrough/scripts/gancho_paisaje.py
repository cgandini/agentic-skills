"""Scene hook: the landscape alone. Same scene, same light, and the shadow of the house still on the ground, but the camera does not see the house.

One finished picture of this landscape goes behind every window of a room (references/exact-finish.md, "One landscape behind all the windows").
Use it in place of the project's hook, with a recorrido.json that has ONE shot placed inside the room, looking out:
    blender -b -P previa.py -- paisaje.json --gancho gancho_paisaje.py --motor cycles --res 1280 --muestras 48 --lista 0
    blender -b -P pases.py  -- paisaje.json --gancho gancho_paisaje.py --res 1280 --lista 0
Environment:
    GANCHO_BASE   the project's own hook (.py). Default: gancho_modelo.py
    CASA          x0,y0,x1,y1 in metres: every object that fits inside is the house. Not needed with a model made by modelo.py
    DEJAR         start of the names that stay although they are inside the box: "Terreno,arbol_"
"""
import importlib.util
import os
import sys

import bpy
from mathutils import Vector

_ruta = os.environ.get("GANCHO_BASE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "gancho_modelo.py")
sys.path.insert(0, os.path.dirname(os.path.abspath(_ruta)))
_s = importlib.util.spec_from_file_location("gancho_base", _ruta)
_b = importlib.util.module_from_spec(_s)
_s.loader.exec_module(_b)
globals().update({k: v for k, v in vars(_b).items() if not k.startswith("__")})

_PASES = any(a.endswith("pases.py") for a in sys.argv)      # geometry pass: the house must not be in it at all
_casa: list = []


def configurar(proy: dict) -> None:
    global BLEND
    if hasattr(_b, "configurar"):
        _b.configurar(proy)
    BLEND = _b.BLEND


def _tapar() -> None:
    for ob in _casa:
        if _PASES:
            ob.hide_render = True
        else:
            ob.visible_camera = False       # it still casts its shadow


def armar(motor: str) -> None:
    _b.armar(motor)
    caja = [float(v) for v in os.environ["CASA"].split(",")] if os.environ.get("CASA") else None
    dejar = tuple(v for v in os.environ.get("DEJAR", "").split(",") if v)
    _casa.clear()
    for ob in bpy.data.objects:
        if ob.type not in {"MESH", "CURVE", "SURFACE", "FONT", "META"} or ob.hide_render:
            continue
        if caja is None:
            if ob.get("clase") not in (None, "terreno", "exterior", "fondo"):
                _casa.append(ob)
            continue
        c = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        xs, ys = [v.x for v in c], [v.y for v in c]
        if min(xs) > caja[0] and min(ys) > caja[1] and max(xs) < caja[2] and max(ys) < caja[3] and not (dejar and ob.name.startswith(dejar)):
            _casa.append(ob)
    if not _casa:
        sys.exit("gancho_paisaje: nothing to hide. Give the house as CASA=x0,y0,x1,y1")
    print(f"[paisaje] hidden: {len(_casa)} objects", flush=True)
    _tapar()


def cuadro(toma: dict, t: float, u: float) -> None:
    _b.cuadro(toma, t, u)
    _tapar()
