"""Shot planner: turns the shots of a recorrido.json into per-frame camera poses and checks the limits.

Generic (numpy only, no bpy). Project data lives in the JSON; see "tomas" and "limites" there.

    python3 camara.py recorrido.json            table per shot, exit code 1 if any limit is broken
    python3 camara.py recorrido.json --json x   also writes the table as JSON

How a shot is built
  path     C2 cubic spline through "puntos", travelled by arc length. On foot, z = floor under the camera
           (suelo.npz, measured by previa.py --suelo) smoothed along the path + eye height.
  time     eased speed (quintic ramps) with a flat cruise. The duration is DERIVED from path length, speed and
           turning; if it does not fit in the maximum the shot fails, it is never squeezed.
  view     "mirar" keys: {"en": 0..1 of the shot, "punto": [x, y, z]} or {"en", "rumbo", "cabeceo"} (degrees,
           compass: 0 = +Y, 90 = +X). Directions are blended, not targets, so a close target cannot spike.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys

try:
    import numpy as np
except ImportError:
    sys.exit(f"{sys.executable} has no numpy. Use a Python that has numpy and Pillow, e.g. /opt/homebrew/bin/python3 "
             "(macOS's own /usr/bin/python3 has neither).")


# ------------------------------------------------------------------ input
def cargar(ruta: str) -> dict:
    with open(ruta, encoding="utf-8") as f:
        proy = json.load(f)
    proy["_dir"] = os.path.dirname(os.path.abspath(ruta))
    proy["_suelo"] = None
    fs = proy.get("suelo")
    if fs and os.path.exists(os.path.join(proy["_dir"], fs)):
        d = np.load(os.path.join(proy["_dir"], fs))
        proy["_suelo"] = (float(d["x0"]), float(d["y0"]), float(d["paso"]), d["z"])
    return proy


def limites(proy: dict, toma: dict) -> dict:
    return {**proy["limites"]["comun"], **proy["limites"][toma["tipo"]], **toma.get("limites", {})}


def altura_suelo(proy: dict, x, y) -> np.ndarray:
    """Bilinear floor height at (x, y); falls back to "suelo_z" where there is no measurement."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    base = np.full(x.shape, float(proy.get("suelo_z", 0.0)))
    if proy["_suelo"] is None:
        return base
    x0, y0, h, z = proy["_suelo"]
    gx, gy = (x - x0) / h, (y - y0) / h
    ok = (gx >= 0) & (gy >= 0) & (gx < z.shape[1] - 1) & (gy < z.shape[0] - 1)
    i, j = np.clip(gx.astype(int), 0, z.shape[1] - 2), np.clip(gy.astype(int), 0, z.shape[0] - 2)
    a, b = gx - i, gy - j
    v = (z[j, i] * (1 - a) * (1 - b) + z[j, i + 1] * a * (1 - b) + z[j + 1, i] * (1 - a) * b + z[j + 1, i + 1] * a * b)
    return np.where(ok & np.isfinite(v), v, base)


def suelo_medido(proy: dict, x, y) -> bool:
    """False when the path leaves the measured area (the floor must be measured again after moving a shot)."""
    if proy["_suelo"] is None:
        return True
    x0, y0, h, z = proy["_suelo"]
    return bool(np.min(x) >= x0 and np.min(y) >= y0 and np.max(x) < x0 + h * (z.shape[1] - 1) and np.max(y) < y0 + h * (z.shape[0] - 1))


def dentro(pol, x, y) -> np.ndarray:
    """Points inside a polygon (even-odd rule)."""
    p = np.asarray(pol, float)
    r = np.zeros(np.shape(x), bool)
    for (x1, y1), (x2, y2) in zip(p, np.roll(p, -1, axis=0)):
        cruza = (y1 > y) != (y2 > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            r ^= cruza & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
    return r


# ------------------------------------------------------------------ curves
def spline(t: np.ndarray, p: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Natural cubic spline (C2) through p at parameters t, evaluated at q."""
    n = len(t)
    if n == 2:
        k = ((q - t[0]) / (t[1] - t[0]))[:, None]
        return p[0] * (1 - k) + p[1] * k
    h, d = np.diff(t), np.diff(p, axis=0) / np.diff(t)[:, None]
    A, B = np.eye(n), np.zeros_like(p)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        B[i] = 6 * (d[i] - d[i - 1])
    m = np.linalg.solve(A, B)
    i = np.clip(np.searchsorted(t, q, side="right") - 1, 0, n - 2)
    hi, a, b = h[i][:, None], (t[i + 1] - q)[:, None], (q - t[i])[:, None]
    return (m[i] * a**3 + m[i + 1] * b**3) / (6 * hi) + (p[i] / hi - m[i] * hi / 6) * a + (p[i + 1] / hi - m[i + 1] * hi / 6) * b


def suavizar(v: np.ndarray, paso: float, sigma: float) -> np.ndarray:
    """Gaussian smoothing with held ends."""
    if sigma <= 0 or len(v) < 3:
        return v
    r = max(1, int(math.ceil(3 * sigma / paso)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) * paso / sigma) ** 2)
    return np.convolve(np.pad(v, r, mode="edge"), k / k.sum(), mode="valid")


def suave3(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def curva(proy: dict, toma: dict) -> tuple[np.ndarray, np.ndarray]:
    """Dense path (M, 3) and its arc length."""
    lim = limites(proy, toma)
    pts = toma["puntos"]
    xy = np.array([p[:2] for p in pts], float)
    con_z = all(len(p) == 3 for p in pts)
    p = np.array(pts, float) if con_z else xy
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    d = spline(t, p, np.linspace(0, t[-1], 3001))
    if not con_z:
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))]
        u = np.linspace(0, s[-1], 3001)
        d = np.column_stack([np.interp(u, s, d[:, k]) for k in range(2)])
        z = suavizar(altura_suelo(proy, d[:, 0], d[:, 1]), u[1] - u[0], lim["suavizado_suelo"])
        d = np.column_stack([d, z + lim["ojos"]])
    return d, np.r_[0, np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))]


def avance(t: np.ndarray, T: float, ta: float) -> np.ndarray:
    """Fraction of the path travelled at time t: quintic speed ramps of ta seconds, constant cruise between."""
    def sube(x):                                    # integral of the quintic smoothstep
        x = np.clip(x, 0, 1)
        return x**6 - 3 * x**5 + 2.5 * x**4
    total = T - ta
    medio = np.clip(t - ta, 0, T - 2 * ta)
    return (ta * sube(t / ta) + medio + ta * (0.5 - sube((T - t) / ta)) * (t > T - ta)) / total


# ------------------------------------------------------------------ view
def _direccion(clave: dict, pos: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if "punto" in clave:
        d = np.asarray(clave["punto"], float) - pos
        return (np.unwrap(np.arctan2(d[:, 0], d[:, 1])),
                np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))
    n = len(pos)
    return np.full(n, math.radians(clave["rumbo"])), np.full(n, math.radians(clave["cabeceo"]))


def vista(toma: dict, lim: dict, pos: np.ndarray, u: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    """Compass heading and pitch per frame, in radians, unwrapped."""
    claves = sorted(toma["mirar"], key=lambda k: k.get("en", 0.0))
    dirs = [_direccion(k, pos) for k in claves]
    for i in range(1, len(dirs)):                   # shortest way round between consecutive keys
        c = np.argmin(np.abs(u - 0.5 * (claves[i - 1].get("en", 0) + claves[i].get("en", 1))))
        giro = round((dirs[i - 1][0][c] - dirs[i][0][c]) / (2 * math.pi)) * 2 * math.pi
        dirs[i] = (dirs[i][0] + giro, dirs[i][1])
    rumbo, cab = dirs[0]
    for i in range(1, len(dirs)):
        a, b = claves[i - 1].get("en", 0.0), claves[i].get("en", 1.0)
        w = suave3((u - a) / max(1e-6, b - a))
        rumbo, cab = rumbo * (1 - w) + dirs[i][0] * w, cab * (1 - w) + dirs[i][1] * w
    return suavizar(rumbo, dt, lim["suavizado_vista"]), suavizar(cab, dt, lim["suavizado_vista"])


def matriz(rumbo: float, cab: float) -> np.ndarray:
    """Camera to world rotation (camera looks at -Z, up is +Y), never any roll."""
    rx, rz = math.pi / 2 + cab, -rumbo
    cx, sx, cz, sz = math.cos(rx), math.sin(rx), math.cos(rz), math.sin(rz)
    return np.array([[cz, -sz * cx, sz * sx], [sz, cz * cx, -cz * sx], [0, sx, cx]])


# ------------------------------------------------------------------ shot
def _muestrear(proy, toma, lim, d, s, T, ta) -> dict:
    fps = proy["fps"]
    n = int(round(T * fps))
    t = np.linspace(0, T, n)
    q = avance(t, T, ta) * s[-1]
    pos = np.column_stack([np.interp(q, s, d[:, k]) for k in range(3)])
    dt = t[1] - t[0]
    rumbo, cab = vista(toma, lim, pos, t / T, dt)
    R = np.array([matriz(a, b) for a, b in zip(rumbo, cab)])
    cosang = (np.einsum("nij,nij->n", R[:-1], R[1:]) - 1) / 2
    giro = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
    vel = np.linalg.norm(np.diff(pos, axis=0), axis=1) / dt
    return dict(n=n, dur=n / fps, t=t, pos=pos, rumbo=rumbo, cab=cab, vel=vel, giro=giro / dt, giro_total=float(giro.sum()),
                acel=np.abs(np.diff(vel)) / dt)


def planear_toma(proy: dict, toma: dict) -> dict:
    lim, fps = limites(proy, toma), proy["fps"]
    d, s = curva(proy, toma)
    L = float(s[-1])
    en_cuarto = np.zeros(len(d), bool)
    if toma["tipo"] == "pie":
        for c in proy.get("cuartos", []):
            en_cuarto |= dentro(c["poligono"], d[:, 0], d[:, 1])
    tope = lim["vel_cuarto"] if en_cuarto.any() else lim.get("vel", math.inf)
    ta = toma.get("rampa", lim["rampa"])
    # On foot: a calm walk just under the limit. In the air there is no speed limit, so the length is chosen.
    crucero = toma.get("vel", 0.95 * tope if math.isfinite(tope) else L / (toma.get("dur", lim["dur_max"]) - ta))
    T = max(lim["dur_min"], L / crucero + ta, toma.get("dur", 0.0))
    for _ in range(12):                             # slow down until the turn fits
        m = _muestrear(proy, toma, lim, d, s, T, ta)
        exceso = m["giro"].max() / (0.97 * lim["giro"])
        if exceso <= 1.0:
            break
        T *= min(1.25, exceso * 1.01)
    m = _muestrear(proy, toma, lim, d, s, math.ceil(T * fps - 1e-4) / fps, ta)

    pos, malas = m["pos"], []
    vmax, vmed = float(m["vel"].max()), float(m["vel"].mean())
    def falla(cond, msg):
        if cond:
            malas.append(msg)
    falla(m["dur"] > lim["dur_max"] + 1e-6, f"needs {m['dur']:.1f} s > {lim['dur_max']} s: shorten or split")
    falla(m["dur"] < lim["dur_min"] - 1e-6, f"{m['dur']:.1f} s < {lim['dur_min']} s")
    falla(m["giro"].max() > lim["giro"], f"turn {m['giro'].max():.1f} > {lim['giro']} deg/s")
    falla(m["acel"].max() > lim["acel"], f"acceleration {m['acel'].max():.2f} > {lim['acel']} m/s2")
    rango = lim["lente_cuarto"] if en_cuarto.any() else lim["lente"]
    falla(not rango[0] <= toma["lente"] <= rango[1], f"lens {toma['lente']} outside {rango}")
    suelo = altura_suelo(proy, pos[:, 0], pos[:, 1])
    if toma["tipo"] == "pie":
        falla(vmax > tope + 1e-6, f"speed {vmax:.2f} > {tope} m/s")
        falla(m["giro_total"] > lim["giro_total"], f"accumulated turn {m['giro_total']:.0f} > {lim['giro_total']} deg")
        cab = np.degrees(m["cab"])
        falla(np.abs(cab).max() > lim["cabeceo"] + 1e-6, f"pitch {cab.min():.1f}..{cab.max():.1f} outside +-{lim['cabeceo']}")
        falla(not suelo_medido(proy, pos[:, 0], pos[:, 1]), "path leaves the measured floor: run previa.py --suelo again")
        desv = float(np.abs(pos[:, 2] - suelo - lim["ojos"]).max())
        falla(desv > lim["tolerancia_ojos"], f"eye height off by {desv:.2f} m")
    else:
        falla(vmax > lim["pico_sobre_media"] * vmed, f"speed peak {vmax / vmed:.2f}x its mean")
    # Signature of what the frames show: the poses, the lens and any per-shot setting meant for the project hook.
    otros = {k: v for k, v in sorted(toma.items()) if k not in ("id", "nombre", "puntos", "mirar", "dur", "rampa")}
    firma = hashlib.sha1(np.round(np.c_[pos, m["rumbo"], m["cab"]], 5).tobytes() + repr(otros).encode()).hexdigest()[:12]
    return dict(id=toma["id"], nombre=toma["nombre"], tipo=toma["tipo"], lente=toma["lente"], toma=toma, L=L, cuarto=bool(en_cuarto.any()),
                vmax=vmax, vmed=vmed, giro_max=float(m["giro"].max()), suelo=suelo, fallas=malas, firma=firma, **m)



# ------------------------------------------------------------------ one continuous take
def pchip(t: np.ndarray, y: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Monotone cubic (Fritsch-Carlson): goes through every key and never overshoots, so a path stays where it was drawn."""
    h, d = np.diff(t), np.diff(y) / np.diff(t)
    m = np.zeros(len(t))
    for i in range(1, len(t) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])
    i = np.clip(np.searchsorted(t, q, side="right") - 1, 0, len(t) - 2)
    x = (q - t[i]) / h[i]
    return ((1 + 2 * x) * (1 - x) ** 2 * y[i] + x * (1 - x) ** 2 * h[i] * m[i] + x * x * (3 - 2 * x) * y[i + 1] + x * x * (x - 1) * h[i] * m[i + 1])


def planear_continua(proy: dict, toma: dict) -> dict:
    """A whole tour in one take. "paradas" is a list of keys in order:
        {"dur": seconds from the previous key, "p": [x, y] or [x, y, z], "rumbo": degrees, "cabeceo": degrees, "lente": mm, "nombre": "..."}
    With [x, y] the camera is at eye height over the floor. "rumbo" is NOT wrapped: 180 -> 270 turns right, 180 -> -90 turns left.
    A key without "rumbo", "cabeceo" or "lente" does not constrain it. The camera never stops: put more seconds where there is more to see."""
    lim, fps = limites(proy, toma), proy["fps"]
    ks = toma["paradas"]
    tk = np.cumsum([k.get("dur", 0.0) for k in ks]).astype(float)
    T = math.ceil(tk[-1] * fps - 1e-4) / fps
    n = int(round(T * fps))
    t = np.linspace(0, T, n)
    dt = t[1] - t[0]

    def canal(f, sigma):
        q = [(a, f(k)) for a, k in zip(tk, ks) if f(k) is not None]
        a, v = np.array([x[0] for x in q]), np.array([x[1] for x in q], float)
        return suavizar(np.full(n, v[0]) if len(q) == 1 else pchip(a, v, np.clip(t, a[0], a[-1])), dt, sigma)
    sp, sv = lim.get("suavizado_paso", 0.45), lim.get("suavizado_vista", 0.5)
    x, y = canal(lambda k: k["p"][0], sp), canal(lambda k: k["p"][1], sp)
    piso = altura_suelo(proy, x, y)
    ojo = suavizar(piso, dt, 0.5) + lim["ojos"]
    libre = np.array([len(k["p"]) == 3 for k in ks])
    zk = [k["p"][2] if len(k["p"]) == 3 else float(altura_suelo(proy, *k["p"][:2])[0]) + lim["ojos"] for k in ks]
    z = pchip(tk, np.array(zk, float), t)
    i = np.clip(np.searchsorted(tk, t, side="right") - 1, 0, len(tk) - 2)
    a_pie = ~libre[i] & ~libre[i + 1]
    w = suavizar(a_pie.astype(float), dt, 0.3)
    z = suavizar(z * (1 - w) + ojo * w, dt, 0.3)
    pos = np.column_stack([x, y, z])
    rumbo, cab = np.radians(canal(lambda k: k.get("rumbo"), sv)), np.radians(canal(lambda k: k.get("cabeceo"), sv))
    lente = canal(lambda k: k.get("lente"), 0.6)
    R = np.array([matriz(a, b) for a, b in zip(rumbo, cab)])
    giro = np.degrees(np.arccos(np.clip((np.einsum("nij,nij->n", R[:-1], R[1:]) - 1) / 2, -1, 1))) / dt
    vel = np.linalg.norm(np.diff(pos, axis=0), axis=1) / dt
    acel = np.linalg.norm(np.diff(pos, 2, axis=0), axis=1) / dt**2
    malas = []
    pie = a_pie[:-1]
    if giro.max() > lim["giro"]:
        malas.append(f"turn {giro.max():.0f} > {lim['giro']} deg/s at {t[giro.argmax()]:.1f} s")
    if pie.any() and vel[pie].max() > lim["vel"]:
        malas.append(f"speed {vel[pie].max():.2f} > {lim['vel']} m/s at {t[:-1][pie][vel[pie].argmax()]:.1f} s")
    if "techo_s" in toma:                           # seconds -> fraction of the take, which is what the hook understands
        toma = {**toma, "techo": [toma["techo_s"][0] / T, toma["techo_s"][1] / T]}
    if any("expo" in k for k in ks):                # exposure key by key: a room needs more light than the garden
        e = canal(lambda k: k.get("expo"), 0.5)
        toma = {**toma, "exposicion_u": [(round(float(i / (n - 1)), 5), round(float(e[i]), 4)) for i in range(0, n, 6)] + [(1.0, round(float(e[-1]), 4))]}
    firma = hashlib.sha1(np.round(np.c_[pos, rumbo, cab, lente], 5).tobytes() + repr(([toma["exposicion_u"]] if toma.get("exposicion_u") else []) + [toma.get(k) for k in ("techo", "techo_desde", "techo_curva", "exposicion")]).encode()).hexdigest()[:12]
    return dict(id=toma["id"], nombre=toma["nombre"], tipo="continuo", lente=lente, toma=toma, L=float(vel.sum() * dt), cuarto=False, a_pie=a_pie,
                vmax=float(vel.max()), vmed=float(vel.mean()), giro_max=float(giro.max()), giro_total=float(giro.sum() * dt), suelo=piso, fallas=malas,
                firma=firma, n=n, dur=n / fps, t=t, pos=pos, rumbo=rumbo, cab=cab, vel=vel, giro=giro, acel=acel, claves=tk)


def planear(proy: dict, solo: list[str] | None = None) -> list[dict]:
    tomas = [(planear_continua if t["tipo"] == "continuo" else planear_toma)(proy, t) for t in proy["tomas"] if not solo or t["id"] in solo]
    lentes = sorted({t["lente"] for t in proy["tomas"] if "lente" in t})
    if len(lentes) > proy["limites"]["comun"]["lentes_distintas"]:
        tomas[0]["fallas"].append(f"{len(lentes)} lenses in the film: {lentes}")
    return tomas


def fila(p: dict) -> dict:
    return dict(id=p["id"], nombre=p["nombre"], tipo=p["tipo"], cuadros=p["n"], dur_s=round(p["dur"], 2), dist_m=round(p["L"], 2),
                vel_max=round(p["vmax"], 2), vel_media=round(p["vmed"], 2), giro_max=round(p["giro_max"], 1),
                giro_total=round(p["giro_total"], 1), lente=p["lente"] if np.isscalar(p["lente"]) else f"{p['lente'].min():.0f}-{p['lente'].max():.0f}", ok=not p["fallas"], fallas=p["fallas"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("recorrido")
    ap.add_argument("--json")
    a = ap.parse_args()
    proy = cargar(a.recorrido)
    if proy.get("suelo") and proy["_suelo"] is None:
        print(f"WARNING: {proy['suelo']} missing, flat floor assumed. Run previa.py --suelo first.")
    planes = planear(proy)
    print(f"{'shot':<5}{'name':<34}{'kind':<7}{'s':>5}{'m':>7}{'v max':>7}{'v mean':>8}{'deg/s':>7}{'deg':>6}{'mm':>4}  result")
    for p in planes:
        f = fila(p)
        print(f"{f['id']:<5}{f['nombre'][:33]:<34}{f['tipo']:<7}{f['dur_s']:>5.1f}{f['dist_m']:>7.2f}{f['vel_max']:>7.2f}{f['vel_media']:>8.2f}"
              f"{f['giro_max']:>7.1f}{f['giro_total']:>6.0f}{f['lente']!s:>6}  {'pass' if f['ok'] else 'FAIL: ' + '; '.join(f['fallas'])}")
    print(f"total {sum(p['n'] for p in planes) / proy['fps']:.2f} s, {sum(p['n'] for p in planes)} frames at {proy['fps']} fps")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump([fila(p) for p in planes], fh, ensure_ascii=False, indent=1)
    return 1 if any(p["fallas"] for p in planes) else 0


if __name__ == "__main__":
    sys.exit(main())
