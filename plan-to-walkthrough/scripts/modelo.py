"""Builds the closed 3D model of a house from planta.json. Generic: every measure lives in the JSON (references/plan-format.md).

    blender -b -P modelo.py -- planta.json                   check, then modelo.blend + control-planta.jpg + control-fachadas.jpg (+ recorrido.json if there is none)
    blender -b -P modelo.py -- planta.json --actualizar      also refresh cuartos, puertas and plano of an existing recorrido.json; tomas stay
    python3 modelo.py planta.json                            check only, no Blender needed
  Exit code 1 if the plan has any error (nothing is built then) or if the finished model lets a ray out of a room. On macOS "blender" is /Applications/Blender.app/Contents/MacOS/Blender.

How the model stays closed without booleans
  walls     every wall end is cut by its neighbours: mitred corners at any angle, T ends taken into the wall they meet. Then the wall is
            split along its axis at each opening, and each stretch in height: below the sill, above the lintel, or full height.
  openings  frame, glass and leaf take their size from the opening and go a few millimetres into the wall. A slot cannot exist.
  roof      walls without "alto" end 5 mm inside the underside of the roof above them, sloped or not.
            Wings that meet: each one gets its own roof and the highest rules at every point, which is what draws the valleys.
  floors    rooms are drawn on the wall axes, so two floors meet under the door and never overlap.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import traceback
import unicodedata

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

import camara  # noqa: E402  (first: it explains a missing numpy)
import numpy as np  # noqa: E402

try:
    import bmesh
    import bpy
    from mathutils import Matrix
except ImportError:
    bpy = None

CORTE = 1.2            # height of the section drawn in control-planta.jpg
NODO = 0.02            # two wall ends closer than this are the same corner
METE = 0.003           # how far frames, glass and T ends go into what they touch: no slot and no coincident faces
BAJO_PISO = 0.012      # the wall under a door stops this far below the floor
JAMBA, PERFIL = 0.04, 0.05     # door jamb and window profile
HOJA = 0.04            # leaf thickness
PASO = 0.60            # free depth asked for on both sides of a door

# Used for anything the plan does not define. Any of them can be redefined in "materiales".
MATERIALES = {
    "revoque": {"color": "#E6E0D5"}, "cielorraso": {"color": "#F4F2EE"}, "piso": {"color": "#CDC3B3", "rugosidad": 0.4},
    "techo": {"color": "#55575A"}, "carpinteria": {"color": "#2E2F31", "rugosidad": 0.4}, "hoja": {"color": "#B58E63"},
    "vidrio": {"color": "#BFD9E2", "vidrio": True}, "madera": {"color": "#A9835A"}, "tela": {"color": "#CFC8BA", "rugosidad": 0.9},
    "ropa de cama": {"color": "#F3F0EA", "rugosidad": 0.9}, "loza": {"color": "#F6F6F4", "rugosidad": 0.15}, "piedra": {"color": "#8F8A82", "rugosidad": 0.4},
    "frente de mueble": {"color": "#DAD3C6"}, "metal": {"color": "#9A9C9E", "rugosidad": 0.25, "metal": 1.0}, "negro": {"color": "#1E1F21", "rugosidad": 0.3},
    "terreno": {"color": "#8B9468", "rugosidad": 1.0},
}

# Library of the skill: ready pieces (piezas.py draws them), materials and textures. "textura": "biblioteca:rough_linen" points to its folder.
BIBLIOTECA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "biblioteca")


def de_biblioteca(ruta: str) -> str:
    return os.path.join(BIBLIOTECA, "texturas", ruta[11:]) if ruta.startswith("biblioteca:") else ruta


def leer_biblioteca(nombre: str) -> dict:
    ruta = os.path.join(BIBLIOTECA, nombre)
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


PIEZAS = leer_biblioteca("catalogo.json")
# Pieces drawn in piezas.py that borrow parts of a bought model (BlenderKit, not in the public repository)
USA_MODELOS = {"cama": ["bed_slipson.blend", "bed_ultima_throw.blend"], "cama tapizada": ["bed_slipson.blend"], "silla wishbone": ["ch24_wishbone_chair.blend"],
               "inodoro suspendido": ["wall_hung_toilet.blend"], "bidet suspendido": ["wall_hung_bidet.blend"],
               "bacha": ["minimalist_bathroom_vanity.blend", "axor_wall_faucet.blend"], "mesada de pared a pared": ["minimalist_bathroom_vanity.blend", "axor_wall_faucet.blend"], "ducha": ["black_shower_system.blend"]}
for _n, _d in leer_biblioteca("materiales.json").items():
    MATERIALES.setdefault(_n, {k: (de_biblioteca(v) if k == "textura" else v) for k, v in _d.items()})

# Default size (width, depth, height) and materials (main, secondary) of each piece of furniture.
MUEBLES = {
    "cama": ((1.60, 2.05, 1.00), "madera", "tela"), "mesa de luz": ((0.45, 0.40, 0.50), "madera", "metal"), "mesa": ((1.60, 0.90, 0.75), "madera", None),
    "silla": ((0.45, 0.50, 0.85), "madera", None), "sofa": ((2.10, 0.90, 0.80), "tela", None), "sillon": ((0.85, 0.85, 0.80), "tela", None),
    "mesada": ((2.40, 0.60, 0.90), "frente de mueble", "piedra"), "isla": ((1.80, 0.90, 0.90), "frente de mueble", "piedra"),
    "placard": ((1.80, 0.60, 2.40), "frente de mueble", "metal"), "escritorio": ((1.20, 0.60, 0.75), "madera", None),
    "estante": ((0.90, 0.35, 1.80), "madera", None), "vanitory": ((0.80, 0.45, 0.85), "frente de mueble", "loza"),
    "inodoro": ((0.38, 0.68, 0.78), "loza", None), "bidet": ((0.36, 0.56, 0.40), "loza", None), "ducha": ((0.90, 0.90, 2.00), "loza", "vidrio"),
    "caja": ((0.50, 0.50, 0.50), "madera", None), "cilindro": ((0.50, 0.50, 0.50), "madera", None),
}
ALIAS = {"mesa_luz": "mesa de luz", "mesita": "mesa de luz", "biblioteca": "estante", "lavatorio": "vanitory", "pano fijo": "paño fijo", "ropero": "placard",
         "a dos aguas": "dos aguas", "2 aguas": "dos aguas", "a cuatro aguas": "cuatro aguas", "4 aguas": "cuatro aguas", "una agua": "un agua", "una caida": "un agua"}
TIPOS = ("puerta", "corrediza", "ventana", "paño fijo", "vano")
TECHOS = ("plano", "un agua", "dos aguas", "cuatro aguas", "mariposa")

# Keys of each section: n number, p point, P polygon, s text, b true/false, ? checked where it is used. * = required.
ESQUEMA = {
    "muros": {"id": "s*", "a": "p*", "b": "p*", "espesor": "n*", "alto": "?", "material": "?"},
    "aberturas": {"codigo": "s*", "muro": "s*", "tipo": "s*", "centro": "n*", "ancho": "n*", "alto": "n*", "antepecho": "n", "abierta": "?", "bisagra": "s",
                  "abre_hacia": "s", "corre_hacia": "s", "hojas": "n", "hoja": "s", "material": "s", "material_hoja": "s"},
    "ambientes": {"nombre": "s*", "poligono": "P*", "cielo": "?", "piso": "s", "material_cielo": "s", "abierto": "b"},
    "muebles": {"id": "s", "tipo": "s*", "centro": "p*", "frente": "n", "medidas": "?", "z": "n", "material": "s", "material2": "s", "bacha": "n", "anafe": "n",
                "asset": "s", "objeto": "s", "asset_giro": "n", "con_techo": "b", "pieza": "s", "op": "?"},
    "techo": {"id": "s*", "poligono": "P*", "alto": "n*", "pendiente": "n", "sube_hacia": "n", "alero": "?", "espesor": "n", "material": "s", "material_inferior": "s",
              "tipo": "s", "cumbrera": "n", "alto_max": "n", "parapeto": "n", "entra_en": "s"},
}
CLAVE = {"muros": "id", "aberturas": "codigo", "ambientes": "nombre", "muebles": "id", "techo": "id"}
RAIZ = {"proyecto", "materiales", "exterior", "fotos", "plano", "de_donde"} | set(ESQUEMA)


class Avisos:
    def __init__(self):
        self.errores, self.avisos = [], []

    def error(self, donde, msg):
        self.errores.append(f"{donde}: {msg}")

    def aviso(self, donde, msg):
        self.avisos.append(f"{donde}: {msg}")

    def mostrar(self) -> bool:
        for m in self.avisos:
            print(f"WARNING  {m}", flush=True)
        for m in self.errores:
            print(f"ERROR    {m}", flush=True)
        if self.errores:
            print(f"[modelo] {len(self.errores)} error(s) in the plan: nothing was built", flush=True)
        return not self.errores


# ================================================================== plane geometry
def cruz(a, b) -> float:
    return float(a[0] * b[1] - a[1] * b[0])


def izq(d) -> np.ndarray:
    return np.array([-d[1], d[0]])


def corte_rectas(p, d, q, e):
    """Point where line p + s d meets q + t e, None if parallel."""
    k = cruz(d, e)
    return None if abs(k) < 1e-9 else p + d * (cruz(q - p, e) / k)


def rumbo_a_vector(g: float) -> np.ndarray:
    """Compass bearing in degrees (0 = north = +y, 90 = east = +x) to unit vector."""
    return np.array([math.sin(math.radians(g)), math.cos(math.radians(g))])


def area(pol) -> float:
    p = np.asarray(pol)
    q = np.roll(p, -1, axis=0)
    return 0.5 * float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum())


def dentro(pol, p) -> bool:
    return bool(camara.dentro(pol, np.array([p[0]]), np.array([p[1]]))[0])


def al_segmento(p, a, b) -> float:
    d = b - a
    return float(np.linalg.norm(p - a - d * np.clip(np.dot(p - a, d) / max(1e-12, np.dot(d, d)), 0, 1)))


def al_borde(pol, p) -> float:
    return min(al_segmento(p, a, b) for a, b in zip(pol, np.roll(pol, -1, axis=0)))


def limpio(pol) -> list:
    """Same polygon without repeated points (the last one goes if it repeats the first: the sides keep their order)."""
    r = [np.asarray(p, float) for p in pol]
    return [p for i, p in enumerate(r) if np.linalg.norm(p - r[(i + 1) % len(r)]) > 1e-6]


def se_cruza(pol) -> bool:
    n = len(pol)
    for i in range(n):
        a, b = pol[i], pol[(i + 1) % n]
        for j in range(i + 2, n):
            if (j + 1) % n == i:
                continue
            c, d = pol[j], pol[(j + 1) % n]
            if cruz(b - a, c - a) * cruz(b - a, d - a) < -1e-9 and cruz(d - c, a - c) * cruz(d - c, b - c) < -1e-9:
                return True
    return False


def desplazar(pol, dist) -> np.ndarray:
    """Counterclockwise polygon with each edge moved outwards by its own distance."""
    n, sal = len(pol), []
    lineas = []
    for i in range(n):
        d = pol[(i + 1) % n] - pol[i]
        d = d / np.linalg.norm(d)
        lineas.append((pol[i] - izq(d) * dist[i], d, pol[(i + 1) % n] - izq(d) * dist[i]))
    for i in range(n):
        (p, d, fin), (q, e, _) = lineas[i - 1], lineas[i]
        x = corte_rectas(p, d, q, e) if abs(cruz(d, e)) > 1e-3 else None
        sal += [x] if x is not None else [fin, q]
    return np.array(limpio(sal))


def triangular(pol) -> list:
    """Ear clipping of a simple counterclockwise polygon."""
    v, r = list(range(len(pol))), []
    while len(v) > 3:
        for k in range(len(v)):
            i, j, l = v[k - 1], v[k], v[(k + 1) % len(v)]
            t = [pol[i], pol[j], pol[l]]
            if cruz(t[1] - t[0], t[2] - t[1]) > 1e-12 and not any(
                    all(cruz(t[(q + 1) % 3] - t[q], pol[m] - t[q]) > 1e-9 for q in range(3)) for m in v if m not in (i, j, l)):
                r.append(t)
                break
        v.pop(k)
    return r + [[pol[i] for i in v]]


def penetra(P, Q) -> float:
    """How deep two convex polygons overlap, in metres. Zero or less: they do not."""
    P, Q, peor = np.asarray(P), np.asarray(Q), math.inf
    for R in (P, Q):
        for a, b in zip(R, np.roll(R, -1, axis=0)):
            n = izq(b - a)
            L = np.linalg.norm(n)
            if L > 1e-9:
                p, q = P @ n / L, Q @ n / L
                peor = min(peor, min(p.max(), q.max()) - max(p.min(), q.min()))
    return float(peor)


def pisan(P, Q) -> float:
    """Same for any simple polygons."""
    return max(penetra(a, b) for a in triangular(P) for b in triangular(Q))


def puntos_interiores(pol, paso) -> list:
    """Grid of points inside a polygon."""
    (x0, y0), (x1, y1) = np.min(pol, 0), np.max(pol, 0)
    return [np.array([x, y]) for x in np.arange(x0 + 0.05, x1, paso) for y in np.arange(y0 + 0.05, y1, paso) if dentro(pol, (x, y))]


def punto_interior(pol) -> np.ndarray:
    """The point farthest from every side: where a label fits."""
    return max(puntos_interiores(pol, max(0.05, float(np.ptp(pol, 0).max()) / 40)), key=lambda p: al_borde(pol, p), default=np.mean(pol, 0))


def rectangulo(c, eje, ancho, fondo) -> np.ndarray:
    """Four corners, counterclockwise; eje = direction of the width."""
    x, y = eje * ancho / 2, izq(eje) * fondo / 2
    return np.array([c - x - y, c + x - y, c + x + y, c - x + y])


# ================================================================== reading and form
def sin_tilde(s) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()


def tipo_de(s, validos):
    n = sin_tilde(s)
    n = sin_tilde(ALIAS.get(n, n)).replace("_", " ")
    return next((v for v in validos if sin_tilde(v) == n), None)


def es_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def es_punto(v) -> bool:
    return isinstance(v, list) and len(v) == 2 and all(es_num(q) for q in v)


def leer(ruta: str, av: Avisos) -> dict:
    """The JSON with its shape checked: required keys, types, repeated names, unknown keys."""
    with open(ruta, encoding="utf-8") as f:
        try:
            pl = json.load(f)
        except json.JSONDecodeError as e:
            av.error(os.path.basename(ruta), f"not valid JSON, line {e.lineno} column {e.colno}: {e.msg}")
            return {}
    pl["_dir"] = os.path.dirname(os.path.abspath(ruta))
    for k in pl:
        if k not in RAIZ and not k.startswith("_"):
            av.aviso(k, "unknown section, ignored")
    for d in pl.get("materiales", {}).values():
        if isinstance(d, dict) and d.get("textura"):
            d["textura"] = de_biblioteca(d["textura"])
    if isinstance(pl.get("techo"), dict):
        pl["techo"] = [pl["techo"]]
    prueba = {"n": es_num, "p": es_punto, "P": lambda v: isinstance(v, list) and len(v) >= 3 and all(map(es_punto, v)),
              "s": lambda v: isinstance(v, str) and v, "b": lambda v: isinstance(v, bool), "?": lambda v: True}
    pide = {"n": "a number", "p": "a point [x, y]", "P": "a list of 3 or more points [x, y]", "s": "a text", "b": "true or false"}
    for sec, claves in ESQUEMA.items():
        vistos, cuenta = {}, {}
        for i, d in enumerate(pl.setdefault(sec, [])):
            if sec == "muebles" and "id" not in d:
                t = tipo_de(d.get("tipo", ""), MUEBLES) or "mueble"
                cuenta[t] = cuenta.get(t, 0) + 1
                d["id"] = f"{t} {cuenta[t]}"
            nombre = d.get(CLAVE[sec])
            donde = f"{sec} {nombre or 'no. ' + str(i + 1)}"
            for k, t in claves.items():
                if k not in d:
                    if t.endswith("*"):
                        av.error(donde, f"\"{k}\" is missing")
                elif not prueba[t[0]](d[k]):
                    av.error(donde, f"\"{k}\" must be {pide[t[0]]}, it is {json.dumps(d[k], ensure_ascii=False)}")
            for k in d:
                if k not in claves and not k.startswith("_") and k != "nota":
                    av.aviso(donde, f"unknown key \"{k}\", ignored")
            if nombre in vistos:
                av.error(donde, f"this name is used twice ({sec} no. {vistos[nombre] + 1} and no. {i + 1})")
            vistos.setdefault(nombre, i)
    if not pl["muros"]:
        av.error("muros", "there are no walls")
    return pl


# ================================================================== roof
def recortar(pol, cortes) -> np.ndarray:
    """Convex polygon cut by half planes (q, n): what stays is on the side n points to."""
    pol = list(pol)
    for q, n in cortes:
        sal, s = [], [float(np.dot(p - q, n)) for p in pol]
        for i, (p, sp) in enumerate(zip(pol, s)):
            r, sr = pol[(i + 1) % len(pol)], s[(i + 1) % len(pol)]
            if sp >= -1e-7:
                sal.append(p)
            if min(sp, sr) < -1e-7 and max(sp, sr) > 1e-7:
                sal.append(p + (r - p) * sp / (sp - sr))
        pol = limpio(sal)
    return np.array(pol)


def lados_de(pol) -> list:
    """The half planes that make a counterclockwise convex polygon."""
    return [(a, izq(b - a) / np.linalg.norm(b - a)) for a, b in zip(pol, np.roll(pol, -1, axis=0))]


def hay(pol) -> bool:
    return len(pol) >= 3 and abs(area(pol)) > 1e-4


def restar(pol, H) -> list:
    """Convex polygon minus a convex one, in as few convex pieces as possible."""
    L, mejor = lados_de(H), None
    if not hay(recortar(pol, L)):
        return [pol]
    for k in range(len(L)):
        resto, sal = pol, []
        for q, n in L[k:] + L[:k]:
            fuera = recortar(resto, [(q, -n)])
            if hay(fuera):
                sal.append(fuera)
            resto = recortar(resto, [(q, n)])
        if mejor is None or len(sal) < len(mejor):
            mejor = sal
    return mejor


def quitar(pol, H) -> list:
    """Convex polygon minus several convex ones."""
    trozos = [pol]
    for h in H:
        trozos = [t for x in trozos for t in restar(x, h)]
    return trozos


def mas_alto(u, v, igual=False):
    """Half plane where slope u is higher than slope v, as cuts for recortar. None = nowhere."""
    g = u[1] * u[3] - v[1] * v[3]                           # a slope is (point, direction it goes up, height there, slope)
    c = u[2] - v[2] - float(np.dot(u[0], u[1])) * u[3] + float(np.dot(v[0], v[1])) * v[3]
    if np.linalg.norm(g) < 1e-9:
        return [] if c > 1e-6 or (igual and c > -1e-6) else None
    return [(-g * c / float(np.dot(g, g)), g / np.linalg.norm(g))]


def distintas(S) -> list:
    """Slopes without repeats: two sides in line, one after the other, are one slope."""
    R = []
    for u in S:
        if not any(np.linalg.norm(u[1] - v[1]) < 1e-6 and abs(altura(u, v[0]) - v[2]) < 1e-6 for v in R):
            R.append(u)
    return R


def altura(u, p) -> float:
    return u[2] + u[3] * float(np.dot(np.asarray(p) - u[0], u[1]))


def entrantes(pol) -> list:
    """Inward corners of a counterclockwise polygon."""
    return [i for i in range(len(pol)) if cruz(pol[i] - pol[i - 1], pol[(i + 1) % len(pol)] - pol[i]) < -1e-6]


def alas(pol, idx=None) -> list:
    """The wings of an outline with inward corners: at each one, both sides are carried on to the other end of the house. [(convex polygon, number of the side of each edge)].
    The wings overlap where they meet; the highest one rules there, and that is what draws the valleys."""
    idx = list(range(len(pol))) if idx is None else idx
    R, n = entrantes(pol), len(pol)
    if not R:
        return [(pol, idx)]
    i, sal = R[0], []
    for desde, d in (((i - 1) % n, pol[i] - pol[i - 1]), (i, pol[i] - pol[(i + 1) % n])):      # side that comes in, side that goes out, both carried on past the corner
        d, choque = d / np.linalg.norm(d), None
        for k in range(n):
            a, b = pol[k], pol[(k + 1) % n]
            den = cruz(d, b - a)
            if k in (i, (i - 1) % n) or abs(den) < 1e-9 * np.linalg.norm(b - a):
                continue
            t, w = cruz(a - pol[i], b - a) / den, cruz(a - pol[i], d) / den
            if t > 1e-6 and -1e-7 <= w <= 1 + 1e-7 and (choque is None or t < choque[0] - 1e-9):
                choque = (t, k)
        x, k, L = pol[i] + d * choque[0], choque[1], []
        if desde == i:                                      # from the far point, along the side that goes out, round to the far point
            q = i
            L.append((x, idx[i]))
            while q != k:
                q = (q + 1) % n
                L.append((pol[q], idx[q]))
        else:
            q = k
            L.append((x, idx[k]))
            while q != (i - 1) % n:
                q = (q + 1) % n
                L.append((pol[q], idx[q]))
        L = [v for v, w in zip(L, L[1:] + L[:1]) if np.linalg.norm(v[0] - w[0]) > 1e-6]
        sal += alas(np.array([v[0] for v in L]), [v[1] for v in L])
    unicas = []
    for pol, idx in sal:
        if not any(abs(area(pol) - area(q)) < 1e-6 and np.linalg.norm(pol.mean(0) - q.mean(0)) < 1e-6 for q, _ in unicas):
            unicas.append((pol, idx))
    return unicas


def testeros(pol) -> set:
    """Free ends of the wings of an outline with inward corners: with a gable roof they are upright walls, without a slope of their own."""
    n, R, largo = len(pol), set(entrantes(pol)), lambda i: float(np.linalg.norm(pol[(i + 1) % len(pol)] - pol[i]))
    C = sorted((i for i in range(n) if not {i, (i + 1) % n} & R and {(i - 1) % n, (i + 2) % n} & R), key=largo)
    sal = set()
    for i in C:                                             # of two that share a corner, the end is the short one and the other is the side of the wing
        if not {(i - 1) % n, (i + 1) % n} & sal:
            sal.add(i)
    return sal


def aguas(tipo, pol, cumbrera) -> tuple:
    """The slopes of a roof without inward corners, as (point at the lowest height, direction it goes up), and whether the roof is the lowest (1) or the highest (-1) of them."""
    if tipo == "cuatro aguas":                              # one slope per side: the hips come out by themselves, with any number of sides
        return [(a, n) for a, n in lados_de(pol)], 1
    if cumbrera is None:                                    # along the longest side
        d = max((b - a for a, b in zip(pol, np.roll(pol, -1, axis=0))), key=np.linalg.norm)
        d = d / np.linalg.norm(d)
    else:
        d = cumbrera if isinstance(cumbrera, np.ndarray) else rumbo_a_vector(cumbrera)
    n = izq(d)
    s = [float(np.dot(p, n)) for p in pol]
    if tipo == "mariposa":
        q = pol[int(np.argmin(s))] + n * (max(s) - min(s)) / 2
        return [(q, n), (q, -n)], -1
    return [(pol[int(np.argmin(s))], n), (pol[int(np.argmax(s))], -n)], 1


def repartir(P) -> list:
    """Wings that overlap [(polygon, slope), ...]: each one keeps the part where it is the highest."""
    sal = []
    for k, ala in enumerate(P):
        for Q, u in ala:
            trozos = [Q]
            for m, otra in enumerate(P):
                for R, v in otra if m != k else []:
                    c = mas_alto(v, u, igual=m < k)
                    H = recortar(R, c) if c is not None else []
                    if hay(H):
                        trozos = [t for q in trozos for t in restar(q, H)]
            sal += [(q, u) for q in trozos]
    return sal


def unir(pols) -> list:
    """Pieces that touch without overlapping, joined into as few outlines as possible: a slope is one slab, without seams. If it cannot be done, the same pieces."""
    if len(pols) < 2:
        return pols
    P, lados = [], []
    def punto(p):
        k = next((i for i, q in enumerate(P) if np.linalg.norm(p - q) < 1e-4), None)
        if k is None:
            P.append(p)
        return len(P) - 1 if k is None else k
    I = [[punto(p) for p in pol] for pol in pols]
    for idx in I:                                           # every side, cut at the corners of the others that lie on it
        for i, k in zip(idx, idx[1:] + idx[:1]):
            d = P[k] - P[i]
            en = sorted((float(np.dot(q - P[i], d)), j) for j, q in enumerate(P) if al_segmento(q, P[i], P[k]) < 1e-4) if i != k else []
            lados += [(a, b) for (_, a), (_, b) in zip(en, en[1:])]
    queda = [v for v in lados if (v[1], v[0]) not in lados]
    if len(set(queda)) != len(queda):
        return pols
    sal = []
    while queda:
        a, b = queda.pop()
        vuelta = [a, b]
        while vuelta[-1] != a:
            d = P[vuelta[-1]] - P[vuelta[-2]]
            sigue = [v for v in queda if v[0] == vuelta[-1]]
            if not sigue:
                return pols
            v = max(sigue, key=lambda v: math.atan2(cruz(d, P[v[1]] - P[v[0]]), float(np.dot(d, P[v[1]] - P[v[0]]))))
            queda.remove(v)
            vuelta.append(v[1])
        q = [P[i] for i in vuelta[:-1]]
        q = [p for i, p in enumerate(q) if al_segmento(p, q[i - 1], q[(i + 1) % len(q)]) > 1e-4]        # corners in line are not corners
        if len(q) < 3 or area(np.array(q)) < 0:             # a hole in the middle
            return pols
        sal.append(np.array(q))
    return sal if abs(sum(map(area, sal)) - sum(map(area, pols))) < 1e-3 else pols


def lado_comun(a, b):
    """Side of outline a that lies on a side of outline b: its number, or None."""
    for i, (p, q) in enumerate(zip(a, np.roll(a, -1, axis=0))):
        for c, d in zip(b, np.roll(b, -1, axis=0)):
            if np.linalg.norm(q - p) > 0.3 and al_segmento(p, c, d) < 0.05 and al_segmento(q, c, d) < 0.05:
                return i
    return None


def resolver_techos(pl, M, av) -> list:
    """Every roof as flat convex pieces: "pol" is the piece with its eaves, "sobre" the outlines it covers, "todo" the outline of its entry."""
    E = []
    for d in pl["techo"]:
        donde, pol = f"techo {d['id']}", np.array(limpio(d["poligono"]))
        q = dict(id=d["id"], datos=d, donde=donde, todo=pol if area(pol) > 0 else pol[::-1], e=d.get("espesor", 0.20), pend=d.get("pendiente"))
        q["tipo"] = tipo_de(d.get("tipo", "un agua" if d.get("pendiente") or "alto_max" in d else "plano"), TECHOS)
        if q["tipo"] is None:
            av.error(donde, f"unknown \"tipo\" \"{d['tipo']}\". Known: {', '.join(TECHOS)}")
            q["tipo"] = "plano"
        if se_cruza(q["todo"]):
            av.error(donde, "its outline crosses itself")
            continue
        if q["e"] < 0.03:
            av.error(donde, "\"espesor\" must be 0.03 m or more")
        if q["pend"] is not None and q["pend"] < 0:
            av.error(donde, "\"pendiente\" must be positive: turn \"sube_hacia\" round instead")
        if q["tipo"] == "un agua" and "sube_hacia" not in d:
            av.error(donde, "\"sube_hacia\" is missing: the bearing towards which it goes up")
        if q["tipo"] != "plano" and not q["pend"] and d.get("alto_max") is None:
            av.error(donde, f"a roof \"{q['tipo']}\" needs \"pendiente\" (0.30 = 30%) or \"alto_max\", the height of the underside at its highest point")
            q["pend"] = 0.3                                 # only to go on checking the rest
        if d.get("parapeto") and (q["tipo"] != "plano" or d["parapeto"] < 0.05):
            av.error(donde, "\"parapeto\" is the height of the low wall over the edge of a roof \"plano\", in metres")
        if q["tipo"] == "mariposa" and entrantes(q["todo"]):
            av.error(donde, "a roof \"mariposa\" needs an outline without inward corners: give each wing its own roof")
            q["tipo"] = "plano"
        E.append(q)
    por_id, listos, T = {q["id"]: q for q in E}, [], []
    orden = [q for q in E if not q["datos"].get("entra_en")] + [q for q in E if q["datos"].get("entra_en")]
    for q in orden:
        madre = q["datos"].get("entra_en")
        k = lado_comun(q["todo"], por_id[madre]["todo"]) if madre in por_id and madre != q["id"] else None
        if k is not None:                                   # unless "cumbrera" says something else, the ridge points at the roof it goes into, along the sides of the wing
            c = [q["todo"][(k + i) % len(q["todo"])] for i in (-1, 0, 1, 2)]
            v = (c[1] - c[0]) / np.linalg.norm(c[1] - c[0]) + (c[2] - c[3]) / np.linalg.norm(c[2] - c[3])
            q["hacia"] = v / np.linalg.norm(v)
        q["pares"] = una_cubierta(q, M, av)
        if madre is not None:
            if madre not in por_id or madre == q["id"]:
                av.error(q["donde"], f"\"entra_en\" says \"{madre}\" and there is no other roof with that name")
            elif por_id[madre] not in listos:
                av.error(q["donde"], f"\"entra_en\" says \"{madre}\", which goes into another roof itself: write that one first in the list")
            else:
                entrar(q, por_id[madre], av)
        listos.append(q)
    for q in E:
        cortar_aleros(q, E)
    for q in E:
        G = []
        for pol, u in q["pares"]:
            igual = next((g for v, g in G if np.linalg.norm(u[1] * u[3] - v[1] * v[3]) < 1e-6 and abs(altura(u, v[0]) - v[2]) < 1e-6), None)
            if igual is None:
                G.append((u, [pol]))
            else:
                igual.append(pol)
        q["pares"] = [(pol, u) for u, g in G for pol in unir(g)]
        for i, (pol, u) in enumerate(q["pares"]):
            T.append(dict(id=q["id"] if len(q["pares"]) == 1 else f"{q['id']} agua {i + 1}", datos=q["datos"], tipo=q["tipo"], e=q["e"], todo=q["todo"], sobre=q.get("sobre", [q["todo"]]), junto=[*q.get("apoya", []), q["datos"].get("entra_en")],
                          pol=pol, plano=u, p0=u[0], dir=u[1], pend=u[3], lados=q["lados"]))
    return T


def cortar_aleros(q, E) -> None:
    """A lean-to: roof q ends against the wall of the house beside it ("alero" null there). The eaves of that house stop at the wall over the lean-to, unless they pass clear above it."""
    al = q["datos"].get("alero")
    for w in E if isinstance(al, list) and None in al and not entrantes(q["todo"]) else []:
        k = lado_comun(q["todo"], w["todo"]) if w is not q and q["datos"].get("entra_en") != w["id"] and w["datos"].get("entra_en") != q["id"] else None
        if k is None or q["lados"][k] is not None:
            continue
        q["apoya"] = [*q.get("apoya", []), w["id"]]
        casa = [a for a, _ in alas(desplazar(w["todo"], [q["medio"][k] - 0.004] * len(w["todo"])))]
        fuera = [(t, v) for Q, v in q["pares"] for t in quitar(Q, casa)]       # what q covers beyond the wall of w
        if not any(altura(u, p) < altura(v, p) + q["e"] - 1e-6 for R, u in w["pares"] for F, v in fuera for p in recortar(R, lados_de(F))):
            continue
        w["pares"] = [(t, u) for R, u in w["pares"] for t in quitar(R, [F for F, _ in fuera])]


def una_cubierta(q, M, av) -> list:
    """One entry of "techo" by itself: eaves, slopes and highest point. [(convex polygon with eaves, slope)]"""
    d, todo, tipo, donde, n = q["datos"], q["todo"], q["tipo"], q["donde"], len(q["todo"])
    al = d.get("alero", 0.0)
    lista = al if isinstance(al, list) else [al] * n
    if len(lista) != n or not all(v is None or es_num(v) for v in lista):
        av.error(donde, f"\"alero\" must be one number, or a list with one value (number or null) per edge: {n}")
        lista = [0.0] * n
    if area(np.array(limpio(d["poligono"]))) < 0 and isinstance(al, list):       # the outline was given clockwise: same edges, other order
        lista = [lista[(n - 2 - i) % n] for i in range(n)]
    bajo = [next((m for m in M if muro_en_lado(m, a, b)), None) for a, b in zip(todo, np.roll(todo, -1, axis=0))]
    h = [max((m["h"] for m in M if muro_en_lado(m, a, b)), default=0.0) for a, b in zip(todo, np.roll(todo, -1, axis=0))]
    ele = tipo in ("dos aguas", "cuatro aguas") and bool(entrantes(todo))
    libres = testeros(todo) if ele and tipo == "dos aguas" else set()
    if ele:                                                 # a valley only closes if the eaves on both sides of it are equal
        con = [i for i in range(n) if i not in libres]
        if len({lista[i] for i in con}) > 1:
            av.error(donde, "with inward corners, all the sides with a slope need the same \"alero\" (the free ends of a gable roof may have another)")
        lista = [lista[i] if i in libres else lista[con[0]] for i in range(n)]
        h = [h[i] if i in libres else max(h) for i in range(n)]
    dist = [0.0 if v is None else v + w for v, w in zip(lista, h)]
    q["medio"] = [max((m["h"] for m in M if muro_en_lado(m, a, b)), default=0.0) for a, b in zip(todo, np.roll(todo, -1, axis=0))]
    q["dist"], q["lados"] = dist, [None if v is None else (m, a, b) if m else () for v, m, a, b in zip(lista, bajo, todo, np.roll(todo, -1, axis=0))]
    borde, z, uno = desplazar(todo, dist), d["alto"], 1.0   # first with a slope of 1, to know how far it goes up
    if ele:
        P = []
        for pol, idx in alas(borde):
            L = lados_de(todo)
            S = distintas([(*L[i], z, uno) for i in idx if i not in libres])
            P.append([(Q, u) for u in S for Q in [recortar(pol, [c for v in S if v is not u for c in mas_alto(v, u, igual=True) or []])] if hay(Q)])
        pares = repartir(P)
    elif tipo in TECHOS[2:]:
        S, signo = aguas(tipo, todo, d.get("cumbrera", q.get("hacia")))
        S = distintas([(p, v, z, uno) for p, v in S])
        pares = [(Q, u) for u in S for Q in [recortar(borde, [c for v in S if v is not u for c in (mas_alto(v, u, True) if signo > 0 else mas_alto(u, v, True)) or []])] if hay(Q)]
    else:
        v = rumbo_a_vector(d.get("sube_hacia", 0.0))
        pares = [(borde, (min(todo, key=lambda p: float(np.dot(p, v))), v, z, uno))]       # "alto" is the underside at the lowest corner of the polygon
    sube = max((altura(u, p) - z for pol, u in pares for p in puntos_sobre(pol, [todo])), default=1.0)
    arriba, pend = d.get("alto_max"), q["pend"]
    if arriba is not None:
        if arriba <= z or tipo == "plano":
            av.error(donde, "\"alto_max\" must be higher than \"alto\", and goes with a sloped roof")
        elif pend is not None and abs(z + pend * sube - arriba) > 0.03:
            av.error(donde, f"\"pendiente\" {pend} takes it to {z + pend * sube:.2f} m and \"alto_max\" says {arriba:.2f} m: keep only one")
        else:
            pend = (arriba - z) / sube
    return [(pol, (*u[:3], pend or 0.0)) for pol, u in pares]


def puntos_sobre(pol, sobre) -> list:
    """Corners of the part of a roof piece that is over the house itself, without the eaves."""
    R = [p for p in pol if any(dentro(s, p) or al_borde(s, p) < 1e-6 for s in sobre)]
    for s in sobre:
        R += [p for p in s if dentro(pol, p) or al_borde(pol, p) < 1e-6]
        for a, b in zip(pol, np.roll(pol, -1, axis=0)):
            for c, d in zip(s, np.roll(s, -1, axis=0)):
                if abs(cruz(b - a, d - c)) > 1e-9:
                    x = corte_rectas(a, b - a, c, d - c)
                    if al_segmento(x, a, b) < 1e-6 and al_segmento(x, c, d) < 1e-6:
                        R.append(x)
    return R


def entrar(q, madre, av) -> None:
    """Roof q goes on into the roof beside it until it dies against its slope. What is hidden of the other one goes away."""
    donde, k = q["donde"], lado_comun(q["todo"], madre["todo"])
    if entrantes(q["todo"]):
        return av.error(donde, "a roof with \"entra_en\" needs an outline without inward corners")
    if k is None:
        return av.error(donde, f"\"entra_en\" {madre['id']}: one of its sides has to lie, whole, on a side of {madre['id']}")
    L = lados_de(q["todo"])
    adentro = -L[k][1]                                      # from the shared side into the other house
    lejos = float(max(np.linalg.norm(p - r) for p in q["todo"] for r in madre["todo"])) + 5
    borde = [(a - n * w, n) for (a, n), w in zip(L, q["dist"])]
    c = q["todo"].mean(0)
    caja = np.array([c + lejos * np.array(v) for v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    largo = recortar(caja, [v for i, v in enumerate(borde) if i != k])           # the same house, without its end
    S = {id(u): u for _, u in q["pares"]}.values()
    if q["tipo"] == "cuatro aguas":
        S = [u for u in S if float(np.dot(u[1], L[k][1])) < 0.999]                # the end that goes in has no slope of its own
    signo = -1 if q["tipo"] == "mariposa" else 1
    ext = [(Q, u) for u in S for Q in [recortar(largo, [c for v in S if v is not u for c in (mas_alto(v, u, True) if signo > 0 else mas_alto(u, v, True)) or []])] if hay(Q)]
    de_frente = [float(np.dot(u[1], adentro)) * (u[3] > 0) > 0.05 for _, u in madre["pares"]]        # slopes that go up away from q: only those can stop it
    nuevos, propia, fin_madre = [], lados_de(q["todo"]), []
    for Q, u in ext:
        dentro_q = recortar(Q, propia)                      # over its own rooms it stays whole
        if hay(dentro_q):
            nuevos.append((dentro_q, u, False))
        for f in restar(Q, q["todo"]):
            f = [recortar(f, [(L[k][0], L[k][1])]), recortar(f, [(L[k][0], adentro)])]           # its eaves; its way into the other roof
            for g, pasa in ((f[0], False), (f[1], True)):
                trozos = [g] if hay(g) else []
                if pasa:                                    # only where there is another roof under it
                    trozos = [t for x in trozos for R, _ in madre["pares"] for t in [recortar(x, lados_de(R))] if hay(t)]
                for (R, v), frente in zip(madre["pares"], de_frente):
                    c = mas_alto(v, u, igual=True) if frente else []
                    H = recortar(R, c) if c is not None else []
                    if hay(H):
                        trozos = [t for x in trozos for t in restar(x, H)]
                nuevos += [(t, u, pasa) for t in trozos]
    for (R, v), frente in zip(madre["pares"], de_frente):
        trozos = [R]
        for Q, u, _ in nuevos if frente else []:
            c = mas_alto(u, v)
            H = recortar(Q, c) if c is not None else []
            if hay(H):
                trozos = [t for x in trozos for t in restar(x, H)]
        fin_madre += [(t, v) for t in trozos]
    for Q, u, pasa in nuevos:                               # where it goes in, its border has to touch the other roof
        for p, n in [(a + (b - a) * s, -izq(b - a) / np.linalg.norm(b - a)) for a, b in zip(Q, np.roll(Q, -1, axis=0)) for s in (0.03, 0.25, 0.5, 0.75, 0.97)] if pasa else []:
            if al_borde(q["todo"], p) < 0.02 or not dentro(madre["todo"], p) or al_borde(madre["todo"], p) < 0.02 or any(dentro(W, p + n * 1e-3) for W, *_ in nuevos):
                continue
            z = [altura(v, p) for R, v in madre["pares"] if dentro(R, p) or al_borde(R, p) < 1e-4]
            if z and min(abs(altura(u, p) - w) for w in z) > 0.02:
                return av.error(donde, f"goes into {madre['id']} but does not die against it: at ({p[0]:.2f}, {p[1]:.2f}) it is at {altura(u, p):.2f} m and {madre['id']} at {max(z):.2f} m. "
                                f"Along its sides it may not be higher than {madre['id']}, nor its highest point over the highest of {madre['id']}. If it is the taller wing, give it the corner and make {madre['id']} go into it; if it is a shed that rests against the wall, take \"entra_en\" out and put \"alero\" null on that side")
    if not any(pasa for *_, pasa in nuevos):
        return av.error(donde, f"is lower than {madre['id']} all along the side they share: take \"entra_en\" out, it ends against its wall")
    q["pares"], q["sobre"], madre["pares"] = [(Q, u) for Q, u, _ in nuevos], [q["todo"], *madre.get("sobre", [madre["todo"]])], fin_madre


def bajo_techo(t, p) -> float:
    """Height of the underside of the roof at p."""
    return altura(t["plano"], p)


def esta_en(t, p, borde="eje") -> bool:
    """borde "pol": with its eaves; "eje": only over the house, up to the wall axes."""
    return (dentro(t["pol"], p) or al_borde(t["pol"], p) < NODO) and (borde == "pol" or any(dentro(s, p) or al_borde(s, p) < NODO for s in t["sobre"]))


def techo_en(T, p, borde="eje"):
    """Highest roof over a point."""
    return max((t for t in T if esta_en(t, p, borde)), key=lambda t: bajo_techo(t, p), default=None)


def mismo_plano(t, w) -> bool:
    """Two pieces of one and the same slope: a wall under both of them has nothing to notice."""
    return t is w or (t is not None and w is not None and t["pend"] * w["pend"] >= 0 and np.linalg.norm(t["dir"] * t["pend"] - w["dir"] * w["pend"]) < 1e-6 and abs(bajo_techo(t, (0, 0)) - bajo_techo(w, (0, 0))) < 1e-4)


def revisar_techos(T, av) -> None:
    """Two roofs may share a line or go one over the other. Where they cross there is a valley, and that has to be drawn on purpose."""
    vistos = set()
    for i, t in enumerate(T):
        for w in T[i + 1:]:
            par = (t["datos"]["id"], w["datos"]["id"])
            if t["datos"] is w["datos"] or par in vistos or par[0] in w["junto"] or par[1] in t["junto"]:
                continue
            d = [(bajo_techo(t, p) - bajo_techo(w, p), p) for a, b in ((t, w), (w, t)) for p in [*puntos_interiores(a["pol"], 0.2), *a["pol"]] if dentro(b["pol"], p)]
            if d and min(d, key=lambda v: v[0])[0] < w["e"] and max(d, key=lambda v: v[0])[0] > -t["e"]:
                p = min(d, key=lambda v: abs(v[0]))[1]
                vistos.add(par)
                av.aviso(f"techo {par[0]}", f"crosses {par[1]} near ({p[0]:.2f}, {p[1]:.2f}): write \"entra_en\" in the lower of the two, with the name of the other, and they join in a valley; or \"alero\" null where one ends against the wall of the other")


# ================================================================== walls
def muro_en_lado(m, a, b) -> bool:
    """The wall runs along some part of segment a-b."""
    d = (b - a) / np.linalg.norm(b - a)
    if abs(cruz(d, m["u"])) > 0.02:
        return False
    s = sorted((float(np.dot(m["a"] - a, d)), float(np.dot(m["b"] - a, d))))
    return abs(cruz(d, m["a"] - a)) < 0.03 and min(s[1], np.linalg.norm(b - a)) - max(s[0], 0) > 0.05


def resolver_muros(pl, av) -> tuple:
    """Axis, direction and the polygon points of both ends of every wall. Also the points where walls meet."""
    M, nodos = [], []
    for d in pl["muros"]:
        if not 0.04 <= d["espesor"] <= 0.80:
            av.error(f"muros {d['id']}", f"thickness {d['espesor']} m: it must be between 0.04 and 0.80, in metres")
        m = dict(id=d["id"], datos=d, h=d["espesor"] / 2, a=np.array(d["a"], float), b=np.array(d["b"], float))
        if np.linalg.norm(m["b"] - m["a"]) < 0.05:
            av.error(f"muros {d['id']}", "both ends are in the same place")
            continue
        M.append(m)
    for m in M:                                             # ends that meet become exactly the same point
        for k in "ab":
            nodo = next((q for q in nodos if np.linalg.norm(q["p"] - m[k]) <= NODO), None)
            if nodo is None:
                nodo = dict(p=m[k], de=[])
                nodos.append(nodo)
            m[k] = nodo["p"]
            nodo["de"].append((m, k))
    for m in M:
        m["L"] = float(np.linalg.norm(m["b"] - m["a"]))
        m["u"] = (m["b"] - m["a"]) / m["L"]
        m["n"] = izq(m["u"])
        m["llegan"] = []                                    # partitions that end on this wall: (from, to, id)
    revisar_cruces(M, av)
    for q in nodos:
        unir_nodo(q, M, av)
    for m in M:
        m["s0"] = max(float(np.dot(p - m["a"], m["u"])) for p in m["punta_a"])          # straight stretch: openings fit in here
        m["s1"] = min(float(np.dot(p - m["a"], m["u"])) for p in m["punta_b"])
        if m["s0"] > m["s1"]:
            av.error(f"muros {m['id']}", "too short for the walls it joins: make it longer or join them directly")
    return M, nodos


def revisar_cruces(M, av) -> None:
    for i, m in enumerate(M):
        for w in M[i + 1:]:
            k = cruz(m["u"], w["u"])
            if abs(k) > 0.02:
                x = corte_rectas(m["a"], m["u"], w["a"], w["u"])
                s, t = float(np.dot(x - m["a"], m["u"])), float(np.dot(x - w["a"], w["u"]))
                if w["h"] + NODO < s < m["L"] - w["h"] - NODO and m["h"] + NODO < t < w["L"] - m["h"] - NODO:
                    av.error(f"muros {m['id']}", f"crosses {w['id']} at ({x[0]:.2f}, {x[1]:.2f}): split one of them in two walls that end on the axis of the other")
            else:
                s = sorted(float(np.dot(w[q] - m["a"], m["u"])) for q in "ab")
                if abs(cruz(m["u"], w["a"] - m["a"])) < 0.9 * (m["h"] + w["h"]) and min(s[1], m["L"]) - max(s[0], 0) > 0.05:
                    av.error(f"muros {m['id']}", f"runs on top of {w['id']}: they must be one wall")


def unir_nodo(q, M, av) -> None:
    """Cuts every wall end that meets at this point. Each end gets its points in counterclockwise order: left, (centre), right, seen from the end."""
    p = q["p"]
    fin = [dict(m=m, k=k, h=m["h"], d=m["u"] if k == "a" else -m["u"]) for m, k in q["de"]]
    propios = [f["m"] for f in fin]
    pasante = []
    for w in M:
        if all(w is not m for m in propios):
            s, d = float(np.dot(p - w["a"], w["u"])), float(np.dot(p - w["a"], w["n"]))
            if NODO < s < w["L"] - NODO and abs(d) <= w["h"] + NODO:
                pasante.append((abs(d), w["id"], w))
    if pasante:                                             # T: the end goes into the wall it meets
        w = min(pasante)[2]
        for f in fin:
            m, lado = f["m"], 1.0 if np.dot(p + f["d"] - w["a"], w["n"]) - np.dot(p - w["a"], w["n"]) > 0 else -1.0
            if abs(cruz(f["d"], w["u"])) < math.sin(math.radians(20)):
                av.error(f"muros {m['id']}", f"meets {w['id']} at less than 20 degrees")
            cara = w["a"] + w["n"] * lado * (w["h"] - METE)
            pts = [corte_rectas(p + izq(f["d"]) * f["h"] * z, f["d"], cara, w["u"]) for z in (1, -1)]
            pts = [p + izq(f["d"]) * f["h"] * z if x is None else x for x, z in zip(pts, (1, -1))]
            m["punta_" + f["k"]] = pts
            s = sorted(float(np.dot(x - w["a"], w["u"])) for x in pts)
            if s[0] < -1e-6 or s[1] > w["L"] + 1e-6:
                av.error(f"muros {m['id']}", f"meets {w['id']} too close to its end: join it at the corner point instead")
            w["llegan"].append((s[0], s[1], m["id"]))
        return
    if len(fin) == 1:                                       # the classic slot: a wall drawn a few centimetres short
        f = fin[0]
        for w in M:
            if w is not f["m"]:
                falta = al_segmento(p, w["a"], w["b"]) - w["h"]
                if falta < 0.15:
                    av.error(f"muros {f['m']['id']}", f"ends {max(0, falta) * 100:.0f} cm away from {w['id']} without joining it: take its end to the axis of {w['id']}")
                elif falta < 0.35:
                    av.aviso(f"muros {f['m']['id']}", f"ends {falta * 100:.0f} cm away from {w['id']}: is that slot in the plan?")
    cadenas(p, fin, av)
    q["fin"] = fin
    for f in fin:
        f["m"]["punta_" + f["k"]] = f["pts"]


def cadenas(p, fin, av=None) -> None:
    """Corner points of the wall ends that meet at p, mitred or bevelled, whatever their angles and thicknesses."""
    for f in fin:
        f["ang"], f["izq"], f["der"], f["centro"] = math.atan2(f["d"][1], f["d"][0]), [p + izq(f["d"]) * f["h"]], [p - izq(f["d"]) * f["h"]], len(fin) > 2
    fin = sorted(fin, key=lambda f: f["ang"])
    for i, f in enumerate(fin if len(fin) > 1 else []):
        g = fin[(i + 1) % len(fin)]
        abre = (g["ang"] - f["ang"]) % (2 * math.pi)
        if av is not None and abre < math.radians(20):
            av.error(f"muros {f['m']['id']}", f"meets {g['m']['id']} at less than 20 degrees")
        pf, pg = p + izq(f["d"]) * f["h"], p - izq(g["d"]) * g["h"]
        x = corte_rectas(pf, f["d"], pg, g["d"]) if abs(cruz(f["d"], g["d"])) > 0.02 else None
        if x is not None and (abre < 2.6 or np.linalg.norm(x - p) < 4 * max(f["h"], g["h"])):
            f["izq"], g["der"] = [x], [x]
        else:                                               # nearly straight, or a spike: bevelled, the first wall keeps the wedge
            f["izq"], g["der"] = [pf, pg] if abre >= math.pi else [pf], [pg]
            f["centro"] = g["centro"] = True
    for f in fin:
        f["pts"] = f["izq"] + ([p] if f["centro"] else []) + f["der"]


def esquinas_altas(nodos) -> None:
    """Where a low wall meets taller ones, the tall ones join among themselves above it. Otherwise their corner would be left notched."""
    for q in nodos:
        fin = q.get("fin", [])
        z = [alto_muro(f["m"], q["p"], f["m"]["techos"][0 if f["k"] == "a" else -1]) for f in fin]
        altos = [f for f, v in zip(fin, z) if v > max(z) - 0.05]
        if len(altos) == len(fin):
            continue
        desde, copia = min(v for v in z if v <= max(z) - 0.05), [dict(f) for f in altos]
        cadenas(q["p"], copia)
        for f in copia:
            m = f["m"]
            if len(copia) == 1:                             # one tall wall: it covers the whole corner
                corre = f["d"] * min(float(np.dot(x - q["p"], f["d"])) for x in f["pts"] + m["punta_" + f["k"]])
                f["pts"] = [x + corre for x in f["pts"]]
            m["alta_" + f["k"]] = (desde, f["pts"])
            lejos = max(float(np.dot(x - q["p"], f["d"])) for x in f["pts"])
            if f["k"] == "a":
                m["s0"] = max(m["s0"], lejos)
            else:
                m["s1"] = min(m["s1"], m["L"] - lejos)


def alto_muro(m, p, techo) -> float:
    """Top of the wall at point p. techo = roof above this stretch when the wall follows it."""
    if techo is not None:
        return bajo_techo(techo, p) + 0.005
    s = float(np.dot(np.asarray(p) - m["a"], m["u"])) / m["L"]
    return m["alto"][0] + (m["alto"][1] - m["alto"][0]) * s


def resolver_altos(M, T, A, av) -> None:
    for m in M:
        alto = m["datos"].get("alto", "techo")
        m["cambios"] = []
        if alto == "techo":
            m["alto"] = None
            cortes = []
            for t in T:                                     # where the roof above changes (a ridge, two roofs side by side)
                for a, b in [v for pol in (t["pol"], t["todo"]) for v in zip(pol, np.roll(pol, -1, axis=0))]:
                    if abs(cruz(m["u"], b - a)) > 1e-6:
                        x = corte_rectas(m["a"], m["u"], a, b - a)
                        if al_segmento(x, a, b) < 0.05:     # a ridge drawn a few millimetres short still counts
                            cortes.append(float(np.dot(x - m["a"], m["u"])))
            def en(s):
                p = m["a"] + m["u"] * s
                return techo_en(T, p) or techo_en(T, p, "pol")
            m["cambios"] = [s for s in sorted({round(c, 4) for c in cortes}) if m["s0"] + 0.01 < s < m["s1"] - 0.01 and not mismo_plano(en(s - NODO - 0.005), en(s + NODO + 0.005))]
            tramos = [0.0, *m["cambios"], m["L"]]
            m["techos"] = [en(0.5 * (a + b)) for a, b in zip(tramos, tramos[1:])]
            if any(t is None for t in m["techos"]):
                vecinos = [q["cielo"] for q in A if es_num(q["cielo"]) and any(muro_en_lado(m, a, b) for a, b in zip(q["pol"], np.roll(q["pol"], -1, axis=0)))]
                if vecinos:
                    m["alto"], m["cambios"], m["techos"] = [max(vecinos) + 0.05] * 2, [], [None]
                else:
                    av.error(f"muros {m['id']}", "has no \"alto\" and there is no roof over all of it: give it a height")
                    m["alto"], m["cambios"], m["techos"] = [2.6, 2.6], [], [None]
            for s in np.arange(0.05, m["L"], 0.05) if m["alto"] is None else []:
                p, t = m["a"] + m["u"] * s, techo_de_tramo(m, s)
                otro = techo_en(T, p)
                if otro is not None and not mismo_plano(otro, t) and not any(esta_en(w, p) or (al_borde(w["pol"], p) < 0.06 and any(al_borde(v, p) < 0.06 or dentro(v, p) for v in w["sobre"])) for w in T if mismo_plano(w, t)):
                    av.error(f"muros {m['id']}", f"the roof above it changes near ({p[0]:.2f}, {p[1]:.2f}) and the outlines of {t['id']} and {otro['id']} do not line up there")
                    break
        else:
            if es_num(alto):
                alto = [alto, alto]
            if not (isinstance(alto, list) and len(alto) == 2 and all(es_num(v) and v > 0 for v in alto)):
                av.error(f"muros {m['id']}", "\"alto\" must be a height, two heights [at a, at b], or \"techo\"")
                alto = [2.6, 2.6]
            m["alto"], m["techos"] = alto, [None]
            for p in m["punta_a"] + m["punta_b"]:
                t = techo_en(T, p, "pol")
                if t and alto_muro(m, p, None) > bajo_techo(t, p) + 0.01:
                    av.error(f"muros {m['id']}", f"goes {alto_muro(m, p, None) - bajo_techo(t, p):.2f} m through roof {t['id']}: remove \"alto\" and it will end exactly under it")
                    break


def techo_de_tramo(m, s):
    return m["techos"][sum(c <= s for c in m["cambios"])]


# ================================================================== openings
def girar(p, ang) -> np.ndarray:
    c, s = math.cos(ang), math.sin(ang)
    return np.array([p[0] * c - p[1] * s, p[0] * s + p[1] * c])


def resolver_aberturas(pl, M, av) -> list:
    """Each opening in the frame of its wall: x along the wall from the centre of the opening, y to the left of a-b, z up."""
    muros, V = {m["id"]: m for m in M}, []
    for d in pl["aberturas"]:
        donde = f"aberturas {d['codigo']}"
        m, tipo = muros.get(d["muro"]), tipo_de(d["tipo"], TIPOS)
        if m is None:
            av.error(donde, f"there is no wall \"{d['muro']}\"")
        if tipo is None:
            av.error(donde, f"type \"{d['tipo']}\" does not exist: use {', '.join(TIPOS)}")
        if m is None or tipo is None:
            continue
        w, s0, s1, z0 = d["ancho"], d["centro"] - d["ancho"] / 2, d["centro"] + d["ancho"] / 2, d.get("antepecho", 0.0)
        o = dict(id=d["codigo"], datos=d, m=m, tipo=tipo, w=w, s0=s0, s1=s1, z0=z0, z1=z0 + d["alto"], c=m["a"] + m["u"] * d["centro"], hoja_pol=[], barre=[])
        if w < 0.2 or d["alto"] < 0.1 or z0 < 0:
            av.error(donde, f"width {w}, height {d['alto']}, sill {z0}: not a usable size in metres")
            continue
        if s0 < -1e-6 or s1 > m["L"] + 1e-6:
            av.error(donde, f"goes past the end of wall {m['id']}: the wall is {m['L']:.2f} m long and the opening runs from {s0:.2f} to {s1:.2f} m")
            continue
        if s0 < m["s0"] - 1e-4 or s1 > m["s1"] + 1e-4:
            av.error(donde, f"runs into the corner of wall {m['id']}: it goes from {s0:.2f} to {s1:.2f} m and the free stretch is {m['s0']:.2f} to {m['s1']:.2f} m")
            continue
        for a, b, quien in m["llegan"]:
            if min(b, s1) - max(a, s0) > 0.005:
                av.error(donde, f"wall {quien} ends on top of it (at {(a + b) / 2:.2f} m of {m['id']})")
        for v in V:
            if v["m"] is m and min(v["s1"], s1) - max(v["s0"], s0) > 1e-4 and min(v["z1"], o["z1"]) - max(v["z0"], z0) > 1e-4:
                av.error(donde, f"overlaps {v['id']} on wall {m['id']}: {s0:.2f} to {s1:.2f} m against {v['s0']:.2f} to {v['s1']:.2f} m")
        if tipo == "puerta":
            hoja_puerta(o, d, donde, av)
        elif tipo == "corrediza":
            hoja_corrediza(o, d, donde, av)
        else:
            o["libre"], o["paso"] = (-w / 2, w / 2), tipo == "vano"
            if d.get("abierta") and tipo != "vano":
                av.aviso(donde, "\"abierta\" only works on puerta and corrediza: built closed")
        V.append(o)
    return V


def opcion(d, clave, defecto, validos, donde, av):
    v = d.get(clave, defecto)
    if v not in validos:
        av.error(donde, f"\"{clave}\" must be one of {', '.join(validos)}")
        return defecto
    return v


def hoja_puerta(o, d, donde, av) -> None:
    ab = d.get("abierta", False)
    ang = 90.0 if ab is True else 0.0 if ab is False else ab
    if not es_num(ang) or not 0 <= ang <= 175:
        av.error(donde, "\"abierta\" of a door is true, false or an angle from 0 to 175 degrees")
        ang = 0.0
    sg = -1 if opcion(d, "bisagra", "a", ("a", "b"), donde, av) == "a" else 1
    s = 1 if opcion(d, "abre_hacia", "izquierda", ("izquierda", "derecha"), donde, av) == "izquierda" else -1
    L = o["w"] - 2 * JAMBA
    piv = np.array([sg * (o["w"] / 2 - JAMBA), s * o["m"]["h"]])
    def hoja(a):
        giro = -s * sg * math.radians(a)
        return np.array([piv + girar(q, giro) for q in ((0, 0), (-sg * L, 0), (-sg * L, -s * HOJA), (0, -s * HOJA))])
    o.update(angulo=ang, giro=-s * sg * math.radians(ang), pivote=piv, sg=sg, s=s, largo=L, libre=(-L / 2, L / 2), paso=ang > 0)
    if ang > 0:
        o["hoja_pol"] = [hoja(ang)]
    o["barre"] = [np.array([piv] + [hoja(a)[1] for a in np.linspace(0, max(90.0, ang), 11)])]


def hoja_corrediza(o, d, donde, av) -> None:
    ab, n = d.get("abierta", False), int(d.get("hojas", 2))
    p = 1.0 if ab is True else 0.0 if ab is False else ab
    if not es_num(p) or not 0 <= p <= 1:
        av.error(donde, "\"abierta\" of a sliding door is true, false or a part from 0 to 1")
        p = 0.0
    if not 1 <= n <= 6:
        av.error(donde, "\"hojas\" must be 1 to 6")
        n = 2
    lado = -1 if opcion(d, "corre_hacia", "a", ("a", "b"), donde, av) == "a" else 1
    o.update(n=n, lado=lado, parte=p, paso=p > 0)
    if n == 1:                                              # one leaf that slides over the face of the wall
        s = 1 if opcion(d, "abre_hacia", "izquierda", ("izquierda", "derecha"), donde, av) == "izquierda" else -1
        y, x = s * (o["m"]["h"] + 0.010 + HOJA / 2), lado * p * (o["w"] + 0.02)
        o.update(hojas=[(x - o["w"] / 2 - 0.03, x + o["w"] / 2 + 0.03, y)])
        o["hoja_pol"] = [rectangulo(np.array([x, y]), np.array([1.0, 0.0]), o["w"] + 0.06, HOJA)]
        L = o["w"] / 2 - JAMBA
        q = p or 1.0
        o["libre"] = (-L, -L + 2 * L * q) if lado > 0 else (L - 2 * L * q, L)
        return
    W = o["w"] - 2 * PERFIL
    ancho = (W + (n - 1) * PERFIL) / n
    if ancho < 0.25:
        av.error(donde, f"{n} leaves of {ancho:.2f} m are too narrow")
    H = []
    for i in range(n):                                      # leaf 0 is parked; the others slide over it
        x1 = W / 2 - i * (ancho - PERFIL) * (1 - p)
        H.append((lado * x1 - (ancho if lado > 0 else 0), lado * x1 + (0 if lado > 0 else ancho), (i - (n - 1) / 2) * (HOJA + 0.005)))
    borde = min(h[0] for h in H) if lado > 0 else max(h[1] for h in H)
    o.update(hojas=H, libre=(-W / 2, borde) if lado > 0 else (borde, W / 2))
    if p == 0:
        o["libre"] = (-W / 2, W / 2)


def mundo(o, p) -> np.ndarray:
    return o["c"] + o["m"]["u"] * p[0] + o["m"]["n"] * p[1]


def revisar_altos(V, av) -> None:
    for o in V:
        m = o["m"]
        tope = min(alto_muro(m, m["a"] + m["u"] * s + m["n"] * h, techo_de_tramo(m, s)) for s in (o["s0"], o["s1"]) for h in (-m["h"], m["h"]))
        if o["z1"] > tope + 1e-3:
            av.error(f"aberturas {o['id']}", f"its top is at {o['z1']:.2f} m and wall {m['id']} is only {tope:.2f} m high there")


def piezas_muro(m, V) -> list:
    """Solid pieces of one wall: (name, polygon, bottom, [top at each corner]). Nothing is subtracted."""
    mias = sorted((o for o in V if o["m"] is m), key=lambda o: (o["z0"], o["s0"]))
    est = sorted({round(s, 5) for o in mias for s in (o["s0"], o["s1"])} | set(m["cambios"]))
    izq_de, der_de = (lambda s: m["a"] + m["u"] * s + m["n"] * m["h"]), (lambda s: m["a"] + m["u"] * s - m["n"] * m["h"])
    R, cuenta = [], 0
    for A, B in zip([None, *est], [*est, None]):
        pol = limpio((m["punta_a"] if A is None else [izq_de(A), der_de(A)]) + (m["punta_b"] if B is None else [der_de(B), izq_de(B)]))
        if len(pol) < 3 or abs(area(pol)) < 1e-6:
            continue
        medio = 0.5 * ((m["s0"] if A is None else A) + (m["s1"] if B is None else B))
        techo, z, que = techo_de_tramo(m, medio), m["base"], "pleno"
        for o in [o for o in mias if o["s0"] - 1e-4 < medio < o["s1"] + 1e-4]:
            hasta = o["z0"] if o["z0"] > BAJO_PISO else -BAJO_PISO
            if hasta - z > 0.004:
                R.append((f"{'antepecho' if que == 'pleno' else 'entre'} {o['id']}", pol, z, [hasta] * len(pol)))
            z, que = o["z1"], f"dintel {o['id']}"
        arriba = [alto_muro(m, p, techo) for p in pol]
        if min(arriba) - z > 0.004:
            cuenta += que == "pleno"
            nombre = f"pleno {cuenta}" if que == "pleno" else que
            alta = [m[k] for k, borde in (("alta_a", A), ("alta_b", B)) if borde is None and k in m]
            if alta and min(v[0] for v in alta) > z + 0.05:
                corte = min(v[0] for v in alta)
                R.append((nombre, pol, z, [corte] * len(pol)))
                pol = limpio((m["alta_a"][1] if A is None and "alta_a" in m else m["punta_a"] if A is None else [izq_de(A), der_de(A)])
                             + (m["alta_b"][1] if B is None and "alta_b" in m else m["punta_b"] if B is None else [der_de(B), izq_de(B)]))
                nombre, z, arriba = nombre + " alto", corte, [alto_muro(m, p, techo) for p in pol]
            R.append((nombre, pol, z, arriba))
    return R


# ================================================================== rooms
def resolver_ambientes(pl, av) -> list:
    A = []
    for d in pl["ambientes"]:
        pol, donde = np.array(limpio(d["poligono"])), f"ambientes {d['nombre']}"
        if se_cruza(pol) or abs(area(pol)) < 0.3:
            av.error(donde, "its polygon crosses itself or has no area")
            continue
        cielo = d.get("cielo", "techo")
        if cielo != "techo" and not (es_num(cielo) and cielo > 1.5):
            av.error(donde, "\"cielo\" must be a height in metres or \"techo\"")
            cielo = "techo"
        A.append(dict(id=d["nombre"], datos=d, pol=pol if area(pol) > 0 else pol[::-1], cielo=cielo, abierto=d.get("abierto", False)))
    for i, a in enumerate(A):
        for b in A[i + 1:]:
            if pisan(a["pol"], b["pol"]) > 0.03:
                av.error(f"ambientes {a['id']}", f"overlaps {b['id']}")
    return A


def bordes(A, M, V, av) -> list:
    """Walks the outline of every room: the wall on each edge, stretches without wall, and at least one way in. Returns the open passages."""
    pasos = []
    for q in A:
        n, donde, abierto = len(q["pol"]), f"ambientes {q['id']}", False
        q["afuera"] = []
        for i in range(n):
            a, b = q["pol"][i], q["pol"][(i + 1) % n]
            L = float(np.linalg.norm(b - a))
            enc = [m for m in M if muro_en_lado(m, a, b)]
            q["afuera"].append(max((m["h"] for m in enc), default=-0.01) + 0.01)
            libre, vecino, k = [], [], max(2, int(L / 0.05))
            for j in range(k):
                p = a + (b - a) * (j + 0.5) / k
                if not any(al_segmento(p, m["a"], m["b"]) < 0.03 for m in enc):
                    libre.append(j)
                    vecino.append(next((w for w in A if w is not q and al_borde(w["pol"], p) < 0.03), None))
            if len(libre) * L / k < 0.06:
                continue
            p0, p1 = a + (b - a) * libre[0] / k, a + (b - a) * (libre[-1] + 1) / k
            if any(v is not None for v in vecino):
                abierto = True
                v = next(v for v in vecino if v is not None)
                if not q["abierto"] and not any(np.linalg.norm(c - (p0 + p1) / 2) < 0.05 for _, c, _ in pasos):
                    pasos.append((f"Paso {q['id']} / {v['id']}", (p0 + p1) / 2, float(np.linalg.norm(p1 - p0)) / 2))
            elif not q["abierto"]:
                av.error(donde, f"side ({p0[0]:.2f}, {p0[1]:.2f}) to ({p1[0]:.2f}, {p1[1]:.2f}) has no wall on it: {len(libre) * L / k:.2f} m open. "
                                "Room polygons run along the wall axes; use \"abierto\": true for a gallery")
        puertas = [o for o in V if o["z0"] <= 0.05 and o["tipo"] in ("puerta", "corrediza", "vano") and al_borde(q["pol"], o["c"]) < 0.05]
        if not q["abierto"] and not puertas and not abierto:
            av.error(donde, "no door leads into it")
    return pasos


def revisar_cielos(A, M, T, av) -> None:
    for q in A:
        donde, paso = f"ambientes {q['id']}", 0.25
        if es_num(q["cielo"]):
            dentro_de = [p for p in puntos_interiores(q["pol"], paso) if al_borde(q["pol"], p) > 0.15] or [punto_interior(q["pol"])]
            bajos = []                                      # roofs over the room itself, not only over its walls
            for t in T:
                if any(dentro(t["pol"], p) for p in dentro_de):
                    bajos += [(bajo_techo(t, p), p, t) for p in [*dentro_de, *q["pol"]] if dentro(t["pol"], p) or al_borde(t["pol"], p) < NODO]
            if bajos and all(abs(z - q["cielo"]) < 0.03 for z, _, _ in bajos):
                q["cielo"] = "techo"                        # the ceiling is the roof itself: a second slab would touch it
            elif any(z < q["cielo"] + (-0.005 if t["pend"] else 0.03) for z, _, t in bajos):          # a sloped roof may rest on the edge of a flat ceiling
                z, p, t = min(bajos, key=lambda v: v[0])
                av.error(donde, f"its ceiling is at {q['cielo']:.2f} m and roof {t['id']} is at {z:.2f} m near ({p[0]:.2f}, {p[1]:.2f}): lower the ceiling or use \"techo\"")
        if q["cielo"] == "techo":
            malos = [p for p in puntos_interiores(q["pol"], paso) if not any(dentro(t["pol"], p) or al_borde(t["pol"], p) < 0.01 for t in T)]
            if malos:
                av.error(donde, f"open to the sky at ({malos[0][0]:.2f}, {malos[0][1]:.2f}): give it a \"cielo\" height or extend the roof")
        if q["abierto"]:
            continue
        for m in M:
            if m["alto"] is None or not any(muro_en_lado(m, a, b) for a, b in zip(q["pol"], np.roll(q["pol"], -1, axis=0))):
                continue
            for s in (0.0, m["L"]):
                p = m["a"] + m["u"] * s
                t = techo_en(T, p, "pol")
                debe = q["cielo"] if es_num(q["cielo"]) else bajo_techo(t, p) if t else 0
                if alto_muro(m, p, None) < debe - 0.005:
                    comun = sum(any(muro_en_lado(m, a, b) for a, b in zip(w["pol"], np.roll(w["pol"], -1, axis=0))) for w in A if not w["abierto"]) > 1
                    (av.aviso if comun else av.error)(f"muros {m['id']}", f"is {alto_muro(m, p, None):.2f} m high and {q['id']} goes up to {debe:.2f} m: "
                                                     "that leaves an open strip. Remove \"alto\" to close it")
                    break


# ================================================================== furniture
def resolver_muebles(pl, T, av) -> list:
    R = []
    for d in pl["muebles"]:
        donde, tipo = f"muebles {d['id']}", tipo_de(d["tipo"], MUEBLES)
        if tipo is None:
            av.error(donde, f"type \"{d['tipo']}\" does not exist: use {', '.join(MUEBLES)}")
            continue
        if d.get("pieza") and d["pieza"] not in PIEZAS:
            av.error(donde, f"there is no piece \"{d['pieza']}\" in the library: use {', '.join(PIEZAS)}")
            continue
        if d.get("pieza"):
            falta = [a for a in ([PIEZAS[d["pieza"]]["modelo"]["archivo"]] if PIEZAS[d["pieza"]].get("modelo") else USA_MODELOS.get(d["pieza"], []))
                     if not os.path.exists(os.path.join(BIBLIOTECA, "modelos", a))]
            if falta:
                av.aviso(donde, f"\"{d['pieza']}\" needs biblioteca/modelos/{', '.join(falta)}, which is not on this machine: "
                                "it will be a plain block. Free pieces: scripts/fetch_library.py; BlenderKit ones: biblioteca/LICENSES.md")
        med, c = list(d.get("medidas", PIEZAS[d["pieza"]]["medidas"] if d.get("pieza") else MUEBLES[tipo][0])), np.array(d["centro"], float)
        z = d.get("z", 0.0)
        frente = rumbo_a_vector(d.get("frente", 0.0))
        if len(med) == 3 and med[2] == "techo":             # posts: up to the roof above
            t = techo_en(T, c, "pol")
            if t is None:
                av.error(donde, "its height is \"techo\" and there is no roof above it")
                continue
            med[2] = bajo_techo(t, c) - z + 0.01 + t["pend"] * max(med[:2]) / 2
        if not (len(med) == 3 and all(es_num(v) and v > 0 for v in med)):
            av.error(donde, "\"medidas\" must be [width, depth, height] in metres")
            continue
        if d.get("asset") and not os.path.exists(os.path.join(pl["_dir"], d["asset"])):
            av.error(donde, f"asset not found: {d['asset']}")
        eje = -izq(frente)                                  # local +x; local +y is the front
        R.append(dict(id=d["id"], datos=d, tipo=tipo, c=c, frente=frente, eje=eje, med=med, z0=z, z1=z + med[2], pol=rectangulo(c, eje, med[0], med[1])))
    return R


PLANTAS = ("helecho", "hoja grande", "arbusto", "arbol fino", "pampa", "mata de pasto", "agave", "olivo", "othonna", "rooibos", "didelta", "arbusto de ramas", "arbusto grande", "pasto seco", "arbol de copa")


def revisar_muebles(F, M, V, A, av) -> None:
    pisa = lambda f: f["z1"] - f["z0"] <= 0.03              # rugs
    puertas = []
    for o in V:
        if o["z0"] > 0.05 or o["tipo"] not in ("puerta", "corrediza", "vano"):
            continue
        a, b = o["libre"]
        h = o["m"]["h"] + PASO
        puertas.append((o, "the way through", np.array([mundo(o, p) for p in ((a, -h), (b, -h), (b, h), (a, h))])))
        puertas += [(o, "the swing", np.array([mundo(o, p) for p in q])) for q in o["barre"]]
        for q in o["hoja_pol"]:
            hoja = np.array([mundo(o, p) for p in q])
            puertas.append((o, "the open leaf", hoja))
            for m in M:
                if m is not o["m"] and any(penetra(p[1], hoja) > 0.02 and p[2] < o["z1"] and max(p[3]) > 0.05 for p in m["piezas"]):
                    av.error(f"aberturas {o['id']}", f"its open leaf goes into wall {m['id']}: change \"bisagra\", \"abre_hacia\" or the angle")
    for i, f in enumerate(F):
        donde = f"muebles {f['id']}"
        for m in M:
            for nombre, pol, z0, z1 in m["piezas"]:
                if min(f["z1"], max(z1)) - max(f["z0"], z0) > 0.02:
                    k = penetra(f["pol"], pol)
                    if k > 0.005:
                        (av.error if k > 0.02 else av.aviso)(donde, f"goes {k * 100:.0f} cm into wall {m['id']} ({nombre})")
                        break
        abierta = f["datos"].get("pieza") == "cortina" and (f["datos"].get("op") or {}).get("lados") != "cerrada"     # its place is in front of a door or a window
        if pisa(f):
            continue
        dichas = set()
        for o, que, pol in puertas:
            if not (abierta and que == "the way through") and o["id"] not in dichas and f["z0"] < o["z1"] - 0.05 and penetra(f["pol"], pol) > 0.02:
                dichas.add(o["id"])
                av.error(donde, f"blocks {que} of {o['tipo']} {o['id']}")
        for o in V:
            if not abierta and o["tipo"] in ("ventana", "paño fijo") and f["z0"] < o["z1"] and f["z1"] > o["z0"] + 0.10:
                h = o["m"]["h"] + 0.15
                if penetra(f["pol"], np.array([mundo(o, p) for p in ((-o["w"] / 2, -h), (o["w"] / 2, -h), (o["w"] / 2, h), (-o["w"] / 2, h))])) > 0.05:
                    av.aviso(donde, f"covers part of {o['tipo']} {o['id']}")
        for g in F[i + 1:]:
            if pisa(g) or min(f["z1"], g["z1"]) - max(f["z0"], g["z0"]) <= 0.01:
                continue
            k = penetra(f["pol"], g["pol"])
            sillas = {f["tipo"], g["tipo"]} & {"silla"} and {f["tipo"], g["tipo"]} & {"mesa", "escritorio", "isla"}
            matas = all(q["datos"].get("pieza") in PLANTAS for q in (f, g))      # leaves of neighbouring plants mix: a planting bed is not a row of pots
            if k > (0.75 if matas else 0.30 if sillas else 0.02):              # a chair may be tucked under a table
                av.error(donde, f"overlaps {g['id']} by {k * 100:.0f} cm")


# ================================================================== the whole plan
def resolver(pl, av) -> dict:
    """Everything the builder needs, or errors."""
    ext = pl.get("exterior", {})
    terreno = ext.get("terreno")
    zt = terreno.get("z", -0.15) if terreno else None
    if zt is not None and zt > -0.02:
        av.aviso("exterior terreno", f"z = {zt}: the ground would touch the floor of the house, lowered to -0.02")
        zt = -0.02
    M, nodos = resolver_muros(pl, av)
    if av.errores:
        return {}
    T, A = resolver_techos(pl, M, av), resolver_ambientes(pl, av)
    revisar_techos(T, av)
    resolver_altos(M, T, A, av)
    esquinas_altas(nodos)
    V = resolver_aberturas(pl, M, av)
    revisar_altos(V, av)
    for m in M:
        m["base"] = min(0.0, zt or 0.0) - 0.10
        m["piezas"] = piezas_muro(m, V)
    pasos = bordes(A, M, V, av)
    revisar_cielos(A, M, T, av)
    F = resolver_muebles(pl, T, av)
    revisar_muebles(F, M, V, A, av)
    casa = dict(pl=pl, muros=M, techos=T, aberturas=V, ambientes=A, muebles=F, pasos=pasos, zt=zt, ext=ext)
    revisar_exterior(casa, av)
    usados = {n for sec in ESQUEMA for d in pl[sec] for k, v in d.items() if k in ("material", "material2", "material_hoja", "material_cielo", "material_inferior", "piso")
              for n in (v if isinstance(v, list) else [v])}
    usados |= {d["material"] for d in [terreno or {}, *ext.get("pisos", []), *ext.get("escalones", [])] if "material" in d}
    for n in sorted(usados - set(pl.get("materiales", {})) - set(MATERIALES)):
        av.aviso("materiales", f"\"{n}\" is used and not defined: it will be plain grey")
    for n in sorted((usados - set(pl.get("materiales", {}))) & set(MATERIALES)):
        t = MATERIALES[n].get("textura")
        if t and not os.path.isdir(t):
            av.aviso("materiales", f"\"{n}\": its library texture is not downloaded ({os.path.relpath(t, BIBLIOTECA)}), plain colour for now. Run scripts/fetch_library.py")
    for n, d in pl.get("materiales", {}).items():
        if d.get("textura") and not os.path.isdir(os.path.join(pl["_dir"], d["textura"])):
            av.error(f"materiales {n}", f"texture folder not found: {d['textura']}")
    img = pl.get("plano", {}).get("imagen")
    if img:
        if not os.path.exists(os.path.join(pl["_dir"], img)):
            av.error("plano", f"image not found: {img}")
        if not (es_punto(pl["plano"].get("origen")) and es_num(pl["plano"].get("px_m"))):
            av.error("plano", "\"origen\" [x, y] and \"px_m\" are needed with an image")
    return casa


def revisar_exterior(casa, av) -> None:
    """Decks, paths and steps. Two of them on the same level never share a face: the later one goes 4 mm lower."""
    pl, ext, zt = casa["pl"], casa["ext"], casa["zt"]
    puestos = [(q["pol"], 0.0, q["id"]) for q in casa["ambientes"]]
    casa["huecos"] = []
    for i, h in enumerate((ext.get("terreno") or {}).get("huecos", [])):
        if not (isinstance(h, list) and len(h) == 4 and all(map(es_num, h)) and h[0] < h[2] and h[1] < h[3]):
            av.error(f"exterior terreno hueco {i + 1}", "a hole is [x from, y from, x to, y to], in metres")
        else:
            casa["huecos"].append(h)
    casa["pisos"] = []
    for i, d in enumerate(ext.get("pisos", [])):
        nombre = d.get("nombre", f"piso {i + 1}")
        if not (isinstance(d.get("poligono"), list) and len(d["poligono"]) >= 3 and all(map(es_punto, d["poligono"]))):
            av.error(f"exterior {nombre}", "\"poligono\" must be a list of 3 or more points")
            continue
        pol = np.array(limpio(d["poligono"]))
        pol, z = pol if area(pol) > 0 else pol[::-1], d.get("z", (zt or 0.0) + 0.02)
        if zt is not None and z < zt + 0.008:
            av.aviso(f"exterior {nombre}", f"z = {z} is at or under the ground ({zt}): raised to {zt + 0.01:.2f}")
            z = zt + 0.01
        for otro, zo, quien in puestos:
            if abs(z - zo) < 0.003 and pisan(pol, otro) > 0.01:
                z = zo - 0.004
                av.aviso(f"exterior {nombre}", f"overlaps {quien} on the same level: lowered 4 mm")
        puestos.append((pol, z, nombre))
        casa["pisos"].append((nombre, pol, z, d.get("material", "piedra")))
    casa["escalones"] = []
    for i, d in enumerate(ext.get("escalones", [])):
        if not (es_punto(d.get("desde")) and all(es_num(d.get(k)) for k in ("baja_hacia", "ancho", "cantidad"))):
            av.error(f"exterior escalones {i + 1}", "\"desde\" [x, y], \"baja_hacia\", \"ancho\" and \"cantidad\" are needed")
            continue
        z, n, huella = d.get("z", 0.0), int(d["cantidad"]), d.get("huella", 0.32)
        fin = d.get("hasta", zt if zt is not None else z - 0.17 * (n + 1))
        alza = (z - fin) / (n + 1)                          # the last rise lands on the ground
        if not 0.05 <= alza <= 0.21:
            av.aviso(f"exterior escalones {i + 1}", f"{n} step(s) give a rise of {alza * 100:.0f} cm (usual: 15 to 18)")
        baja = rumbo_a_vector(d["baja_hacia"])
        for k in range(1, n + 1):
            c = np.array(d["desde"], float) + baja * huella * (k - 0.5)
            casa["escalones"].append((f"Escalon {i + 1}.{k}", rectangulo(c, -izq(baja), d["ancho"], huella), z - alza * k, fin - 0.02, d.get("material", "piedra")))
    fondo = ext.get("fondo", {})
    for k in ("hdri", "panorama"):
        if fondo.get(k) and not os.path.exists(os.path.join(pl["_dir"], fondo[k])):
            av.error("exterior fondo", f"{k} not found: {fondo[k]}")


# ================================================================== Blender: materials and meshes
def rgb(c) -> tuple:
    """"#RRGGBB" or [r, g, b] from 0 to 1, as on screen, to linear."""
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] if isinstance(c, str) else list(c)[:3]
    return tuple(q / 12.92 if q <= 0.04045 else ((q + 0.055) / 1.055) ** 2.4 for q in v)


def textura(carpeta, claves):
    """First picture in the folder whose name has one of the words (Poly Haven and ambientCG names)."""
    if not os.path.isdir(carpeta):   # a library texture that is not downloaded yet (scripts/fetch_library.py)
        return None
    fs = sorted(f for f in os.listdir(carpeta) if f.lower().endswith((".jpg", ".jpeg", ".png", ".exr", ".tif", ".tiff", ".webp")))
    return next((os.path.join(carpeta, f) for k in claves for f in fs if re.search(rf"(^|[_\-. ]){k}([_\-. ]|\d|$)", f.lower())), None)


def con_nodos(d):
    """Before Blender 5 materials and worlds start without nodes; after it the switch is deprecated."""
    if d.node_tree is None:
        d.use_nodes = True
    return d


class Materiales:
    def __init__(self, pl):
        self.pl, self.hechos = pl, {}

    def __call__(self, nombre):
        if nombre not in self.hechos:
            self.hechos[nombre] = self.crear(nombre, {**MATERIALES.get(nombre, {"color": "#A5A39E"}), **self.pl.get("materiales", {}).get(nombre, {})})
        return self.hechos[nombre]

    def crear(self, nombre, d):
        m, col = con_nodos(bpy.data.materials.new(nombre)), rgb(d["color"])
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        m.diffuse_color, m.roughness = (*col, 0.20 if d.get("vidrio") else 1.0), d.get("rugosidad", 0.6)
        b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
        if d.get("vidrio"):                                 # thin architectural glass: light and shadows go through it
            sal = next(n for n in N if n.type == "OUTPUT_MATERIAL")
            N.remove(b)
            t, g, x, f = (N.new(k) for k in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfAnisotropic", "ShaderNodeMixShader", "ShaderNodeFresnel"))
            t.inputs["Color"].default_value = (*(0.85 + 0.15 * c for c in col), 1)
            g.inputs["Roughness"].default_value, f.inputs["IOR"].default_value = 0.0, 1.35
            for a, z in ((f.outputs[0], x.inputs[0]), (t.outputs[0], x.inputs[1]), (g.outputs[0], x.inputs[2]), (x.outputs[0], sal.inputs["Surface"])):
                L.new(a, z)
            u, r, y = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath")      # a pane has two faces and only the outer one
            r.operation, y.operation, r.inputs[0].default_value = "SUBTRACT", "MULTIPLY", 1.0               # reflects: with both, glass seen sideways turns black
            for a, z in ((u.outputs["Backfacing"], r.inputs[1]), (f.outputs[0], y.inputs[0]), (r.outputs[0], y.inputs[1]), (y.outputs[0], x.inputs[0])):
                L.new(a, z)
            m["vidrio"] = True
            return m
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = d.get("rugosidad", 0.6), d.get("metal", 0.0)
        if d.get("emite"):
            b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*col, 1), d["emite"]
        if d.get("textura"):
            self.con_textura(m, b, os.path.join(self.pl["_dir"], d["textura"]), d.get("medida", 1.0), (col, d["tenir"]) if d.get("tenir") else None)
        if d.get("grano"):
            self.con_grano(m, b, d["grano"])
        return m

    def con_grano(self, m, b, cual):
        """What a flat colour lacks, without a picture: marmol (veins), revoque (fine grain), pasto, agua, juntas (60 x 60 tiles), hoja (light goes through a leaf)."""
        N, L = m.node_tree.nodes, m.node_tree.links
        def ruido(escala, detalle=6.0, torsion=0.0):
            g, r = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeTexNoise")
            L.new(g.outputs["Position"], r.inputs["Vector"])
            r.inputs["Scale"].default_value, r.inputs["Detail"].default_value, r.inputs["Distortion"].default_value = escala, detalle, torsion
            return r.outputs[0]
        def relieve(h, fuerza, dist):
            k = N.new("ShaderNodeBump")
            k.inputs["Strength"].default_value, k.inputs["Distance"].default_value = fuerza, dist
            L.new(h, k.inputs["Height"])
            L.new(k.outputs[0], b.inputs["Normal"])
        def rampa(h, tonos):                                # (position, factor of the material's own colour)
            q, base = N.new("ShaderNodeValToRGB"), b.inputs["Base Color"].default_value[:3]
            L.new(h, q.inputs[0])
            while len(q.color_ramp.elements) < len(tonos):
                q.color_ramp.elements.new(0.5)
            for e, (p, f) in zip(q.color_ramp.elements, tonos):
                e.position, e.color = p, (*(min(1.0, c * f) for c in base), 1)
            L.new(q.outputs[0], b.inputs["Base Color"])
        if cual == "marmol":
            rampa(ruido(1.3, 9, 1.6), [(0.44, 1.0), (0.485, 0.88), (0.50, 0.51), (0.515, 0.89), (0.56, 1.0)])
        elif cual == "revoque":
            relieve(ruido(140), 0.35, 0.003)
        elif cual == "pasto":
            rampa(ruido(9, 12), [(0.30, 0.55), (0.52, 1.1), (0.72, 1.75)])
            relieve(ruido(160, 8), 1.0, 0.03)
        elif cual == "agua":
            relieve(ruido(2.2, 3), 0.25, 0.03)
        elif cual == "hoja" and b.inputs.get("Subsurface Weight"):
            b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Radius"].default_value, b.inputs["Subsurface Scale"].default_value = 0.18, (0.02, 0.03, 0.008), 0.5
        elif cual == "juntas":
            g, t, x = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeTexBrick"), N.new("ShaderNodeMix")
            L.new(g.outputs["Position"], t.inputs["Vector"])
            t.offset, x.data_type = 0, "RGBA"
            for k, v in (("Scale", 1), ("Brick Width", 0.6), ("Row Height", 0.6), ("Mortar Size", 0.0015)):
                t.inputs[k].default_value = v
            antes = b.inputs["Base Color"].links
            if antes:
                L.new(antes[0].from_socket, x.inputs[6])
            else:
                x.inputs[6].default_value = b.inputs["Base Color"].default_value
            x.inputs[7].default_value = (*(c * 0.45 for c in b.inputs["Base Color"].default_value[:3]), 1)
            L.new(t.outputs["Fac"], x.inputs[0])
            L.new(x.outputs[2], b.inputs["Base Color"])

    def con_textura(self, m, b, carpeta, medida, tinte=None):
        """tinte = (linear colour, contrast): the picture gives only its grain, the colour is the one asked for."""
        N, L = m.node_tree.nodes, m.node_tree.links
        uv, mp = N.new("ShaderNodeUVMap"), N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / medida, 1 / medida, 1)          # UVs are in metres
        L.new(uv.outputs[0], mp.inputs[0])
        def imagen(claves, datos):
            r = textura(carpeta, claves)
            if r is None:
                return None
            n = N.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(r, check_existing=True)
            if datos:
                n.image.colorspace_settings.name = "Non-Color"
            L.new(mp.outputs[0], n.inputs[0])
            return n
        c = imagen(("diff", "diffuse", "color", "albedo", "basecolor", "col"), False)
        if c is None:
            print(f"WARNING  materiales {m.name}: no colour picture in {carpeta}, plain colour used", flush=True)
            return
        if tinte:
            px = np.empty(len(c.image.pixels), np.float32)
            c.image.pixels.foreach_get(px)
            px = px.reshape(-1, c.image.channels)[::7, :3]
            media = float((np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)).mean())
            g, q, e, x = N.new("ShaderNodeRGBToBW"), N.new("ShaderNodeMath"), N.new("ShaderNodeMath"), N.new("ShaderNodeVectorMath")
            q.operation, e.operation, x.operation = "DIVIDE", "POWER", "SCALE"
            q.inputs[1].default_value, e.inputs[1].default_value, x.inputs[0].default_value = max(media, 1e-3), float(tinte[1]), tinte[0]
            L.new(c.outputs[0], g.inputs[0])
            L.new(g.outputs[0], q.inputs[0])
            L.new(q.outputs[0], e.inputs[0])
            L.new(e.outputs[0], x.inputs["Scale"])
            L.new(x.outputs[0], b.inputs["Base Color"])
        else:
            L.new(c.outputs[0], b.inputs["Base Color"])
        r, n = imagen(("rough", "roughness"), True), imagen(("nor_gl", "normalgl", "nor", "normal"), True)
        if r:
            L.new(r.outputs[0], b.inputs["Roughness"])
        if n:
            k = N.new("ShaderNodeNormalMap")
            L.new(n.outputs[0], k.inputs["Color"])
            L.new(k.outputs[0], b.inputs["Normal"])


def coleccion(nombre):
    c = bpy.data.collections.get(nombre)
    if c is None:
        c = bpy.data.collections.new(nombre)
        bpy.context.scene.collection.children.link(c)
    return c


def objeto(nombre, V, F, mats, indices, col, M=None, suaves=None, **props):
    """Mesh object with UVs in metres. Custom properties tell gancho_modelo.py what it is: clase, suelo, movil."""
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(map(float, v)) for v in V], [], F)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", indices)
    uv, co = me.uv_layers.new(name="UVMap").data, np.array(V, float)
    for p in me.polygons:
        n = p.normal
        if abs(n.z) > 0.7:
            e, f = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
        else:
            e, f = np.array([-n.y, n.x, 0]) / math.hypot(n.x, n.y), np.array([0, 0, 1.0])
        for i, v in zip(p.loop_indices, p.vertices):
            uv[i].uv = (co[v] @ e, co[v] @ f)
    if suaves is not None and any(suaves):
        me.polygons.foreach_set("use_smooth", suaves)
        me.set_sharp_from_angle(angle=math.radians(35))
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    if M is not None:
        ob.matrix_world = M
    for k, v in props.items():
        ob[k] = v
    coleccion(col).objects.link(ob)
    return ob


def prisma(nombre, pol, z0, z1, mats, col, de_lado=None, abajo=0, **props):
    """Vertical solid over a counterclockwise polygon. z0 and z1: one height, or one per corner."""
    n = len(pol)
    z0, z1 = (z if isinstance(z, (list, tuple)) else [z] * n for z in (z0, z1))
    V = [(*p, z) for p, z in zip(pol, z0)] + [(*p, z) for p, z in zip(pol, z1)]
    F = [list(range(n))[::-1], list(range(n, 2 * n))] + [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]
    return objeto(nombre, V, F, mats, [abajo, 0] + (de_lado or [0] * n), col, **props)


class Cuerpo:
    """Several boxes and cylinders in one object. Edges are slightly rounded so they catch the light."""
    def __init__(self, mat):
        self.mat, self.V, self.F, self.I, self.S, self.nombres = mat, [], [], [], [], []

    def _sumar(self, bm, mat, suave):
        if mat not in self.nombres:
            self.nombres.append(mat)
        base = len(self.V)
        bm.verts.index_update()
        self.V += [tuple(v.co) for v in bm.verts]
        for f in bm.faces:
            self.F.append([v.index + base for v in f.verts])
            self.I.append(self.nombres.index(mat))
            self.S.append(suave)
        bm.free()

    def caja(self, x0, x1, y0, y1, z0, z1, mat, r=0.003, seg=1, suave=False):
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = ((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0))
        r = min(r, 0.45 * min(x1 - x0, y1 - y0, z1 - z0))
        if r > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, affect="EDGES", profile=0.5)
        self._sumar(bm, mat, suave)

    def blando(self, x0, x1, y0, y1, z0, z1, mat, r=0.05):
        self.caja(x0, x1, y0, y1, z0, z1, mat, r, 4, True)

    def cilindro(self, cx, cy, rx, ry, z0, z1, mat, base=1.0, r=0.003, eje="z", lados=32):
        """base = size of the lower end against the upper one. eje "y": lies along y, between z0 and z1 as y values."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=lados, radius1=base, radius2=1.0, depth=1.0)
        for v in bm.verts:
            x, y, z = v.co.x * rx, v.co.y * ry, (z0 + z1) / 2 + v.co.z * (z1 - z0)
            v.co = (cx + x, cy + y, z) if eje == "z" else (cx + x, z, cy - y)
        tapas = [e for f in bm.faces if len(f.verts) > 4 for e in f.edges]
        r = min(r, 0.4 * abs(z1 - z0), 0.4 * min(rx, ry) * min(base, 1.0))
        if r > 0:
            bmesh.ops.bevel(bm, geom=tapas, offset=r, segments=2, affect="EDGES", profile=0.5)
        self._sumar(bm, mat, True)

    def objeto(self, nombre, col, M=None, **props):
        return objeto(nombre, self.V, self.F, [self.mat(n) for n in self.nombres], self.I, col, M, self.S, **props) if self.F else None


def marco_local(c, eje, z=0.0):
    """Local x along eje, y to its left, origin at (c, z)."""
    return Matrix(((eje[0], -eje[1], 0, c[0]), (eje[1], eje[0], 0, c[1]), (0, 0, 1, z), (0, 0, 0, 1)))


# ================================================================== Blender: openings
def bastidor(c, g, x0, x1, z0, z1, y, mat, perfil=PERFIL, esp=HOJA) -> None:
    """Glazed leaf: four profiles in c, the pane in g, 1 cm inside the profiles."""
    x0, x1, h = min(x0, x1), max(x0, x1), esp / 2
    c.caja(x0, x0 + perfil, y - h, y + h, z0, z1, mat)
    c.caja(x1 - perfil, x1, y - h, y + h, z0, z1, mat)
    c.caja(x0 + perfil - METE, x1 - perfil + METE, y - h + 0.001, y + h - 0.001, z0, z0 + perfil, mat)
    c.caja(x0 + perfil - METE, x1 - perfil + METE, y - h + 0.001, y + h - 0.001, z1 - perfil, z1, mat)
    g.caja(x0 + perfil - 0.01, x1 - perfil + 0.01, y - 0.004, y + 0.004, z0 + perfil - 0.01, z1 - perfil + 0.01, "vidrio", r=0)


def construir_abertura(o, mat) -> None:
    if o["tipo"] == "vano":
        return
    d, m, w, z0, z1, h = o["datos"], o["m"], o["w"] / 2, o["z0"], o["z1"], o["m"]["h"]
    mm = d.get("material", "carpinteria")
    mh = d.get("material_hoja", "hoja" if o["tipo"] == "puerta" else mm)
    M, c, g = marco_local(o["c"], m["u"]), Cuerpo(mat), Cuerpo(mat)
    cajon = o["tipo"] == "puerta" or (o["tipo"] == "corrediza" and o["n"] == 1)
    if cajon:                                               # door lining: as deep as the wall, 6 mm proud on both faces
        jm, f, zb = JAMBA, h + 0.006, z0 - METE
        c.caja(-w - METE, w + METE, -f, f, z1 - jm, z1 + METE, mm)
    else:
        jm, f, zb = PERFIL, max(0.035, (o["n"] * (HOJA + 0.005) + 0.02) / 2) if o["tipo"] == "corrediza" else 0.035, z0 - METE
        alto_abajo = 0.02 if o["tipo"] == "corrediza" and z0 <= BAJO_PISO else jm
        c.caja(-w - METE, w + METE, -f, f, z1 - jm, z1 + METE, mm)
        c.caja(-w - METE, w + METE, -f, f, zb, z0 + alto_abajo, mm)
    for s in (-1, 1):
        c.caja(s * (w + METE), s * (w - jm), -f + 0.001, f - 0.001, zb, z1, mm)
    if o["tipo"] in ("ventana", "paño fijo"):
        n = max(1, int(d.get("hojas", 1 if o["tipo"] == "paño fijo" or o["w"] <= 0.8 else 2)))
        xs = np.linspace(-w + jm, w - jm, n + 1)
        for x in xs[1:-1]:
            c.caja(x - 0.03, x + 0.03, -f + 0.002, f - 0.002, z0 + jm - METE, z1 - jm + METE, mm)
        g.caja(-w + jm - 0.01, w - jm + 0.01, -0.004, 0.004, z0 + jm - 0.01, z1 - jm + 0.01, "vidrio", r=0)
    elif o["tipo"] == "corrediza" and o["n"] > 1:
        for x0, x1, y in o["hojas"]:
            if d.get("hoja") == "llena":
                c.caja(x0 - 0.002, x1 + 0.002, y - HOJA / 2, y + HOJA / 2, z0 + 0.01, z1 - jm + 0.005, mh)
            else:
                bastidor(c, g, x0 - 0.002, x1 + 0.002, z0 + 0.01, z1 - jm + 0.005, y, mh)
    c.objeto(f"Marco {o['id']}", "Aberturas", M, clase="marco", abertura=o["id"])
    g.objeto(f"Vidrio {o['id']}", "Aberturas", M, clase="vidrio", abertura=o["id"])
    if not cajon:
        return
    c, g = Cuerpo(mat), Cuerpo(mat)
    if o["tipo"] == "corrediza":
        (x0, x1, y), = o["hojas"]
        zs, extremos, ys = (z0 + 0.005, z1 + 0.03), (x0, x1), (y - HOJA / 2, y + HOJA / 2)
        tirador = x0 + 0.08 if o["lado"] > 0 else x1 - 0.08
        s = math.copysign(1, y)
        caras = [(ys[1], 1)] if s > 0 else [(ys[0], -1)]
    else:                                                   # leaf in its own frame: hinge at the origin
        sg, s, L, cerrada = o["sg"], o["s"], o["largo"], o["angulo"] == 0
        M = M @ Matrix.Translation((*o["pivote"], 0)) @ Matrix.Rotation(o["giro"], 4, "Z")
        x = (sg * 0.002, -sg * (L + 0.002)) if cerrada else (0.0, -sg * (L - 0.004))
        extremos, ys = (min(x), max(x)), (min(0, -s * HOJA), max(0, -s * HOJA))
        zs = (z0 - METE, z1 - JAMBA + 0.002) if cerrada else (z0 + 0.004, z1 - JAMBA - 0.004)
        tirador, caras = -sg * (L - 0.07), [(ys[0], -1), (ys[1], 1)]
    if d.get("hoja") == "vidrio":
        bastidor(c, g, *extremos, *zs, sum(ys) / 2, mh, 0.09)
    else:
        c.caja(*extremos, *ys, *zs, mh)
    for y, q in caras:
        c.caja(tirador - 0.012, tirador + 0.012, y - q * 0.002, y + q * 0.045, z0 + 0.99, z0 + 1.01, "metal")
        c.caja(tirador - 0.012, tirador + 0.012, y + q * 0.030, y + q * 0.048, z0 + 0.92, z0 + 1.08, "metal")
    c.objeto(f"Hoja {o['id']}", "Aberturas", M, clase="hoja", abertura=o["id"])
    g.objeto(f"Vidrio hoja {o['id']}", "Aberturas", M, clase="vidrio", abertura=o["id"])


# ================================================================== Blender: furniture. Local frame: x width, +y front, z up.
def patas(c, w, d, z, mat, g=0.04, borde=0.0):
    for x in (-1, 1):
        for y in (-1, 1):
            c.caja(x * (w - borde), x * (w - borde - g), y * (d - borde), y * (d - borde - g), 0, z, mat)


def frentes(c, x0, x1, y, z0, z1, n, mat, tirador=None):
    """n equal doors with 4 mm joints, 18 mm thick, their face at y."""
    p = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * p + 0.002, x0 + (i + 1) * p - 0.002
        c.caja(a, b, y - 0.018, y, z0 + 0.002, z1 - 0.002, mat, r=0.002)
        if tirador:
            x = b - 0.05 if i % 2 == 0 and n > 1 else a + 0.05
            zm = min(max((z0 + z1) / 2, 0.9), z1 - 0.15) if z0 < 0.9 else z0 + 0.12
            c.caja(x - 0.006, x + 0.006, y - 0.002, y + 0.022, zm - 0.08, zm + 0.08, tirador)


def construir_mueble(f, mat, casa) -> None:
    dat, tipo = f["datos"], f["tipo"]
    w, d, h = f["med"][0] / 2, f["med"][1] / 2, f["med"][2]
    m1, m2 = dat.get("material", MUEBLES[tipo][1]), dat.get("material2", MUEBLES[tipo][2])
    M, col, nombre = marco_local(f["c"], f["eje"], f["z0"]), "Muebles", f"Mueble {f['id']}"
    props = dict(clase="mueble", mueble=f["id"])
    if dat.get("con_techo"):
        props["movil"] = "techo"
    if dat.get("asset"):
        traer_asset(f, os.path.join(casa["pl"]["_dir"], dat["asset"]), M, nombre, col, props, mat(dat["material"]) if "material" in dat else None)
        return
    if dat.get("pieza"):
        import piezas
        antes = set(bpy.data.objects)
        try:
            piezas.construir(f, M, mat, props)
            return
        except piezas.FaltaModelo as e:   # a library model that is not downloaded: the plain block instead
            for o in set(bpy.data.objects) - antes:
                bpy.data.objects.remove(o, do_unlink=True)
            print(f"WARNING  muebles {f['id']}: {e}. Drawing the plain block instead.", flush=True)
    c, g = Cuerpo(mat), Cuerpo(mat)
    if tipo == "cama":
        dos = f["med"][0] >= 1.3
        c.caja(-w, w, -d, -d + 0.05, 0, h, m1, r=0.01)
        c.caja(-w + 0.01, w - 0.01, -d + 0.05, d - 0.01, 0.10, 0.28, m1, r=0.008)
        patas(c, w - 0.05, d - 0.05, 0.11, m1, 0.05)
        c.blando(-w + 0.02, w - 0.02, -d + 0.06, d - 0.02, 0.275, 0.50, "ropa de cama", 0.05)
        c.blando(-w, w, -d + 0.68, d, 0.33, 0.54, m2, 0.05)
        c.blando(-w + 0.003, w - 0.003, -d + 0.60, -d + 0.85, 0.34, 0.555, "ropa de cama", 0.05)
        for x in ((-w / 2, w / 2) if dos else (0,)):
            a = min(0.36, (w if dos else 2 * w) / 2 - 0.05)
            c.blando(x - a, x + a, -d + 0.09, -d + 0.50, 0.48, 0.63, "ropa de cama", 0.07)
    elif tipo == "mesa de luz":
        c.caja(-w, w, -d, d - 0.018, 0.12, h, m1)
        frentes(c, -w, w, d, 0.13, h - 0.02, 1, m1)
        c.caja(-0.05, 0.05, d - 0.002, d + 0.015, h - 0.13, h - 0.118, m2)
        patas(c, w - 0.02, d - 0.03, 0.125, m1, 0.03)
    elif tipo in ("mesa", "escritorio"):
        c.caja(-w, w, -d, d, h - 0.035, h, m1, r=0.005)
        patas(c, w, d, h - 0.033, m1, 0.055, 0.05)
        c.caja(-w + 0.08, w - 0.08, -d + 0.065, -d + 0.085, h - 0.11, h - 0.033, m1)
        if tipo == "escritorio":
            c.caja(w - 0.50, w - 0.055, -d + 0.09, d - 0.05, h - 0.16, h - 0.033, m1)
        else:
            c.caja(-w + 0.08, w - 0.08, d - 0.085, d - 0.065, h - 0.11, h - 0.033, m1)
    elif tipo == "silla":
        c.caja(-w, w, -d + 0.02, d, 0.43, 0.465, m1, r=0.01, seg=2)
        patas(c, w - 0.015, d - 0.03, 0.435, m1, 0.035)
        for x in (-1, 1):
            c.caja(x * (w - 0.015), x * (w - 0.05), -d, -d + 0.035, 0.44, h, m1)
        c.caja(-w + 0.045, w - 0.045, -d + 0.004, -d + 0.028, h - 0.26, h - 0.02, m1, r=0.01, seg=2)
    elif tipo in ("sofa", "sillon"):
        b = min(0.18, w * 0.25)
        n = 1 if tipo == "sillon" else max(2, round((2 * w - 2 * b) / 0.80))
        c.blando(-w, w, -d, d - 0.02, 0.10, 0.27, m1, 0.03)
        c.blando(-w + 0.01, w - 0.01, -d, -d + 0.20, 0.20, h, m1, 0.05)
        for x in (-1, 1):
            c.blando(x * w, x * (w - b), -d + 0.004, d - 0.004, 0.12, 0.60, m1, 0.05)
        p = (2 * w - 2 * b) / n
        for i in range(n):
            x = -w + b + i * p
            c.blando(x + 0.004, x + p - 0.004, -d + 0.17, d, 0.255, 0.43, m1, 0.045)
            c.blando(x + 0.01, x + p - 0.01, -d + 0.15, -d + 0.34, 0.42, h + 0.02, m1, 0.06)
        patas(c, w - 0.05, d - 0.06, 0.11, "negro", 0.04)
    elif tipo in ("mesada", "isla"):
        c.caja(-w + 0.02, w - 0.02, -d + 0.02, d - 0.09, 0, 0.10, "negro", r=0)
        c.caja(-w + 0.01, w - 0.01, -d + (0.02 if tipo == "isla" else 0.0), d - 0.038, 0.10, h - 0.038, m1, r=0)
        frentes(c, -w + 0.01, w - 0.01, d - 0.02, 0.10, h - 0.05, max(1, round(2 * w / 0.60)), m1)
        c.caja(-w, w, -d, d, h - 0.04, h, m2, r=0.003)
        if "bacha" in dat:
            x = dat["bacha"]
            c.caja(x - 0.28, x + 0.28, -d + 0.12, d - 0.10, h - 0.01, h + 0.003, "metal", r=0.002)
            c.caja(x - 0.26, x + 0.26, -d + 0.14, d - 0.12, h - 0.01, h + 0.005, "negro", r=0)
            c.cilindro(x, -d + 0.07, 0.014, 0.014, h - 0.005, h + 0.30, "metal", lados=16)
            c.caja(x - 0.010, x + 0.010, -d + 0.07, -d + 0.24, h + 0.28, h + 0.30, "metal")
        if "anafe" in dat:
            c.caja(dat["anafe"] - 0.29, dat["anafe"] + 0.29, -d + 0.06, d - 0.06, h - 0.01, h + 0.006, "negro", r=0.002)
    elif tipo == "placard":
        zb = 0.0 if f["z0"] > 0.3 else 0.08
        if zb:
            c.caja(-w + 0.01, w - 0.01, -d, d - 0.05, 0, zb, "negro", r=0)
        c.caja(-w, w, -d, d - 0.02, zb, h, m1)
        frentes(c, -w, w, d, zb, h, max(1, round(2 * w / 0.50)), m1, m2)
    elif tipo == "estante":
        for x in (-1, 1):
            c.caja(x * w, x * (w - 0.025), -d, d, 0, h, m1)
        c.caja(-w + 0.02, w - 0.02, -d + 0.002, -d + 0.012, 0.01, h - 0.01, m1, r=0)
        for z in np.linspace(0.0 if h < 0.5 else 0.08, h - 0.025, max(2, round(h / 0.36) + 1)):
            c.caja(-w + 0.023, w - 0.023, -d + 0.01, d - 0.005, z, z + 0.025, m1)
    elif tipo == "vanitory":
        c.caja(-w + 0.005, w - 0.005, -d, d - 0.038, 0.32, h - 0.10, m1, r=0)
        frentes(c, -w + 0.005, w - 0.005, d - 0.02, 0.32, h - 0.11, max(1, round(2 * w / 0.45)), m1)
        c.caja(-w, w, -d, d, h - 0.105, h - 0.085, m2)
        for x in (-1, 1):
            c.caja(x * w, x * (w - 0.05), -d + 0.001, d - 0.001, h - 0.10, h, m2, r=0.008, seg=2)
        for a, b in ((-d, -d + 0.10), (d - 0.04, d)):
            c.caja(-w + 0.02, w - 0.02, a, b, h - 0.10, h - 0.001, m2, r=0.008, seg=2)
        c.cilindro(0, -d + 0.05, 0.013, 0.013, h - 0.01, h + 0.16, "metal", lados=16)
        c.caja(-0.010, 0.010, -d + 0.05, -d + 0.17, h + 0.14, h + 0.16, "metal")
    elif tipo == "inodoro":
        c.caja(-w, w, -d, -d + 0.17, 0.36, h, m1, r=0.02, seg=3)
        c.cilindro(0, 0.07, w * 0.98, d - 0.07, 0.0, 0.39, m1, base=0.68, r=0.01)
        c.caja(-w * 0.55, w * 0.55, -d + 0.02, 0.05, 0, 0.38, m1, r=0.02, seg=2)
        c.cilindro(0, 0.07, w, d - 0.07, 0.388, 0.425, m1, r=0.012)
    elif tipo == "bidet":
        c.cilindro(0, 0.03, w, d - 0.03, 0.0, h, m1, base=0.68, r=0.012)
        c.cilindro(0, 0.05, w * 0.68, (d - 0.03) * 0.66, h - 0.01, h + 0.002, "metal", r=0)
        c.caja(-w * 0.6, w * 0.6, -d, -d + 0.14, 0, h - 0.004, m1, r=0.015, seg=2)
        c.cilindro(0, -d + 0.07, 0.012, 0.012, h - 0.01, h + 0.10, "metal", lados=16)
    elif tipo == "ducha":
        c.caja(-w, w, -d, d, 0, 0.05, m1, r=0.008, seg=2)
        c.cilindro(0, -d + 0.04, 0.011, 0.011, 0.95, h + 0.05, "metal", lados=16)
        c.caja(-0.010, 0.010, -d + 0.04, -d + 0.32, h + 0.03, h + 0.05, "metal")
        c.cilindro(0, -d + 0.32, 0.11, 0.11, h + 0.005, h + 0.03, "metal")
        c.caja(-0.06, 0.06, -d + 0.02, -d + 0.07, 1.00, 1.05, "metal")
        g.caja(-w + 0.01, 0.10 * w, d - 0.03, d - 0.022, 0.045, h, m2, r=0)      # fixed pane on the front, the rest is the way in
        c.caja(-w + 0.004, -w + 0.022, d - 0.036, d - 0.016, 0.045, h, "metal", r=0.001)
    elif tipo == "cilindro":
        c.cilindro(0, 0, w, d, 0, h, m1, r=0.006, lados=40)
    else:
        c.caja(-w, w, -d, d, 0, h, m1, r=min(0.006, 0.2 * h))
    c.objeto(nombre, col, M, **props)
    g.objeto(f"{nombre} vidrio", col, M, **{**props, "clase": "vidrio"})


def traer_asset(f, ruta, M, nombre, col, props, gris) -> None:
    """External .blend or .glb, baked to plain meshes and scaled to the size in the plan."""
    antes, d = set(bpy.data.objects), f["datos"]
    if ruta.lower().endswith(".blend"):
        with bpy.data.libraries.load(ruta, link=False) as (hay, trae):
            if d.get("objeto") in hay.collections:
                trae.collections = [d["objeto"]]
            else:
                trae.objects = [n for n in hay.objects if d.get("objeto") in (None, n)]
    else:
        bpy.ops.import_scene.gltf(filepath=ruta)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    for o in nuevos:
        if not o.users_scene:
            bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    dg, giro, partes = bpy.context.evaluated_depsgraph_get(), Matrix.Rotation(-math.radians(d.get("asset_giro", 0.0)), 4, "Z"), []
    for o in nuevos:
        if o.type == "MESH" and not o.hide_render:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
            me.transform(giro @ o.matrix_world)
            if len(me.vertices):
                partes.append(me)
    if not partes:
        raise SystemExit(f"ERROR    muebles {f['id']}: there is no mesh in {d['asset']}" + (f" called {d['objeto']}" if d.get("objeto") else ""))
    p = np.array([v.co for me in partes for v in me.vertices])
    lo, hi = p.min(0), p.max(0)
    k = np.array(f["med"]) / np.maximum(hi - lo, 1e-6)
    if k.max() / k.min() > 1.15:
        print(f"WARNING  muebles {f['id']}: the asset measures {' x '.join(f'{v:.2f}' for v in hi - lo)} m, so it is stretched unevenly to fit "
              f"{' x '.join(f'{v:.2f}' for v in f['med'])} m", flush=True)
    T = Matrix.Diagonal((*k, 1)) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    for i, me in enumerate(partes):
        me.transform(T)
        ob = bpy.data.objects.new(f"{nombre} {i + 1}", me)
        ob.matrix_world = M
        for a, v in props.items():
            ob[a] = v
        coleccion(col).objects.link(ob)
        for m in me.materials:                              # grey preview: the plan's colour, or the asset's own plain colour
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None
            if m and gris:
                m.diffuse_color = gris.diffuse_color
            elif b and not b.inputs["Base Color"].is_linked:
                m.diffuse_color = (*b.inputs["Base Color"].default_value[:3], 1)
    for o in nuevos:
        bpy.data.objects.remove(o, do_unlink=True)


# ================================================================== Blender: the house
def cubre(casa, p) -> bool:
    return any(dentro(q["pol"], p) for q in casa["ambientes"]) or any(dentro(pol, p) and z > -0.02 for _, pol, z, _ in casa["pisos"])


def construir(casa) -> None:
    pl, zt = casa["pl"], casa["zt"]
    mat, zp = Materiales(pl), min(-0.10, (zt or 0.0) - 0.02)
    for m in casa["muros"]:
        ms = m["datos"].get("material", "revoque")
        ms = [ms] if isinstance(ms, str) else ms            # [left, right] of a-b
        for nombre, pol, z0, z1 in m["piezas"]:
            d = [float(np.dot(p - m["a"], m["n"])) for p in pol]
            lado = [1 if len(ms) > 1 and max(d[i], d[(i + 1) % len(d)]) < -m["h"] + 0.002 else 0 for i in range(len(pol))]
            prisma(f"Muro {m['id']} {nombre}", pol, z0, z1, [mat(n) for n in ms], "Muros", lado, clase="muro", muro=m["id"])
    for o in casa["aberturas"]:
        construir_abertura(o, mat)
        if o["z0"] <= BAJO_PISO:                            # the floor reaches the wall axis; the other half of the doorway needs its own
            lados = [cubre(casa, mundo(o, (0, s * o["m"]["h"] / 2))) for s in (1, -1)]
            for s, hay in zip((1, -1), lados):
                if not hay:
                    cerca = next((q for q in casa["ambientes"] if al_borde(q["pol"], o["c"]) < 0.05), None)
                    pol = [mundo(o, p) for p in ((-o["w"] / 2, 0), (o["w"] / 2, 0), (o["w"] / 2, s * o["m"]["h"]), (-o["w"] / 2, s * o["m"]["h"]))]
                    prisma(f"Umbral {o['id']}", pol[::s], -BAJO_PISO, 0.0, [mat(cerca["datos"].get("piso", "piso") if cerca else "piedra")], "Pisos", clase="piso", suelo=True)
    for q in casa["ambientes"]:
        prisma(f"Piso {q['id']}", q["pol"], zp, 0.0, [mat(q["datos"].get("piso", "piso"))], "Pisos", clase="piso", suelo=True)
        if es_num(q["cielo"]):
            prisma(f"Cielorraso {q['id']}", q["pol"], q["cielo"], q["cielo"] + 0.05, [mat(q["datos"].get("material_cielo", "cielorraso"))], "Techo", clase="cielo", movil="techo")
    for t in casa["techos"]:
        z = [bajo_techo(t, p) for p in t["pol"]]
        mats, lado, alto = [mat(t["datos"].get("material", "techo")), mat(t["datos"].get("material_inferior", "cielorraso"))], None, t["datos"].get("parapeto")
        if alto:                                            # low wall round a flat roof: it and the edge of the slab look like the wall below
            pol, caras = t["pol"], []
            for v in t["lados"]:
                ms = v[0]["datos"].get("material", "revoque") if v else "revoque"
                ms = [ms] if isinstance(ms, str) else ms
                caras.append(ms[0] if not v or np.dot(v[0]["n"], -izq(v[2] - v[1])) > 0 else ms[-1])
            caras = caras if len(caras) == len(pol) else [caras[0]] * len(pol)
            mats, lado = mats + [mat(n) for n in caras], [i + 2 for i in range(len(pol))]
            grueso = max([2 * v[0]["h"] for v in t["lados"] if v], default=0.15)
            din = desplazar(pol, [-grueso] * len(pol))
            for i in range(len(pol)):
                k = (i + 1) % len(pol)
                if len(t["lados"]) != len(pol) or t["lados"][i] is not None:
                    c = [z[i] + t["e"], z[k] + t["e"]]
                    prisma(f"Parapeto {t['id']}.{i + 1}", np.array([pol[i], pol[k], din[k], din[i]]), [c[0], c[1], c[1], c[0]], max(c) + alto, [mat(caras[i])], "Techo",
                           clase="techo", movil="techo")
        prisma(f"Techo {t['id']}", t["pol"], z, [v + t["e"] for v in z], mats, "Techo", lado, abajo=1, clase="techo", movil="techo")
    for f in casa["muebles"]:
        construir_mueble(f, mat, casa)
    for nombre, pol, z, m in casa["pisos"]:
        prisma(f"Exterior {nombre}", pol, min(zp, z - 0.05), z, [mat(m)], "Exterior", clase="exterior", suelo=True)
    for nombre, pol, z, fin, m in casa["escalones"]:
        prisma(nombre, pol, fin, z, [mat(m)], "Exterior", clase="exterior", suelo=True)
    cx, cy = centro(casa)
    if zt is not None:
        t, r = casa["ext"]["terreno"], casa["ext"]["terreno"].get("lado", 160) / 2
        V, C = malla_terreno(cx - r, cy - r, cx + r, cy + r, casa["huecos"])
        objeto("Terreno", [(x, y, zt) for x, y in V], C, [mat(t.get("material", "terreno"))], [0] * len(C), "Exterior", clase="terreno", suelo=True)
    cielo_y_fondo(casa, cx, cy)


def malla_terreno(x0, y0, x1, y1, huecos) -> tuple:
    """The ground as a grid of quads with rectangular holes, such as the one of a sunken pool."""
    xs = sorted({x0, x1, *[v for h in huecos for v in (h[0], h[2])]})
    ys = sorted({y0, y1, *[v for h in huecos for v in (h[1], h[3])]})
    V, n = [(x, y) for y in ys for x in xs], len(xs)
    C = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(len(ys) - 1) for i in range(n - 1)
         if not any(h[0] < (xs[i] + xs[i + 1]) / 2 < h[2] and h[1] < (ys[j] + ys[j + 1]) / 2 < h[3] for h in huecos)]
    return V, C


def centro(casa) -> tuple:
    p = np.array([q for m in casa["muros"] for q in (m["a"], m["b"])])
    return tuple((p.min(0) + p.max(0)) / 2)


def cielo_y_fondo(casa, cx, cy) -> None:
    """Sun, and one of: HDRI, 360 picture, a picture on a curved backdrop, or a plain sky."""
    fondo, sol, base = casa["ext"].get("fondo", {}), casa["ext"].get("sol", {}), casa["pl"]["_dir"]
    scn = bpy.context.scene
    w = con_nodos(bpy.data.worlds.new("Cielo"))
    scn.world = w
    N, L = w.node_tree.nodes, w.node_tree.links
    bg, tc = next(n for n in N if n.type == "BACKGROUND"), N.new("ShaderNodeTexCoord")
    bg.inputs["Strength"].default_value = fondo.get("fuerza", 1.0)
    pano, entera = fondo.get("panorama"), fondo.get("abarca", 120) >= 360
    if fondo.get("hdri") or (pano and entera):
        mp, im = N.new("ShaderNodeMapping"), N.new("ShaderNodeTexEnvironment")
        im.image = bpy.data.images.load(os.path.join(base, fondo.get("hdri") or pano))
        mp.inputs["Rotation"].default_value[2] = math.radians(fondo.get("rumbo", 0.0) - 90)     # centre of the picture at that bearing
        L.new(tc.outputs["Generated"], mp.inputs[0])
        L.new(mp.outputs[0], im.inputs[0])
        L.new(im.outputs[0], bg.inputs["Color"])
    else:
        s, r = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.0, (0.72, 0.82, 0.93, 1)
        r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.6, (0.20, 0.40, 0.78, 1)
        L.new(tc.outputs["Generated"], s.inputs[0])
        L.new(s.outputs["Z"], r.inputs[0])
        L.new(r.outputs[0], bg.inputs["Color"])
    if sol.get("fuerza", 3.5) > 0:
        luz = bpy.data.lights.new("Sol", "SUN")
        luz.energy, luz.angle, luz.color = sol.get("fuerza", 3.5), math.radians(0.6), (1.0, 0.94, 0.86)
        ob = bpy.data.objects.new("Sol", luz)
        ob.rotation_euler = (math.radians(90 - sol.get("altura", 40)), 0, -math.radians(sol.get("rumbo", 315)) + math.pi)
        ob.location = (cx, cy, 30)
        coleccion("Exterior").objects.link(ob)
    if pano and not entera:
        im = bpy.data.images.load(os.path.join(base, pano))
        R, ab, n = fondo.get("distancia", 60.0), math.radians(fondo.get("abarca", 120)), 64
        alto = R * ab * im.size[1] / im.size[0]
        z0 = 1.6 - alto * fondo.get("horizonte", 0.5)
        V, F, uvs = [], [], []
        for i in range(n + 1):
            g = math.radians(fondo.get("rumbo", 0.0)) + ab * (i / n - 0.5)
            V += [(cx + R * math.sin(g), cy + R * math.cos(g), z) for z in (z0, z0 + alto)]
            if i < n:
                F.append([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
                uvs += [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)]
        m = con_nodos(bpy.data.materials.new("fondo"))
        N, L = m.node_tree.nodes, m.node_tree.links
        N.remove(next(q for q in N if q.type == "BSDF_PRINCIPLED"))
        e, t = N.new("ShaderNodeEmission"), N.new("ShaderNodeTexImage")
        t.image, e.inputs["Strength"].default_value, m.diffuse_color = im, fondo.get("fuerza", 1.0), (0.45, 0.55, 0.62, 1)
        L.new(t.outputs[0], e.inputs[0])
        L.new(e.outputs[0], next(q for q in N if q.type == "OUTPUT_MATERIAL").inputs[0])
        ob = objeto("Fondo", V, F, [m], [0] * n, "Exterior", clase="fondo")
        for l, q in zip(ob.data.uv_layers[0].data, uvs):
            l.uv = q
        ob.visible_shadow = False


# ================================================================== gate A: the model from above
def ventana(casa, margen) -> tuple:
    p = np.concatenate([m["a"][None] for m in casa["muros"]] + [m["b"][None] for m in casa["muros"]] + [q["pol"] for q in casa["ambientes"]])
    return (*(p.min(0) - margen), *(p.max(0) + margen))


def seccionar() -> None:
    """Cuts everything at CORTE and closes the cut. Only for the drawing: the file is already saved."""
    negro = bpy.data.materials.new("corte de muro")
    negro.diffuse_color = (*rgb("#3A3A3C"), 1)
    for ob in list(bpy.context.scene.objects):
        if ob.type != "MESH":
            continue
        z = [(ob.matrix_world @ v.co).z for v in ob.data.vertices]
        if ob.get("clase") in ("fondo", "terreno") or min(z) >= CORTE - 1e-6:
            ob.hide_render = True
        elif max(z) > CORTE:
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.transform(ob.matrix_world)
            g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, CORTE), plane_no=(0, 0, 1), clear_outer=True)["geom_cut"]
            tapa = bmesh.ops.holes_fill(bm, edges=[e for e in g if isinstance(e, bmesh.types.BMEdge)], sides=0)["faces"]
            if ob.get("clase") == "muro":
                ob.data.materials.append(negro)
                for f in tapa:
                    f.material_index = len(ob.data.materials) - 1
            for f in tapa:
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()
            bm.to_mesh(ob.data)
            bm.free()
            ob.matrix_world = Matrix.Identity(4)


def rotulos(casa) -> None:
    """Wall outlines as the plan gives them, room names and opening codes."""
    def liso(nombre, color):
        m = bpy.data.materials.new(nombre)
        m.diffuse_color = (*rgb(color), 1)
        return m
    rojo, tinta, papel, z = liso("trazo", "#C2281C"), liso("tinta", "#1B1B1D"), liso("papel", "#FFFFFF"), CORTE + 0.02
    for m in casa["muros"]:
        pol, V, F = limpio(m["punta_a"] + m["punta_b"]), [], []
        for a, b in zip(pol, pol[1:] + pol[:1]):
            n = izq((b - a) / np.linalg.norm(b - a)) * 0.007
            F.append([len(V) + i for i in range(4)])
            V += [(*q, z) for q in (a - n, b - n, b + n, a + n)]
        objeto(f"trazo {m['id']}", V, F, [rojo], [0] * len(F), "Rotulos")
    def texto(s, p, alto, mat):
        c = bpy.data.curves.new("rotulo", "FONT")
        c.body, c.size, c.align_x, c.align_y = s, alto, "CENTER", "CENTER"
        c.materials.append(mat)
        ob = bpy.data.objects.new("rotulo", c)
        ob.location = (*p, z + 0.02)
        coleccion("Rotulos").objects.link(ob)
        bpy.context.view_layer.update()
        w, h = ob.dimensions.x / 2 + 0.06, ob.dimensions.y / 2 + 0.05
        objeto("papel", [(p[0] - w, p[1] - h, z + 0.01), (p[0] + w, p[1] - h, z + 0.01), (p[0] + w, p[1] + h, z + 0.01), (p[0] - w, p[1] + h, z + 0.01)],
               [[0, 1, 2, 3]], [papel], [0], "Rotulos")
    for q in casa["ambientes"]:
        texto(q["id"] + f"\n{area(q['pol']):.1f} m²".replace(".", ","), punto_interior(q["pol"]), 0.24, tinta)
    for o in casa["aberturas"]:
        m = o["m"]
        s = min((1, -1), key=lambda s: any(dentro(q["pol"], mundo(o, (0, s * (m["h"] + 0.1)))) for q in casa["ambientes"] if not q["abierto"]))
        encima = sum(v["m"] is m and abs(v["s0"] + v["s1"] - o["s0"] - o["s1"]) < 1.2 for v in casa["aberturas"][:casa["aberturas"].index(o)])   # one over the other
        texto(o["id"], mundo(o, (0, s * (m["h"] + 0.13 + 0.12 * abs(m["n"][0]) + encima * (0.24 + 0.24 * abs(m["n"][0]))))), 0.17, rojo)


def pixeles(ruta) -> np.ndarray:
    """Picture as (rows from the top, columns, 4), values as stored in the file."""
    im = bpy.data.images.load(ruta, check_existing=False)
    im.alpha_mode = "STRAIGHT"
    p = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(p)
    p = p.reshape(im.size[1], im.size[0], 4)[::-1]
    bpy.data.images.remove(im)
    return p


def dibujo(lugar, giro, W, H, k, ruta) -> np.ndarray:
    """One true orthographic view of the model, k pixels per metre, as a picture on white."""
    scn = bpy.context.scene
    cd = bpy.data.cameras.new("Dibujo")
    cd.type, cd.sensor_fit, cd.ortho_scale, cd.clip_start, cd.clip_end = "ORTHO", "AUTO", max(W, H) / k, 0.1, 400.0
    cam = bpy.data.objects.new("Dibujo", cd)
    cam.location, cam.rotation_euler = lugar, giro
    scn.collection.objects.link(cam)
    scn.camera, r, sh = cam, scn.render, scn.display.shading
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "BLENDER_WORKBENCH", W, H, 100
    sh.light, sh.color_type, sh.background_type, sh.background_color = "STUDIO", "MATERIAL", "VIEWPORT", (1, 1, 1)
    sh.show_cavity, sh.cavity_type, sh.show_shadows = True, "BOTH", False
    scn.display.render_aa = "8"
    vs = scn.view_settings
    vs.view_transform, vs.look, vs.exposure, vs.gamma = "Standard", "None", 0.6, 1.0
    r.image_settings.file_format, r.film_transparent, r.filepath = "PNG", False, ruta + ".tmp.png"
    bpy.ops.render.render(write_still=True)
    im = pixeles(r.filepath).copy()
    os.remove(r.filepath)
    bpy.data.objects.remove(cam)
    return im


def guardar(im, ruta) -> None:
    sal = bpy.data.images.new("control", im.shape[1], im.shape[0])
    sal.pixels.foreach_set(im[::-1].astype(np.float32).ravel())
    sal.filepath_raw, sal.file_format = ruta, "JPEG"
    sal.save(quality=88)


def encuadre_fachadas(casa) -> dict:
    """Where each of the four outside views goes in control-fachadas.jpg. alturas.py reads the same numbers to write the heights on it."""
    P = np.concatenate([t["pol"] for t in casa["techos"]] + [np.array([m["a"], m["b"]]) for m in casa["muros"]] + [q["pol"] for q in casa["ambientes"]])
    arriba = max([bajo_techo(t, p) + t["e"] + (t["datos"].get("parapeto") or 0) for t in casa["techos"] for p in t["pol"]]
                 + [v for m in casa["muros"] for v in m["alto"] or []], default=3.0) + 0.5
    abajo, c, V = min(0.0, casa["zt"] or 0.0) - 0.35, (P.min(0) + P.max(0)) / 2, []
    for nombre, g in (("sur", 0), ("este", 90), ("norte", 180), ("oeste", 270)):
        der = np.array([math.cos(math.radians(g)), math.sin(math.radians(g))])
        s = P @ der
        V.append(dict(nombre=nombre, giro=g, der=der, centro=c, s0=float(s.min()) - 1.6, s1=float(s.max()) + 1.6))
    k = min(940 / max(v["s1"] - v["s0"] for v in V), 90.0)
    alto = int(round((arriba - abajo) * k))
    for i, v in enumerate(V):
        medio = (v["s0"] + v["s1"]) / 2
        v.update(s0=medio - 470 / k, x=i % 2 * 960 + 10, y=i // 2 * (alto + 70) + 60, W=940, H=alto)
    B, y, t = [], 2 * (alto + 70) + 60, math.radians(50)    # and two from above, at an angle: ridges and valleys do not show from the side
    for nombre, g in (("sureste", 45), ("noroeste", 225)):
        g = math.radians(g)
        der, fondo = np.array([math.cos(g), math.sin(g)]), np.array([-math.sin(g), math.cos(g)])
        u, w = P @ der, np.concatenate([P @ fondo * math.cos(t) + z * math.sin(t) for z in (0.0, arriba - 0.5)])
        B.append(dict(nombre=nombre, giro=g, inclina=t, der=der, fondo=fondo, u=(u.min() + u.max()) / 2, w=(w.min() + w.max()) / 2, a=float(np.ptp(u)) + 1.2, b=float(np.ptp(w)) + 0.8))
    kb = min(940 / max(v["a"] for v in B), 640 / max(v["b"] for v in B), 90.0)
    for i, v in enumerate(B):
        v.update(x=i * 960 + 10, y=y, W=940, H=int(round(max(q["b"] for q in B) * kb)), k=kb)
    return dict(vistas=V, aereas=B, k=k, arriba=arriba, abajo=abajo, W=1920, H=y + B[0]["H"] + 10)


def control_fachadas(casa, ruta) -> None:
    """The four outside views, and two from above. A plan says nothing about heights: this is where they are seen."""
    E, ocultos = encuadre_fachadas(casa), [o for o in bpy.context.scene.objects if o.get("clase") in ("fondo", "terreno", "exterior") and not o.hide_render]
    for o in ocultos:
        o.hide_render = True
    im = np.ones((E["H"], E["W"], 4), np.float32)
    for v in E["vistas"]:
        g, medio = math.radians(v["giro"]), v["s0"] + v["W"] / E["k"] / 2
        afuera = np.array([math.sin(g), -math.cos(g)])
        p = v["der"] * medio + afuera * (float(np.dot(v["centro"], afuera)) + 150)
        im[v["y"]:v["y"] + v["H"], v["x"]:v["x"] + v["W"]] = dibujo((*p, E["arriba"] - v["H"] / E["k"] / 2), (math.pi / 2, 0, g), v["W"], v["H"], E["k"], ruta)
    for v in E["aereas"]:
        p = v["der"] * v["u"] + v["fondo"] * v["w"] * math.cos(v["inclina"])
        c = np.array([*p, v["w"] * math.sin(v["inclina"])]) - 100 * np.array([*(v["fondo"] * math.sin(v["inclina"])), -math.cos(v["inclina"])])
        im[v["y"]:v["y"] + v["H"], v["x"]:v["x"] + v["W"]] = dibujo(tuple(c), (v["inclina"], 0, v["giro"]), v["W"], v["H"], v["k"], ruta)
    for o in ocultos:
        o.hide_render = False
    guardar(im, ruta)
    print(f"[modelo] {os.path.basename(ruta)}: four sides and two views from above. Write the heights on it with: alturas.py planta.json --lamina alturas.jpg", flush=True)


def control_planta(casa, ruta) -> dict:
    """True orthographic view from above, cut at 1.20 m. Returns the "plano" of this very picture."""
    pl, plano = casa["pl"], casa["pl"].get("plano", {})
    x0, y0, x1, y1 = ventana(casa, 0.9)
    k = min(1800 / max(x1 - x0, y1 - y0), 160.0)
    W, H = int(round((x1 - x0) * k)), int(round((y1 - y0) * k))
    seccionar()
    if not plano.get("imagen"):
        rotulos(casa)
    im = dibujo((x0 + W / k / 2, y1 - H / k / 2, 50.0), (0, 0, 0), W, H, k, ruta)
    if plano.get("imagen"):                                 # the plan's dark lines in red over the model
        p = pixeles(os.path.join(pl["_dir"], plano["imagen"]))
        q, (ox, oy) = plano["px_m"], plano["origen"]
        v = 1 - ((p[..., :3] @ np.array([0.299, 0.587, 0.114])) * p[..., 3] + 1 - p[..., 3])
        red = max(1, int(q / k))                            # finer than the drawing: averaged first, or thin lines get lost
        v = v[:v.shape[0] // red * red, :v.shape[1] // red * red].reshape(v.shape[0] // red, red, v.shape[1] // red, red).mean((1, 3))
        gx = ((x0 + (np.arange(W) + 0.5) / k - ox) * q) / red - 0.5
        gy = ((oy - (y1 - (np.arange(H) + 0.5) / k)) * q) / red - 0.5
        X, Y = np.meshgrid(gx, gy)
        ok = (X >= 0) & (Y >= 0) & (X < v.shape[1] - 1) & (Y < v.shape[0] - 1)
        i, j = np.clip(X.astype(int), 0, v.shape[1] - 2), np.clip(Y.astype(int), 0, v.shape[0] - 2)
        a, b = X - i, Y - j
        t = v[j, i] * (1 - a) * (1 - b) + v[j, i + 1] * a * (1 - b) + v[j + 1, i] * (1 - a) * b + v[j + 1, i + 1] * a * b
        t = np.where(ok, np.clip(t * 1.4, 0, 0.9), 0)[..., None]
        im[..., :3] = im[..., :3] * (1 - t) + np.array([0.86, 0.06, 0.04]) * t
    guardar(im, ruta)
    print(f"[modelo] {os.path.basename(ruta)} {W}x{H}, {k:.1f} px per metre", flush=True)
    return dict(imagen=os.path.basename(ruta), origen=[round(float(x0), 4), round(float(y1), 4)], px_m=round(float(k), 4))


# ================================================================== recorrido.json
LIMITES = {
    "comun": {"dur_min": 5.0, "dur_max": 8.0, "lentes_distintas": 3, "ojos": 1.60, "rodilla": 0.45, "cintura": 1.0, "holgura": 0.35, "holgura_puerta": 0.25,
              "suavizado_suelo": 0.40, "suavizado_vista": 0.25},
    "pie": {"vel": 1.0, "vel_cuarto": 0.6, "giro": 15, "giro_total": 60, "cabeceo": 6, "lente": [24, 28], "lente_cuarto": [20, 24], "tolerancia_ojos": 0.12,
            "acel": 1.8, "rampa": 1.0},
    "aereo": {"giro": 12, "pico_sobre_media": 1.5, "lente": [24, 28], "acel": 6.0, "rampa": 2.0},
}


def hermetico(casa, puntos=40, rayos=450) -> int:
    """Random rays from inside every room. The only ways out are glass, an open opening (its exact rectangle) and an open side.
    It needs no camera, so it finds the holes that no shot has seen yet."""
    from mathutils import Vector
    import gancho_modelo as G
    import previa
    bpy.context.view_layer.update()
    todo = np.concatenate([q["pol"] for q in casa["ambientes"]])
    caja = ((*(todo.min(0) - 3.0), -5.0), (*(todo.max(0) + 3.0), 15.0))
    opaco, dueno, nombres = previa.malla(lambda n, ms: G.obstaculo(n, ms) and not G.vidrio(n, ms), caja)
    vidrio = previa.malla(G.vidrio, caja)[0]
    azar, total = np.random.default_rng(4), 0

    def por_abertura(o, v) -> bool:
        for a in casa["aberturas"]:
            n = a["m"]["n"]
            den = v.x * n[0] + v.y * n[1]
            if not a["paso"] or abs(den) < 1e-9:
                continue
            s = ((a["c"][0] - o.x) * n[0] + (a["c"][1] - o.y) * n[1]) / den
            if s > 0:
                p = o + v * s
                x = (p.x - a["c"][0]) * a["m"]["u"][0] + (p.y - a["c"][1]) * a["m"]["u"][1]
                if abs(x) <= a["w"] / 2 and a["z0"] - 0.02 <= p.z <= a["z1"]:
                    return True
        return False

    def por_lado_abierto(o, v, pol) -> bool:
        p, d = np.array([o.x, o.y]), np.array([v.x, v.y])
        for a, b in zip(pol, np.roll(pol, -1, axis=0)):
            den = cruz(d, b - a)
            if abs(den) < 1e-9:
                continue
            s, t = cruz(a - p, b - a) / den, cruz(a - p, d) / den
            if s > 0 and 0 <= t <= 1 and any(np.linalg.norm(a + (b - a) * t - c) <= m + 0.06 for _, c, m in casa["pasos"]):
                return True
        return False
    for q in casa["ambientes"]:
        if q["abierto"]:
            continue
        pol = desplazar(q["pol"], q["afuera"])
        lo, hi, origen, malos = pol.min(0), pol.max(0), [], []
        for _ in range(200 * puntos):
            p = azar.uniform(lo, hi)
            if dentro(q["pol"], p) and al_borde(q["pol"], p) > 0.2:
                origen.append(Vector((*p, azar.uniform(0.25, 2.05))))
                if len(origen) == puntos:
                    break
        for o in origen:
            for v in azar.normal(size=(rayos, 3)):
                v = Vector(v).normalized()
                h = opaco.ray_cast(o, v, 60.0)
                fin = h[0] if h[0] is not None else o + v * 60.0
                b = fin - v * 0.05
                tope = max((bajo_techo(t, (b.x, b.y)) + t["e"] for t in casa["techos"] if esta_en(t, (b.x, b.y), "pol")), default=3.0)
                if h[0] is not None and dentro(pol, (b.x, b.y)) and -0.3 < b.z < tope + 0.01:
                    continue
                if vidrio is not None and vidrio.ray_cast(o, v, (fin - o).length)[0] is not None:
                    continue
                if not por_abertura(o, v) and not por_lado_abierto(o, v, q["pol"]):
                    malos.append(([round(c, 2) for c in o], [round(c, 2) for c in fin], nombres[dueno[h[2]]] if h[0] is not None else "the sky"))
        total += len(malos)
        if malos:
            de, a, que = malos[0]
            print(f"ERROR  {q['id']}: the model is not closed, {len(malos)} of {len(origen) * rayos} rays get out. For example from {de} to {a}, where it meets {que}", flush=True)
    if not total:
        print("[modelo] closed: no ray leaves a room except through glass or an open door", flush=True)
    return total


def datos_recorrido(casa, plano) -> dict:
    """Rooms with their walls included, and every opening one can see or walk through."""
    r2 = lambda p: [round(float(v), 3) for v in p]
    cerrados = [q for q in casa["ambientes"] if not q["abierto"]]
    cuartos = [dict(nombre=q["id"], poligono=[r2(p) for p in desplazar(q["pol"], q["afuera"])]) for q in cerrados]
    puertas = []
    for o in casa["aberturas"]:
        if not o["paso"]:
            continue
        a, b = o["libre"]
        medio, lados = (b - a) / 2, [q["id"] for q in casa["ambientes"] if al_borde(q["pol"], o["c"]) < 0.05]
        p = dict(nombre=f"{o['id']} {' / '.join(lados)}".strip(), centro=r2(mundo(o, ((a + b) / 2, 0))), radio=0.60 if medio <= 0.55 else 0.70)
        if medio + 0.08 > p["radio"]:
            p["vano"] = round(medio + 0.08, 2)
        puertas.append(p)
    puertas += [dict(nombre=n, centro=r2(c), radio=0.05, vano=round(m + 0.08, 2)) for n, c, m in casa["pasos"]]
    dado = casa["pl"].get("plano", {})
    if dado.get("imagen"):
        plano = {k: dado[k] for k in ("imagen", "origen", "px_m")}
    x0, y0, x1, y1 = dado.get("ventana") or [round(float(v), 2) for v in ventana(casa, 0.9)]
    ox, oy = plano["origen"]                                # previa.py places the picture by its corner: that corner must be inside "ventana"
    plano["ventana"] = [min(x0, ox), y0, x1, max(y1, oy)]
    return dict(cuartos=cuartos, puertas=puertas, plano=plano)


def escribir_json(d, ruta) -> None:
    """Readable by hand: one room, door or shot per line."""
    j = lambda v: json.dumps(v, ensure_ascii=False)
    partes = []
    for k, v in d.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            partes.append(f" {j(k)}: [\n" + ",\n".join(f"  {j(q)}" for q in v) + "\n ]")
        elif k == "limites":
            partes.append(f" {j(k)}: {{\n" + ",\n".join(f"  {j(a)}: {j(b)}" for a, b in v.items()) + "\n }")
        else:
            partes.append(f" {j(k)}: {j(v)}")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(partes) + "\n}\n")


def recorrido(casa, plano, ruta, actualizar) -> None:
    nuevo = datos_recorrido(casa, plano)
    if not os.path.exists(ruta):
        escribir_json(dict(proyecto=casa["pl"].get("proyecto", "Proyecto"), _ejes="metros; +Y norte, +X este; rumbo en grados de brujula: 0 = norte, 90 = este",
                           modelo="modelo.blend", fps=24, sensor_mm=36, suelo="suelo.npz", suelo_z=0.0, limites=LIMITES, **nuevo, tomas=[]), ruta)
        print("[modelo] recorrido.json written with no shots: design the camera in \"tomas\"", flush=True)
        return
    with open(ruta, encoding="utf-8") as f:
        viejo = json.load(f)
    cambia = [k for k in nuevo if viejo.get(k) != nuevo[k]]
    if cambia and actualizar:
        escribir_json({**viejo, **nuevo}, ruta)
        print(f"[modelo] recorrido.json: {', '.join(cambia)} updated, tomas untouched. Measure the floor again (previa.py --suelo)", flush=True)
    elif cambia:
        print(f"WARNING  recorrido.json: {', '.join(cambia)} differ from this plan. If you did not edit them by hand, run again with --actualizar", flush=True)


def main() -> int:
    argv = sys.argv[1:] if bpy is None else (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("planta")
    ap.add_argument("--actualizar", action="store_true", help="refresh cuartos, puertas and plano of an existing recorrido.json")
    a = ap.parse_args(argv)
    t0, av = time.time(), Avisos()
    pl = leer(a.planta, av)
    casa = resolver(pl, av) if not av.errores else {}
    import alturas                                          # what a plan does not say has to come from somebody
    alturas.avisar(pl, av)
    if not av.mostrar():
        return 1
    n = {k: len(casa[k]) for k in ("muros", "aberturas", "ambientes", "muebles", "techos")}
    print("[modelo] plan ok: " + ", ".join(f"{v} {k}" for k, v in n.items()) + "; "
          + ", ".join(f"{q['id']} {area(q['pol']):.1f} m2" for q in casa["ambientes"]), flush=True)
    if bpy is None:
        return 0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construir(casa)
    base = pl["_dir"]
    bpy.context.preferences.filepaths.save_version = 0      # no .blend1 copies
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base, "modelo.blend"), compress=True, relative_remap=True)
    print(f"[modelo] modelo.blend: {len(bpy.data.objects)} objects, {time.time() - t0:.1f} s", flush=True)
    huecos = hermetico(casa)
    control_fachadas(casa, os.path.join(base, "control-fachadas.jpg"))
    plano = control_planta(casa, os.path.join(base, "control-planta.jpg"))
    recorrido(casa, plano, os.path.join(base, "recorrido.json"), a.actualizar)
    return 1 if huecos else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:                                       # Blender would print it and still exit 0
        traceback.print_exc()
        sys.exit(1)
