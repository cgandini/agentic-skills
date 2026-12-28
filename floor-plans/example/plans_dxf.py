"""The plan of the example house as CAD, in real metres (1 unit = 1 m), from the same geometry as draw_plans.py.

    <python with ezdxf> plans_dxf.py [planta.json] [output folder]   ->  planos.dxf
    dxf2dwg -y planos.dxf -o planos.dwg && dwgread planos.dwg -O json -o /dev/null     (must end in SUCCESS)

Starts from templates/architecture-template.dxf: its A-* layers (pens), the ARQ text style, the ARQ50 and
ARQ100 dimension styles and the A3 layout with the title block, which is filled in here.
"""
import math
import os
import sys

import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from house import House, add, mul, num  # noqa: E402

SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "planta.json")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "salida")
TEMPLATE = os.path.join(os.path.dirname(HERE), "templates", "architecture-template.dxf")
H = House(SRC)
TXT = 0.10                      # text height in metres: 2 mm printed at 1:50

doc = ezdxf.readfile(TEMPLATE)
msp = doc.modelspace()
for e in list(msp):             # the template's reminder text
    msp.delete_entity(e)


def line(p, q, layer):
    msp.add_line(p, q, dxfattribs={"layer": layer})


def poly(pts, layer, close=True):
    msp.add_lwpolyline(pts, close=close, dxfattribs={"layer": layer})


def text(p, s, layer="A-TEXTO", h=TXT, align=TA.MIDDLE_CENTER):
    msp.add_text(s, height=h, dxfattribs={"layer": layer, "style": "ARQ"}).set_placement(p, align=align)


def dim(p0, p1, dist, label=None):
    """Aligned dimension; dist > 0 = to the left of p0 -> p1. Text always readable from below or the right."""
    if p1[0] - p0[0] < -1e-6 or (abs(p1[0] - p0[0]) <= 1e-6 and p1[1] < p0[1]):
        p0, p1, dist = p1, p0, -dist
    d = msp.add_aligned_dim(p1=p0, p2=p1, distance=dist, dimstyle="ARQ50", dxfattribs={"layer": "A-COTA"})
    if label:
        d.dimension.dxf.text = label
    d.render()


# walls: outline on A-MURO, solid hatch on A-MURO-RELLENO
for w in H.walls.values():
    for pc in w["pieces"]:
        poly(pc, "A-MURO")
        msp.add_hatch(color=256, dxfattribs={"layer": "A-MURO-RELLENO"}).paths.add_polyline_path(pc, is_closed=True)

# openings
for o in H.openings:
    for kind, pts in H.opening_symbol(o):
        if kind == "arc":
            c, r, p, q = pts
            a0, a1 = (math.degrees(math.atan2(v[1] - c[1], v[0] - c[0])) for v in (p, q))
            if (a1 - a0) % 360 > 180:
                a0, a1 = a1, a0
            msp.add_arc(c, r, a0, a1, dxfattribs={"layer": "A-ABERTURA"})
        elif len(pts) == 2:
            line(pts[0], pts[1], "A-ABERTURA-ALTA" if kind == "dash" else "A-ABERTURA")
        else:
            poly(pts, "A-ABERTURA")
    side = 1 if o["side"] == "izquierda" else -1
    text(H.opening_label_point(o, H.at(o["wall"], (o["s0"] + o["s1"]) / 2, 0.3 * side)), o["code"], "A-CODIGO", 0.08)

# furniture, open rooms, roofs
for f in H.furniture:
    if f["round"]:
        msp.add_circle(f["c"], f["w"] / 2, dxfattribs={"layer": "A-MUEBLE"})
    else:
        poly(f["poly"], "A-MUEBLE")
for r in H.rooms:
    if r["open"]:
        poly(r["poly"], "A-PLATAFORMA")
for t in H.roofs:
    poly(t["outline"], "A-TECHO-PROY")

# room labels
LABEL_AT = {"Estar y cocina": (1.6, 1.85), "Baño": (6.2, 3.4), "Dormitorio": (8.35, 1.95), "Galería": (2.2, -1.25)}
for i, r in enumerate(H.rooms):
    c = LABEL_AT.get(r["name"]) or r["net"][0]
    msp.add_circle(add(c, (0, 0.32)), 0.12, dxfattribs={"layer": "A-LOCAL"})
    text(add(c, (0, 0.32)), str(i + 1), "A-LOCAL", 0.10)
    text(c, r["name"].upper(), "A-LOCAL", 0.12)
    text(add(c, (0, -0.2)), f"{num(r['net_m2'])} m2 · NPT +-0,00", "A-LOCAL", 0.08)

# dimensions: the four outer walls of the main block, the bedroom, and the gallery depth
for wid, d in (("M1", -1.4), ("M3", -0.9), ("M4", -0.9), ("M7", -0.7), ("M8", -0.7), ("M9", 0.7)):
    w = H.walls[wid]
    dim(w["a"], w["b"], d)
gy = min(p[1] for r in H.rooms for p in r["poly"])
dim((0, gy), (0, 0), 1.6, num(-gy) + " galería")

# title block in the A3 layout
lay = doc.layouts.get("A3")
fill = {"<NOMBRE DE LA OBRA>": H.name.upper(), "<parcela / localidad / provincia>": "Casa inventada (ejemplo)",
        "<a completar>": "-", "<estudio / profesional / matricula>": "-", "<PLANTA / VISTAS / CORTES>": "PLANTA GENERAL",
        "1:100": "1:50", "<dd/mm/aaaa>": "28/12/2026", "<N> de <T>": "1 de 1"}
s = H.surfaces()
for e in lay.query("TEXT"):
    if e.dxf.text in fill:
        e.dxf.text = fill[e.dxf.text]
    elif e.dxf.text.startswith("Cubierta:"):
        e.dxf.text = f"Cubierta: {num(s['cubierta'])} m2   Semicubierta (100%): {num(s['semicubierta'])} m2"
for vp in lay.query("VIEWPORT"):            # 1:50 on A3: 1 m = 20 mm of paper
    if vp.dxf.id != 1:
        x0, y0, x1, y1 = H.extent()
        vp.dxf.view_center_point = ((x0 + x1) / 2, (y0 + y1) / 2)
        vp.dxf.view_height = vp.dxf.height / 20.0

os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "planos.dxf")
errors = len(doc.audit().errors)
doc.saveas(path)
print(path, len(msp), "entities,", errors, "audit errors")
sys.exit(1 if errors else 0)
