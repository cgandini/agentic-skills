"""Reads a planta.json (the same format plan-to-walkthrough builds its 3D model from) and turns it into
2D geometry in metres: solid wall pieces cut at the openings, opening symbols, furniture outlines,
net room polygons and areas, and roof outlines with their eaves. draw_plans.py (SVG sheets) and
plans_dxf.py (CAD) both draw from here, so the PDF and the DXF always match.

Axes: metres, +X east, +Y north. Bearings: compass degrees, 0 = north, 90 = east.
"""
import json
import math
import os

# Usual sizes [width, depth] of each furniture type, when planta.json gives none (same as plan-to-walkthrough).
SIZES = {"cama": (1.60, 2.05), "mesa de luz": (0.45, 0.40), "mesa": (1.60, 0.90), "silla": (0.45, 0.50), "sofa": (2.10, 0.90),
         "sillon": (0.85, 0.85), "mesada": (2.40, 0.60), "isla": (1.80, 0.90), "placard": (1.80, 0.60), "escritorio": (1.20, 0.60),
         "estante": (0.90, 0.35), "vanitory": (0.80, 0.45), "inodoro": (0.38, 0.68), "bidet": (0.36, 0.56), "ducha": (0.90, 0.90),
         "caja": (0.50, 0.50), "cilindro": (0.50, 0.50)}


def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def mul(a, k): return (a[0] * k, a[1] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1]
def length(a): return math.hypot(a[0], a[1])
def unit(a): L = length(a); return (a[0] / L, a[1] / L)
def left(u): return (-u[1], u[0])
def num(v): return f"{v:.2f}".replace(".", ",")          # Argentine sheets: decimal comma, 2 decimals


def area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2


def signed(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))) / 2


def centroid(poly):
    A = signed(poly)
    cx = sum((poly[i][0] + poly[(i + 1) % len(poly)][0]) * (poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]) for i in range(len(poly)))
    cy = sum((poly[i][1] + poly[(i + 1) % len(poly)][1]) * (poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]) for i in range(len(poly)))
    return (cx / (6 * A), cy / (6 * A))


def offset(poly, dists):
    """Mitred offset of a simple polygon. dists[i] moves edge i (poly[i] -> poly[i+1]) outward (positive) or inward."""
    ccw = signed(poly) > 0
    lines = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        u = unit(sub(b, a))
        out = (u[1], -u[0]) if ccw else (-u[1], u[0])
        lines.append((add(a, mul(out, dists[i])), u))
    res = []
    for i in range(len(poly)):
        (p, u), (q, v) = lines[i - 1], lines[i]
        den = u[0] * v[1] - u[1] * v[0]
        if abs(den) < 1e-9:
            res.append(q)
            continue
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
        res.append(add(p, mul(u, t)))
    return res


def inside(p, poly):
    c = False
    for i in range(len(poly)):
        a, b = poly[i], poly[i - 1]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
            c = not c
    return c


def on_segment(p, a, b, tol=0.02):
    ab = sub(b, a); L = length(ab)
    t = dot(sub(p, a), ab) / (L * L)
    return -tol / L <= t <= 1 + tol / L and length(sub(add(a, mul(ab, t)), p)) < tol


class House:
    def __init__(self, path):
        self.dir = os.path.dirname(os.path.abspath(path))
        self.data = json.load(open(path, encoding="utf-8"))
        self.name = self.data.get("proyecto", "Proyecto")
        self.walls = {w["id"]: self._wall(w) for w in self.data["muros"]}
        self.openings = [self._opening(o) for o in self.data["aberturas"]]
        for w in self.walls.values():
            w["pieces"] = self._pieces(w)
        self.rooms = [self._room(r) for r in self.data["ambientes"]]
        self.furniture = [self._furniture(f) for f in self.data.get("muebles", []) if not f.get("con_techo")]
        self.roofs = [self._roof(t) for t in self.data.get("techo", [])]

    # ---- walls
    def _wall(self, w):
        a, b = tuple(w["a"]), tuple(w["b"])
        u = unit(sub(b, a))
        return dict(id=w["id"], a=a, b=b, t=w["espesor"], u=u, n=left(u), L=length(sub(b, a)))

    def _end_ext(self, w, p):
        """How far a wall runs past its end point p: half the thickness of a wall that meets it there at a corner, 0 at a T."""
        ext = 0.0
        for o in self.walls.values():
            if o is w:
                continue
            if length(sub(o["a"], p)) < 1e-3 or length(sub(o["b"], p)) < 1e-3:
                ext = max(ext, o["t"] / 2)
        return ext

    def _pieces(self, w):
        """Solid stretches of the wall, as polygons, between its openings."""
        ops = sorted((o for o in self.openings if o["wall"] is w), key=lambda o: o["s0"])
        cuts = [-self._end_ext(w, w["a"])]
        for o in ops:
            cuts += [o["s0"], o["s1"]]
        cuts.append(w["L"] + self._end_ext(w, w["b"]))
        res = []
        for s0, s1 in zip(cuts[::2], cuts[1::2]):
            if s1 - s0 > 1e-4:
                res.append(self.band(w, s0, s1, -w["t"] / 2, w["t"] / 2))
        return res

    def outline(self, w):
        """The whole wall as one polygon, openings ignored (for walls seen under a roof)."""
        return self.band(w, -self._end_ext(w, w["a"]), w["L"] + self._end_ext(w, w["b"]), -w["t"] / 2, w["t"] / 2)

    def at(self, w, s, off=0.0):
        """Point at distance s along the wall axis from a, moved off metres to its left (looking from a to b)."""
        return add(add(w["a"], mul(w["u"], s)), mul(w["n"], off))

    def band(self, w, s0, s1, o0, o1):
        return [self.at(w, s0, o0), self.at(w, s1, o0), self.at(w, s1, o1), self.at(w, s0, o1)]

    # ---- openings
    def _opening(self, o):
        w = self.walls[o["muro"]]
        s0, s1 = o["centro"] - o["ancho"] / 2, o["centro"] + o["ancho"] / 2
        return dict(code=o["codigo"], kind=o["tipo"], wall=w, s0=s0, s1=s1, width=o["ancho"], height=o["alto"],
                    sill=o.get("antepecho", 0.0), hinge=o.get("bisagra", "a"), side=o.get("abre_hacia", "izquierda"),
                    slides_to=o.get("corre_hacia", "a"), raw=o)

    def opening_symbol(self, o):
        """Lines of the opening in plan: list of (kind, points). kind: 'line', 'thin', 'dash', 'arc' (center, radius, p_from, p_to)."""
        w, t = o["wall"], o["wall"]["t"]
        h = t / 2
        L = [("line", [self.at(w, o["s0"], -h), self.at(w, o["s0"], h)]), ("line", [self.at(w, o["s1"], -h), self.at(w, o["s1"], h)])]
        if o["kind"] == "puerta":
            side = 1 if o["side"] == "izquierda" else -1
            sh, so = (o["s0"], o["s1"]) if o["hinge"] == "a" else (o["s1"], o["s0"])
            hinge = self.at(w, sh, side * h)
            tip = add(hinge, mul(w["n"], side * o["width"]))
            L += [("leaf", [hinge, tip]), ("arc", [hinge, o["width"], tip, self.at(w, so, side * h)])]
        elif o["kind"] == "corrediza":
            m = (o["s0"] + o["s1"]) / 2
            L += [("thin", self.band(w, o["s0"], m + 0.04, -0.035, 0.005)), ("thin", self.band(w, m - 0.04, o["s1"], -0.005, 0.035))]
        elif o["kind"] in ("ventana", "paño fijo"):
            k = "dash" if o["sill"] >= 1.5 else "thin"       # high windows: dashed, as seen from below the cut
            L += [(k, [self.at(w, o["s0"], -h), self.at(w, o["s1"], -h)]), (k, [self.at(w, o["s0"], h), self.at(w, o["s1"], h)]),
                  ("thin", [self.at(w, o["s0"], 0), self.at(w, o["s1"], 0)])]
        return L

    def opening_label_point(self, o, inside):
        """Where the code of an opening goes: 0.45 m off the wall, on the side of the point 'inside'."""
        w = o["wall"]
        m = self.at(w, (o["s0"] + o["s1"]) / 2)
        side = 1 if dot(sub(inside, m), w["n"]) > 0 else -1
        return self.at(w, (o["s0"] + o["s1"]) / 2, side * (w["t"] / 2 + 0.42))

    # ---- rooms
    def _wall_on(self, a, b):
        for w in self.walls.values():
            if on_segment(a, w["a"], w["b"]) and on_segment(b, w["a"], w["b"]):
                return w
        return None

    def _wall_along(self, a, b, tol=0.02):
        """A wall on the same line as the edge a-b that overlaps it, even partly."""
        u = unit(sub(b, a)); n = left(u); L = length(sub(b, a))
        for w in self.walls.values():
            if all(abs(dot(sub(p, a), n)) < tol for p in (w["a"], w["b"])):
                t0, t1 = sorted(dot(sub(p, a), u) for p in (w["a"], w["b"]))
                if min(t1, L) - max(t0, 0) > tol:
                    return w
        return None

    def _room(self, r):
        P = [tuple(p) for p in r["poligono"]]
        half = []
        for i in range(len(P)):
            w = self._wall_on(P[i], P[(i + 1) % len(P)])
            half.append(w["t"] / 2 if w else 0.0)
        net = offset(P, [-d for d in half])
        gross = offset(P, half)
        return dict(name=r["nombre"], poly=P, net=net, gross=gross, net_m2=area(net), gross_m2=area(gross),
                    open=bool(r.get("abierto")), floor=r.get("piso", ""), ceiling=r.get("cielo", "techo"))

    # ---- furniture
    def _furniture(self, f):
        tipo = f["tipo"]
        w, d = (f["medidas"][0], f["medidas"][1]) if f.get("medidas") else SIZES.get(tipo, (0.5, 0.5))
        b = math.radians(f.get("frente", 0))
        front, across = (math.sin(b), math.cos(b)), (math.cos(b), -math.sin(b))
        c = tuple(f["centro"])
        poly = [add(add(c, mul(across, sx * w / 2)), mul(front, sy * d / 2)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return dict(id=f.get("id", tipo), kind=tipo, poly=poly, c=c, front=front, across=across, w=w, d=d,
                    round=tipo == "cilindro", rug=bool(f.get("medidas")) and isinstance(f["medidas"][2], (int, float)) and f["medidas"][2] <= 0.03)

    # ---- roofs
    def _roof(self, t):
        P = [tuple(p) for p in t["poligono"]]
        al = t.get("alero", 0)
        al = [al] * len(P) if not isinstance(al, list) else al
        eave = []
        for i in range(len(P)):
            w = self._wall_along(P[i], P[(i + 1) % len(P)])
            half = w["t"] / 2 if w else 0.0
            eave.append(half + al[i] if al[i] is not None else 0.0)   # null: ends on the axis, against another roof or wall
        slope = t.get("pendiente")
        kind = t.get("tipo") or ("un agua" if slope else "plano")
        return dict(id=t["id"], poly=P, outline=offset(P, eave), kind=kind, slope=slope, rises_to=t.get("sube_hacia"), low=t["alto"])

    # ---- totals
    def surfaces(self, step=0.02):
        """Covered: closed rooms up to the outer face of their walls. Semi-covered: under a roof (eaves and
        galleries at 100 %) and not covered. Counted on a 2 cm grid, so shared walls and overlaps count once."""
        closed = [r["gross"] for r in self.rooms if not r["open"]]
        roofs = [t["outline"] for t in self.roofs] + [r["gross"] for r in self.rooms if r["open"]]
        x0, y0, x1, y1 = self.extent()
        cub = semi = 0
        y = y0 + step / 2
        while y < y1:
            x = x0 + step / 2
            while x < x1:
                if any(inside((x, y), p) for p in closed):
                    cub += 1
                elif any(inside((x, y), p) for p in roofs):
                    semi += 1
                x += step
            y += step
        return dict(cubierta=cub * step * step, semicubierta=semi * step * step)

    def extent(self):
        pts = [p for w in self.walls.values() for pc in w["pieces"] for p in pc] + [p for r in self.roofs for p in r["outline"]]
        pts += [p for r in self.rooms for p in r["poly"]]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)
