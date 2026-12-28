"""Draws the plan sheets of the example house (an invented house of about 66 m2) from planta.json.

    python3 draw_plans.py [planta.json] [output folder]      ->  <output>/planos.html (2 A3 sheets)

Then, as in SKILL.md section 4: Chrome headless prints the HTML to PDF and pdftoppm makes the PNGs.
Sheet 1: plan at 1:50 with dimensions, room numbers, opening codes, tables of rooms, openings and areas.
Sheet 2: roof plan at 1:50 with slopes, eaves and heights.
The labels on the sheets are in Spanish, as the Argentine municipal sets this style comes from.
Standard library only (Python 3.8+).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house import House, add, mul, sub, num, area, centroid, dot, inside
from plan_sheet import *  # noqa: F401,F403  pens, sizes, Hoja and the drawing helpers

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "planta.json")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "salida")
H = House(SRC)
FECHA = "28/12/2026"
OBRA, SUBT = H.name, "Casa inventada · plano de anteproyecto"
TOTAL = 2

ESC = 20.0                      # mm of paper per metre: 1:50
X0, Y0, X1, Y1 = H.extent()
PX0, PY0 = 44.0, 46.0           # where the west and north edges of the drawing fall on the sheet
def W(p): return (PX0 + (p[0] - X0) * ESC, PY0 + (Y1 - p[1]) * ESC)
def Wl(pts): return [W(p) for p in pts]

ROOM_NUM = {r["name"]: i + 1 for i, r in enumerate(H.rooms)}
LABEL_AT = {"Estar y cocina": (1.6, 1.85), "Baño": (6.2, 3.4), "Dormitorio": (8.35, 1.95), "Galería": (2.2, -1.25)}


def room_of_opening(o):
    """Rooms on each side of an opening: the code tag goes on the inside."""
    m = H.at(o["wall"], (o["s0"] + o["s1"]) / 2)
    for side in (1, -1):
        q = H.at(o["wall"], (o["s0"] + o["s1"]) / 2, side * 0.3)
        for r in H.rooms:
            if not r["open"] and inside(q, r["poly"]):
                return r, q
    return None, add(m, mul(o["wall"]["n"], 0.3))


def draw_walls(h, fill=NEGRO, dash=None, ancho=PEN_T):
    for w in H.walls.values():
        for pc in w["pieces"]:
            h.poli(Wl(pc), ancho, color=NEGRO, fill=fill, dash=dash)


def draw_openings(h):
    for o in H.openings:
        for kind, pts in H.opening_symbol(o):
            if kind == "arc":
                c, r, p, q = pts
                P, Q = W(p), W(q)
                cr = (P[0] - W(c)[0]) * (Q[1] - W(c)[1]) - (P[1] - W(c)[1]) * (Q[0] - W(c)[0])
                h.w(f'<path d="M{P[0]:.2f},{P[1]:.2f} A{r * ESC:.2f},{r * ESC:.2f} 0 0 {1 if cr > 0 else 0} {Q[0]:.2f},{Q[1]:.2f}" fill="none" stroke="{NEGRO}" stroke-width="{PEN_F}"/>')
            elif kind == "leaf":
                h.linea(W(pts[0]), W(pts[1]), PEN_M)
            elif len(pts) == 2:
                h.linea(W(pts[0]), W(pts[1]), PEN_T if kind == "line" else PEN_F, color=NEGRO if kind != "dash" else GRIS_M, dash="0.8 0.5" if kind == "dash" else None)
            else:
                h.poli(Wl(pts), PEN_F, fill="white")


def draw_furniture(h):
    for f in H.furniture:
        if f["kind"] == "caja" and f["w"] < 0.2:      # posts of the gallery: solid
            h.poli(Wl(f["poly"]), PEN_T, fill=NEGRO)
        elif f["round"]:
            c = W(f["c"])
            h.w(f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{f["w"] / 2 * ESC:.2f}" fill="none" stroke="{GRIS_M}" stroke-width="{PEN_T}"/>')
        else:
            h.poli(Wl(f["poly"]), PEN_T, color=GRIS_M, dash="1.2 0.8" if f["rug"] else None)
            if f["kind"] == "cama":                     # pillows at the head, across the bed
                hd = add(f["c"], mul(f["front"], -f["d"] / 2 + 0.35))
                h.linea(W(add(hd, mul(f["across"], -f["w"] / 2))), W(add(hd, mul(f["across"], f["w"] / 2))), PEN_F, color=GRIS_M)
            if f["kind"] in ("mesada", "isla"):        # worktop edge
                e = add(f["c"], mul(f["front"], f["d"] / 2 - 0.04))
                h.linea(W(add(e, mul(f["across"], -f["w"] / 2))), W(add(e, mul(f["across"], f["w"] / 2))), PEN_F, color=GRIS_M)


def draw_steps(h):
    for e in H.data.get("exterior", {}).get("escalones", []):
        b = math.radians(e["baja_hacia"]); down, across = (math.sin(b), math.cos(b)), (math.cos(b), -math.sin(b))
        for i in range(e.get("cantidad", 1)):
            p0 = add(tuple(e["desde"]), mul(down, i * e["huella"]))
            p1 = add(p0, mul(down, e["huella"]))
            h.poli(Wl([add(p0, mul(across, -e["ancho"] / 2)), add(p0, mul(across, e["ancho"] / 2)),
                       add(p1, mul(across, e["ancho"] / 2)), add(p1, mul(across, -e["ancho"] / 2))]), PEN_T, fill="white")


def chain_h(h, xs, y_obj, y_line, total_label=None, y_total=None):
    pts = [(W((x, y_obj))[0], W((x, y_obj))[1]) for x in xs]
    cadena_h(h, pts, W((0, y_line))[1], [num(b - a) for a, b in zip(xs, xs[1:])])
    if total_label is not None:
        cadena_h(h, [pts[0], pts[-1]], W((0, y_total))[1], [total_label])


def chain_v(h, ys, x_obj, x_line, total_label=None, x_total=None):
    pts = [(W((x_obj, y))[1], W((x_obj, y))[0]) for y in ys]
    cadena_v(h, pts, W((x_line, 0))[0], [num(b - a) for a, b in zip(ys, ys[1:])])
    if total_label is not None:
        cadena_v(h, [pts[0], pts[-1]], W((x_total, 0))[0], [total_label])


def opening_stops(wall_id, origin_axis):
    """Edges of the openings of a wall, as coordinates on one axis ('x' or 'y'), sorted."""
    w = H.walls[wall_id]; k = 0 if origin_axis == "x" else 1
    v = []
    for o in H.openings:
        if o["wall"] is w:
            v += [H.at(w, o["s0"])[k], H.at(w, o["s1"])[k]]
    return sorted(v)


# =====================================================================
# Sheet 1: plan
# =====================================================================
def lamina_planta():
    h = Hoja()
    for r in H.rooms:
        if r["open"]:
            h.poli(Wl(r["poly"]), PEN_F, color=GRIS_M, fill="url(#deck)")
    draw_steps(h)
    draw_furniture(h)
    draw_walls(h)
    draw_openings(h)
    for t in H.roofs:                                   # roof projection, dashed
        h.poli(Wl(t["outline"]), PEN_T, color=GRIS, dash="2 1")
    # room labels: number, name, net area and level
    for r in H.rooms:
        q = W(LABEL_AT.get(r["name"], centroid(r["net"])))
        sub_ = f'{num(r["net_m2"])} m²' + (' semicub.' if r["open"] else '') + ' · NPT ±0,00'
        rotulo_local(h, q, ROOM_NUM[r["name"]], r["name"].upper(), sub_)
    # opening tags
    for o in H.openings:
        r, q = room_of_opening(o)
        c = W(H.opening_label_point(o, q))
        h.w(f'<rect x="{c[0] - 4.2:.2f}" y="{c[1] - 1.8:.2f}" width="8.4" height="3.6" fill="white" stroke="{NEGRO}" stroke-width="{PEN_T}"/>')
        h.texto(c, o["code"], 1.9, base="central", peso=700)
    # dimensions: south (M1 and the gallery), north (M3), west (M4), and the bedroom walls
    gy = min(p[1] for r in H.rooms for p in r["poly"])
    ey = min(p[1] for t in H.roofs for p in t["outline"])          # below the eaves, so no text sits on the roof line
    chain_h(h, [0.0] + opening_stops("M1", "x") + [7.2], gy, ey - 0.45, "7,20", ey - 0.85)
    xs = sorted([0.0, 5.2, 7.2] + opening_stops("M3", "x"))
    chain_h(h, xs, 5.0, 5.0 + 1.05, None)
    cadena_h(h, [W((0, 5.0)), W((10.917, 0.79))], W((0, 5.0 + 1.45))[1], ["10,92 total"])
    chain_v(h, [gy, 0.0] + opening_stops("M4", "y") + [5.0], 0.0, -1.05, num(5.0 - gy) + " total", -1.45)
    for wid, side in (("M7", -1), ("M8", -1), ("M9", 1)):
        w = H.walls[wid]
        cota(h, W(w["a"]), W(w["b"]), side * 9.0, num(w["L"]))
    # levels, north, notes, scale
    t = H.data.get("exterior", {}).get("terreno", {})
    simbolo_nivel(h, W((3.55, 2.25)), "±0,00 (NPT)")
    if t:
        simbolo_nivel(h, W((8.3, -1.6)), f"N.T.N. {num(t['z']).replace('-', '−')}")
    norte(h, 262, 40)
    barra(h, 30, 277, ESC, 5)
    notas(h, 30, 266, ['Planta cortada a +1,20 m sobre NPT. Muros cortados en negro; proyección de techos en trazos; mobiliario en línea gris.',
                       'Ventana V-04: alta (antepecho 1,75), en trazos. Las cotas prevalecen sobre las medidas a escala. Verificar en obra.'])
    tablas_planta(h, 288, 22)
    rotulo(h, OBRA, SUBT, "Planta general", "1:50", 1, TOTAL, FECHA)
    return h


def tablas_planta(h, x, y):
    titulo_seccion(h, x, y, "PLANILLA DE LOCALES")
    cols = [("Nº", 0, "start"), ("Local", 7, "start"), ("m²", 52, "end"), ("Piso", 56, "start"), ("Cielorraso", 86, "start")]
    filas = []
    for r in H.rooms:
        cielo = "sigue el techo" if r["ceiling"] == "techo" else ("cielo abierto" if r["open"] and r["ceiling"] == "techo" else f'plano h={num(r["ceiling"])}')
        if r["open"]:
            cielo = "bajo el techo"
        filas.append([str(ROOM_NUM[r["name"]]), r["name"], num(r["net_m2"]), r["floor"], cielo])
    y = tabla(h, x, y + 7, cols, filas, ancho=118, alto=4.6, tam=1.9)
    y = notas(h, x, y + 4, ["Superficies netas (interior de muros). El número de cada local es el del círculo en la planta."])
    y += 6
    titulo_seccion(h, x, y, "PLANILLA DE ABERTURAS")
    cols = [("ID", 0, "start"), ("Tipo", 10, "start"), ("Ancho x Alto", 40, "start"), ("Antep.", 64, "start"), ("Local", 78, "start")]
    filas = []
    for o in sorted(H.openings, key=lambda o: (o["code"][0] != "P", o["code"])):
        r, _ = room_of_opening(o)
        filas.append([o["code"], o["kind"].capitalize(), f'{num(o["width"])} x {num(o["height"])}', num(o["sill"]), r["name"] if r else "-"])
    y = tabla(h, x, y + 7, cols, filas, ancho=118, alto=4.4, tam=1.9)
    y = notas(h, x, y + 4, ["Medidas en metros; antepecho sobre nivel de piso terminado (NPT)."])
    y += 6
    s = H.surfaces()
    titulo_seccion(h, x, y, "SUPERFICIES")
    cols = [("Categoría", 0, "start"), ("m²", 118, "end")]
    filas = [["Cubierta (cara exterior de muros)", num(s["cubierta"])],
             ["Semicubierta: galería (al 100 %)", num(s["semicubierta"])],
             (1, ["TOTAL", num(s["cubierta"] + s["semicubierta"])])]
    y = tabla(h, x, y + 7, cols, filas, ancho=118, alto=4.6, tam=1.9)
    notas(h, x, y + 4, ["Calculado desde planta.json. Aleros y galerías cuentan al 100 % como semicubierta."])


# =====================================================================
# Sheet 2: roof plan
# =====================================================================
def flecha_m(h, p, q):
    flecha(h, W(p), W(q))


def lamina_techos():
    h = Hoja()
    for t in sorted(H.roofs, key=lambda t: t["low"]):                # the lower roof first: the higher one covers it
        h.poli(Wl(t["outline"]), PEN_M, fill="url(#chapa)" if t["slope"] else "white")
    for w in H.walls.values():                                         # walls below, dashed
        h.poli(Wl(H.outline(w)), PEN_T, dash="2.2 1.2")
    for t in H.roofs:
        c = centroid(t["poly"])
        if t["kind"] == "un agua" and t["rises_to"] is not None:
            b = math.radians(t["rises_to"]); up = (math.sin(b), math.cos(b))
            span = max(dot(sub(p, c), up) for p in t["poly"]) - min(dot(sub(p, c), up) for p in t["poly"])
            hi = t["low"] + t["slope"] * span
            a_, b_ = add(c, mul(up, 1.4)), add(c, mul(up, -1.4))      # the arrow points downhill
            flecha_m(h, a_, b_)
            q = W(add(c, mul(up, 0)))
            h.texto((q[0] + 3, q[1]), f'pend. {round(t["slope"] * 100)} %', T_NOTA + 0.3, anc="start", peso=700)
            h.texto((W(c)[0], W((0, max(p[1] for p in t["outline"])))[1] + 4.5), f'{t["id"]} · borde bajo +{num(t["low"])} (cara inferior)', T_NOTA + 0.1, peso=700)
            h.texto((W(c)[0], W((0, min(p[1] for p in t["outline"])))[1] - 2.0), f'{t["id"]} · borde alto +{num(hi)} (cara inferior)', T_NOTA + 0.1, peso=700)
        else:
            q = W(c)
            h.texto(q, f'{t["id"]} · techo plano', T_NOTA + 0.3, peso=700)
            h.texto((q[0], q[1] + 3.6), f'+{num(t["low"])} cara inferior', T_NOTA + 0.1)
    # overall dimensions of the roofs
    t1 = H.roofs[0]
    xs = [p[0] for p in t1["outline"]]; ys = [p[1] for p in t1["outline"]]
    cadena_h(h, [W((min(xs), max(ys))), W((max(xs), max(ys)))], W((0, max(ys) + 1.1))[1], [num(max(xs) - min(xs)) + " techo T1"])
    cadena_v(h, [(W((min(xs), min(ys)))[1], W((min(xs), min(ys)))[0]), (W((min(xs), max(ys)))[1], W((min(xs), max(ys)))[0])],
             W((min(xs) - 1.1, 0))[0], [num(max(ys) - min(ys)) + " techo T1"])
    norte(h, 262, 40)
    barra(h, 30, 277, ESC, 5)
    notas(h, 30, 266, ["Techos: T1 a un agua, sube hacia el sur (la galería); T2 plano sobre el dormitorio. Muros debajo en trazos.",
                       "Alturas de la cara inferior sobre NPT ±0,00. Ubicación de desagües y bajadas [A CONFIRMAR]."])
    x, y = 288, 22
    titulo_seccion(h, x, y, "TECHOS")
    cols = [("ID", 0, "start"), ("Tipo", 10, "start"), ("Pend.", 40, "start"), ("Alto mín.", 56, "start"), ("Proyección m²", 118, "end")]
    filas = [[t["id"], t["kind"], f'{round(t["slope"] * 100)} %' if t["slope"] else "-", num(t["low"]), num(area(t["outline"]))] for t in H.roofs]
    tabla(h, x, y + 7, cols, filas, ancho=118, alto=4.6, tam=1.9)
    rotulo(h, OBRA, SUBT, "Planta de techos", "1:50", 2, TOTAL, FECHA)
    return h


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    paginas = [lamina_planta(), lamina_techos()]
    choques = sum(verificar(f"lámina {i + 1}", p) for i, p in enumerate(paginas))
    path = os.path.join(OUT, "planos.html")
    open(path, "w", encoding="utf-8").write(html(paginas, f"{OBRA} · planos"))
    s = H.surfaces()
    print(path)
    print("rooms: " + ", ".join("%s %.2f m2" % (r["name"], r["net_m2"]) for r in H.rooms))
    print(f"covered {s['cubierta']:.2f} m2, semi-covered {s['semicubierta']:.2f} m2, dimension clashes: {choques}")
    sys.exit(1 if choques else 0)
