#!/usr/bin/env python3
"""What a floor plan does not say: roof, ceilings, sills, levels. Asks for it, keeps who said it, and draws it to be approved.

  python3 alturas.py                                       every question, when there is only a plan and no planta.json yet (Spanish)
  python3 alturas.py planta.json                           only what nobody answered yet, and what was assumed, with its figure
  python3 alturas.py planta.json --lamina alturas.jpg      the four outside views with their heights; what was assumed goes in orange (after modelo.py)
  python3 alturas.py planta.json --techos carpeta          the same house with other roofs, one plan per roof, for a client who does not know which one

Who said it goes in planta.json, by topic, or by the name of a roof, room or opening when only that one is different:
  "de_donde": {"cortes": "no hay", "techo": "cliente, 28/12", "cielorrasos": "supuesto", "V-02": "foto 3"}
The answer starts with "supuesto" when nobody said it. Exit code 1 while a question is open. Needs numpy; the board needs Pillow.
"""
import argparse
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# topic -> question, and what to use if nobody knows
TEMAS = {
    "cortes": ("¿Tenés cortes, fachadas, un modelo 3D o fotos de la casa por afuera? De ahí saco casi todas las alturas y no te pregunto lo que ya esté.", None),
    "techo": ("¿Cómo es el techo: plano, plano con un murete que lo tapa, de una sola caída, a dos aguas, a cuatro aguas o en V (mariposa)? Si la casa tiene partes con techos distintos, decime cuál lleva cada una. "
              "Si es en L o tiene alas, ¿todos los techos están a la misma altura o alguno es más bajo y se mete en el otro? "
              "Si no lo tenés decidido, te muestro la misma casa con varios techos y elegís.", "plano"),
    "alto del techo": ("¿Qué altura tiene el techo por dentro en la parte más baja y en la más alta? Si es inclinado, ¿hacia qué lado baja?", "2,60 m por dentro"),
    "aleros": ("¿El techo sobresale de las paredes? ¿Cuánto y de qué lados? ¿Tapa también la galería o la entrada? ¿El borde se ve fino o grueso?", "0,50 m, borde de 20 cm"),
    "cielorrasos": ("En cada ambiente, ¿el cielorraso es plano o se ve la inclinación del techo? Si es plano, ¿a qué altura está? ¿Hay vigas a la vista o algún lugar con doble altura?", "plano a 2,60 m"),
    "ventanas": ("¿A qué altura del piso empieza y termina cada ventana?", "terminan a 2,05 m, igual que las puertas; empiezan a 0,90 m, 1,05 m sobre una mesada y 1,50 m en baños"),
    "puertas": ("¿Qué altura tienen las puertas y los paños corredizos? ¿Alguno llega hasta el techo?", "2,05 m"),
    "paredes bajas": ("¿Hay paredes que no llegan al techo, medias paredes o barandas?", "no hay: todas llegan al techo"),
    "niveles": ("¿Toda la casa está al mismo nivel? ¿Cuántos escalones hay para entrar? ¿El terreno es plano o tiene pendiente?", "un solo nivel, 15 cm sobre un terreno plano"),
    "otros pisos": ("¿Hay planta alta, entrepiso, altillo o sótano? Si hay, necesito también esa planta.", "no hay"),
    "no se ve en planta": ("¿Qué más hay en altura que la planta no muestre: alacenas, estantes, campana, lámparas colgantes, chimenea, claraboyas, pérgolas? ¿Dónde y a qué altura?", "solo lo que se ve en las fotos"),
    "norte": ("¿Hacia dónde está el norte en el plano? Define por dónde entra el sol.", None),
}
RUBRO = {"techo": ("techo", "alto del techo", "aleros"), "ambientes": ("cielorrasos",), "aberturas": ("ventanas", "puertas")}
m2 = lambda v: f"{v:.2f}".replace(".", ",")
supuesto = lambda t: str(t).lower().startswith("supuest")


def partes(pl: dict, tema: str) -> list:
    """Names in the plan that a topic is about."""
    if tema in ("ventanas", "puertas"):
        return [d["codigo"] for d in pl.get("aberturas", []) if "codigo" in d and (d.get("tipo") in ("ventana", "paño fijo", "pano fijo")) == (tema == "ventanas")]
    sec = next((s for s, t in RUBRO.items() if tema in t), None)
    return [d.get("nombre", d.get("id")) for d in pl.get(sec, []) if not d.get("abierto")] if sec else []


def estado(pl: dict) -> tuple:
    """(topics nobody answered -> the parts still open, topics or parts that were assumed)."""
    dd = pl.get("de_donde", {})
    abiertos, supuestos = {}, []
    for t in TEMAS:
        if t in dd:
            supuestos += [t] if supuesto(dd[t]) else []
            continue
        faltan = [p for p in partes(pl, t) if p not in dd]
        if faltan or not partes(pl, t):
            abiertos[t] = faltan
    return abiertos, supuestos + [p for p in dd if p not in TEMAS and supuesto(dd[p])]


def avisar(pl: dict, av) -> None:
    """Called by modelo.py: a height nobody gave must never pass as a fact."""
    abiertos, supuestos = estado(pl)
    nombres = set(TEMAS) | {d.get(k) for s, k in (("techo", "id"), ("ambientes", "nombre"), ("aberturas", "codigo"), ("muros", "id")) for d in pl.get(s, [])}
    for k in sorted(set(pl.get("de_donde", {})) - nombres):
        av.aviso("de_donde", f"\"{k}\" is not a topic of alturas.py nor a name in the plan")
    if abiertos:
        av.aviso("alturas", f"nobody said where these come from: {', '.join(abiertos)}. Ask with alturas.py, or write \"supuesto\" in \"de_donde\"")
    if supuestos:
        av.aviso("alturas", f"assumed, to be confirmed: {', '.join(supuestos)}")


def resuelta(ruta: str) -> tuple:
    import modelo
    av = modelo.Avisos()
    pl = modelo.leer(ruta, av)
    casa = modelo.resolver(pl, av) if not av.errores else {}
    if av.errores:
        av.mostrar()
        sys.exit(1)
    return modelo, pl, casa


def cifras(mod, casa) -> dict:
    """What the model has today, by topic, in words for the client."""
    grupos, r = {}, {}
    for t in casa["techos"]:
        grupos.setdefault(t["datos"]["id"], []).append(t)
    altos, tipos, bordes = [], [], []
    for i, g in grupos.items():
        d, z = g[0]["datos"], [mod.bajo_techo(t, p) for t in g for p in mod.puntos_sobre(t["pol"], t["sobre"])]
        nom = f"{i}: " if len(grupos) > 1 else ""
        n = g[0]["tipo"] + (" con murete" if d.get("parapeto") else "") + (f", entra en el techo de {d['entra_en']}" if d.get("entra_en") else "")
        tipos.append(nom + n)
        baja = ""
        if g[0]["tipo"] in ("un agua", "plano") and g[0]["pend"]:
            v = -g[0]["dir"]
            rumbo = (90 - math.degrees(math.atan2(v[1], v[0]))) % 360
            baja = ", baja hacia el " + ("norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste")[round(rumbo / 45) % 8]
        altos.append(nom + (f"{m2(min(z))} m" if max(z) - min(z) < 0.01 else f"de {m2(min(z))} a {m2(max(z))} m (pendiente {g[0]['pend'] * 100:.0f}%){baja}"))
        al = d.get("alero", 0.0)
        al = sorted({v for v in (al if isinstance(al, list) else [al]) if v is not None})
        bordes.append(nom + (f"{m2(al[0])} m" if len(al) == 1 else f"de {m2(al[0])} a {m2(al[-1])} m según el lado" if al else "sin alero") + f", borde de {g[0]['e'] * 100:.0f} cm")
    r["techo"], r["alto del techo"], r["aleros"] = "; ".join(tipos), "; ".join(altos), "; ".join(bordes)
    cielos = []
    for q in casa["ambientes"]:
        if q["abierto"]:
            continue
        z = [mod.bajo_techo(t, p) for p in [*mod.puntos_interiores(q["pol"], 0.25), *q["pol"]] for t in [mod.techo_en(casa["techos"], p)] if t] or [0.0]
        dato = q["datos"].get("cielo", "techo")
        cielos.append(f"{q['id']} plano a {m2(dato)} m" if mod.es_num(dato) else f"{q['id']} " + (f"plano a {m2(min(z))} m" if max(z) - min(z) < 0.01 else f"sigue el techo, de {m2(min(z))} a {m2(max(z))} m"))
    r["cielorrasos"] = "; ".join(cielos)
    for tema, vid in (("ventanas", True), ("puertas", False)):
        r[tema] = "; ".join(f"{o['id']} de {m2(o['z0'])} a {m2(o['z1'])} m" if vid or o["z0"] else f"{o['id']} {m2(o['z1'])} m" for o in casa["aberturas"] if (o["tipo"] in ("ventana", "paño fijo")) == vid)
    bajas = [f"{m['id']} {m2(max(m['alto']))} m" for m in casa["muros"] if m["alto"] and mod.es_num(m["datos"].get("alto")) and m["datos"]["alto"] < 2.0]
    r["paredes bajas"] = "; ".join(bajas) or "ninguna"
    esc = sum(d["cantidad"] for d in casa["ext"].get("escalones", []))
    r["niveles"] = "un solo nivel" + (f", {m2(-casa['zt'])} m sobre un terreno plano" if casa["zt"] is not None else "") + (f", {esc:.0f} escal{'ón' if esc == 1 else 'ones'}" if esc else "")
    r["otros pisos"] = "no hay"
    return {k: v for k, v in r.items() if v}


def donde_esta(mod, casa, codigo) -> str:
    o = next(o for o in casa["aberturas"] if o["id"] == codigo)
    q = [q["id"] for q in casa["ambientes"] if mod.al_borde(q["pol"], o["c"]) < 0.05]
    return f"{codigo} ({' y '.join(q) or 'sin ambiente'}, {m2(o['w'])} m de ancho)"


def valor(cif, mod, casa, tema) -> str:
    """Figure of a topic, or of one named part."""
    if tema in cif:
        return cif[tema]
    for v in cif.values():
        for x in v.split("; "):
            if re.match(re.escape(tema) + r"\b", x):
                return x[len(tema):].lstrip(": ")
    return ""


def preguntar(ruta) -> int:
    if not ruta:
        print("\n".join(f"{i}. {q}" for i, (q, _) in enumerate(TEMAS.values(), 1)))
        return 1
    mod, pl, casa = resuelta(ruta)
    abiertos, supuestos = estado(pl)
    cif = cifras(mod, casa)
    for i, (t, faltan) in enumerate(abiertos.items(), 1):
        extra = ""
        if faltan and t in ("ventanas", "puertas"):
            extra = " Son: " + ", ".join(donde_esta(mod, casa, c) for c in faltan) + "."
        elif faltan and t == "cielorrasos":
            extra = " Son: " + ", ".join(faltan) + "."
        base = TEMAS[t][1]
        print(f"{i}. {TEMAS[t][0]}{extra}" + (f" Si no sabés, uso: {base}." if base else ""))
    if supuestos:
        print(("\n" if abiertos else "") + "Esto lo supuse yo. Confirmalo o corregilo:")
        for t in supuestos:
            v, dd = valor(cif, mod, casa, t) or TEMAS.get(t, ("", ""))[1] or "sin dato", pl["de_donde"]
            dichas = [p for p in partes(pl, t) if p in dd and not supuesto(dd[p])]            # somebody did say these
            print(f"- {t[0].upper() + t[1:]}: " + "; ".join(x for x in v.split("; ") if not any(re.match(re.escape(p) + r"\b", x) for p in dichas)) + ".")
    if not abiertos and not supuestos:
        print("Alturas completas: todas tienen quien las dijo.")
    return 1 if abiertos else 0


def lamina(ruta, salida) -> None:
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    mod, pl, casa = resuelta(ruta)
    base = os.path.join(pl["_dir"], "control-fachadas.jpg")
    if not os.path.exists(base):
        sys.exit("control-fachadas.jpg is missing: build the model first (blender -b -P modelo.py -- planta.json)")
    E, dd, cif = mod.encuadre_fachadas(casa), pl.get("de_donde", {}), cifras(mod, casa)
    im = Image.open(base).convert("RGB")
    if im.size != (E["W"], E["H"]):
        sys.exit("control-fachadas.jpg is from another version of the plan: build the model again")
    firme = lambda *t: next((not supuesto(dd[k]) for k in t if k in dd), False)
    NEGRO, NARANJA, GRIS = "#1A1A1A", "#C2560A", "#6B6B6B"

    def letra(t):
        for f in ("/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            if os.path.exists(f):
                return ImageFont.truetype(f, t)
        return ImageFont.load_default()
    d = ImageDraw.Draw(im)
    filas = []                                              # table: topic, figure, who said it
    for t in TEMAS:
        sueltas, hay = [p for p in partes(pl, t) if p in dd], cif.get(t, "")
        que = [(x, firme(*[p for p in sueltas if re.match(re.escape(p) + r"\b", x)], t)) for x in hay.split("; ")] if hay else [(str(dd.get(t, "falta")), firme(t))]
        quien = ([(str(dd[t]), firme(t))] if t in dd and hay else []) + [(f"{p}: {dd[p]}", firme(p)) for p in sueltas]
        filas.append((t[0].upper() + t[1:], que, quien or [("" if t in dd else "sin preguntar", False)]))

    def cortar(cosas, ancho, f):
        """Lines of (word, is it firm), broken to a width. The things of one topic are parted with ;"""
        r, x = [[]], 0
        for i, (s, ok) in enumerate(cosas):
            for p in (s + ";" * (i < len(cosas) - 1)).split():
                w = d.textlength(p + " ", font=f)
                if x + w > ancho and r[-1]:
                    r, x = r + [[]], 0
                r[-1].append((x, p, ok))
                x += w
        return r
    f20, tabla = letra(20), []
    for a, b, c in filas:
        tabla.append((a, cortar(b, 1130, f20), cortar(c, 420, f20)))
    alto = 90 + sum(max(len(b), len(c)) * 26 + 14 for _, b, c in tabla) + 20
    hoja = Image.new("RGB", (E["W"], E["H"] + alto), "white")
    hoja.paste(im, (0, 0))
    d = ImageDraw.Draw(hoja)
    for v in E["vistas"]:
        X, Y = (lambda s, v=v: v["x"] + (s - v["s0"]) * E["k"]), (lambda z, v=v: v["y"] + (E["arriba"] - z) * E["k"])
        d.text((v["x"] + 14, v["y"] - 48), f"Vista desde el {v['nombre']}", fill=NEGRO, font=letra(26))
        zt = casa["zt"] or 0.0
        d.line([(X(v["s0"]), Y(zt)), (X(v["s0"]) + v["W"], Y(zt))], fill=GRIS, width=2)
        niveles = [(0.0, "piso 0,00", True)]
        if casa["techos"]:
            z = [mod.bajo_techo(t, p) for t in casa["techos"] for p in mod.puntos_sobre(t["pol"], t["sobre"])]
            ok = firme("alto del techo")
            niveles += [(min(z), f"techo {m2(min(z))}", ok)] + ([(max(z), f"techo {m2(max(z))}", ok)] if max(z) - min(z) > 0.05 else [])
        usados = []
        for z, s, ok in niveles:
            y = Y(z)
            for x in range(int(X(v["s0"])), int(X(v["s0"]) + v["W"]), 12):
                d.line([(x, y), (x + 5, y)], fill=GRIS if ok else NARANJA, width=1)
            yt = y - 24
            while any(abs(yt - u) < 22 for u in usados):
                yt -= 22
            usados.append(yt)
            d.text((X(v["s0"]) + 6, yt), s, fill=NEGRO if ok else NARANJA, font=letra(18))
        g = np.radians(v["giro"])
        afuera = np.array([np.sin(g), -np.cos(g)])
        for o in casa["aberturas"]:
            m = o["m"]
            lado = min((1, -1), key=lambda s: any(mod.dentro(q["pol"], mod.mundo(o, (0, s * (m["h"] + 0.1)))) for q in casa["ambientes"] if not q["abierto"]))
            p = mod.mundo(o, (0, lado * (m["h"] + 0.1)))
            if any(mod.dentro(q["pol"], p) for q in casa["ambientes"] if not q["abierto"]) or float(np.dot(m["n"] * lado, afuera)) < 0.7:
                continue                                    # inside wall, or it looks to another side
            ok = firme(o["id"], "ventanas" if o["tipo"] in ("ventana", "paño fijo") else "puertas")
            s = f"{o['id']}\n{m2(o['z0'])} a {m2(o['z1'])}"
            x, y = X(float(np.dot(o["c"], v["der"]))), Y(o["z0"]) + 28 if o["z0"] > 0.7 else Y((o["z0"] + o["z1"]) / 2)      # under the window, not over it
            c = d.multiline_textbbox((x, y), s, font=letra(16), anchor="mm", align="center")
            d.rectangle((c[0] - 5, c[1] - 3, c[2] + 5, c[3] + 3), fill="white")
            d.multiline_text((x, y), s, fill=NEGRO if ok else NARANJA, font=letra(16), anchor="mm", align="center")
    for v in E["aereas"]:
        d.text((v["x"] + 14, v["y"] - 48), f"Desde arriba, {v['nombre']}", fill=NEGRO, font=letra(26))
    y = E["H"] + 24
    d.text((24, y), f"Alturas de {pl.get('proyecto', 'la casa')}", fill=NEGRO, font=letra(28))
    d.text((1896, y + 6), "En naranja: supuesto, falta confirmar", fill=NARANJA, font=f20, anchor="ra")
    y += 56
    for a, b, c in tabla:
        d.line([(24, y - 6), (1896, y - 6)], fill="#D8D8D8", width=1)
        d.text((24, y), a, fill=NEGRO, font=f20)
        for x0, col, lineas in ((270, NEGRO, b), (1450, GRIS, c)):
            for i, l in enumerate(lineas):
                for x, p, ok in l:
                    d.text((x0 + x, y + 26 * i), p, fill=col if ok else NARANJA, font=f20)
        y += max(len(b), len(c)) * 26 + 14
    hoja.save(salida, quality=90)
    print(f"{salida}: {sum(not all(ok for _, ok in f[1]) for f in filas)} of {len(filas)} topics still to be confirmed")


def elegir_techo(carpeta, nombres) -> None:
    """The built options one under the other: the side of the house with more glass, and the roof from above."""
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    filas = []
    for n in nombres:
        d = os.path.join(carpeta, n.replace(" ", "-"))
        mod, pl, casa = resuelta(os.path.join(d, "planta.json"))
        E, im = mod.encuadre_fachadas(casa), Image.open(os.path.join(d, "control-fachadas.jpg")).convert("RGB")
        luz = [sum(o["w"] * (o["z1"] - o["z0"]) for o in casa["aberturas"] for g in [math.radians(v["giro"])] for q in [mod.mundo(o, (0, s * (o["m"]["h"] + 0.1))) for s in (1, -1)
                   if float(np.dot(o["m"]["n"] * s, (math.sin(g), -math.cos(g)))) > 0.7] if not any(mod.dentro(a["pol"], q) for a in casa["ambientes"] if not a["abierto"])) for v in E["vistas"]]
        i = max(range(4), key=lambda i: luz[i])
        filas.append((n, [im.crop((v["x"], v["y"], v["x"] + v["W"], v["y"] + v["H"])) for v in (E["vistas"][i], E["aereas"][i // 2])]))
    hoja = Image.new("RGB", (1920, sum(max(q.height for q in f[1]) + 70 for f in filas) + 20), "white")
    letra = next((ImageFont.truetype(f, 30) for f in ("/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") if os.path.exists(f)), None) or ImageFont.load_default()
    d, y = ImageDraw.Draw(hoja), 20
    for i, (n, (a, b)) in enumerate(filas):
        d.text((24, y), f"{'ABCDEFG'[i]}. {'Plano, con murete' if n == 'plano' else 'Una sola caída' if n == 'un agua' else 'A ' + n}", fill="#1A1A1A", font=letra)
        alto = max(a.height, b.height)
        hoja.paste(a, (10, y + 46 + (alto - a.height) // 2))
        hoja.paste(b, (970, y + 46))
        y += alto + 70
    hoja.save(os.path.join(carpeta, "techos.jpg"), quality=90)
    print(os.path.join(carpeta, "techos.jpg"))


def juntar(pl, ruta) -> None:
    """Two roofs that cross: finds which one goes into the other, and keeps it only if it comes out without a new error and with one crossing less."""
    import modelo as mod

    def prueba() -> tuple:
        json.dump(pl, open(ruta, "w"), ensure_ascii=False, indent=1)
        av = mod.Avisos()
        q = mod.leer(ruta, av)
        if not av.errores:
            mod.resolver(q, av)
        return len(av.errores), sum(": crosses " in a for a in av.avisos)
    t = pl["techo"] if isinstance(pl["techo"], list) else [pl["techo"]]
    mejor = prueba()
    for k in sorted(t, key=lambda k: abs(mod.area(mod.np.array(k["poligono"], float)))):        # the small one goes into the big one
        for m in t:
            if mejor[1] and m is not k and not k.get("entra_en") and m.get("entra_en") != k.get("id"):
                k["entra_en"] = m.get("id")
                r = prueba()
                if r[0] > mejor[0] or r[1] >= mejor[1]:
                    k.pop("entra_en")
                else:
                    mejor = r


def otros_techos(ruta, carpeta) -> None:
    """One copy of the plan per kind of roof. Same walls and openings: only what is above changes. Once they are built, the sheet to choose from."""
    if all(os.path.exists(os.path.join(carpeta, n, "control-fachadas.jpg")) for n in ("plano", "un-agua", "dos-aguas", "cuatro-aguas")):
        return elegir_techo(carpeta, ("plano", "un agua", "dos aguas", "cuatro aguas"))
    pl = json.load(open(ruta))
    t = pl["techo"] if isinstance(pl["techo"], list) else [pl["techo"]]
    dir0, hechos = os.path.dirname(os.path.abspath(ruta)), []
    for nombre, cambio in (("plano", {"tipo": "plano", "parapeto": 0.45, "alero": 0.0}), ("un agua", {"tipo": "un agua", "pendiente": 0.15, "sube_hacia": t[0].get("sube_hacia", 0)}),
                           ("dos aguas", {"tipo": "dos aguas", "pendiente": 0.40}), ("cuatro aguas", {"tipo": "cuatro aguas", "pendiente": 0.40})):
        nuevo = json.loads(json.dumps(pl))
        for k in nuevo["techo"] if isinstance(nuevo["techo"], list) else [nuevo["techo"]]:
            lista = k.get("alero") if isinstance(k.get("alero"), list) else [k.get("alero", 0.5)]
            vuela = cambio.get("alero", next((v for v in lista if v), 0.5))
            lista = [None if v is None else vuela for v in lista]          # a side that ends against a taller wall still does
            for q in ("tipo", "pendiente", "sube_hacia", "alto_max", "cumbrera", "parapeto", "alero", "entra_en"):
                k.pop(q, None)
            k.update({**cambio, "alero": lista if len(lista) > 1 else lista[0]})
        for m in nuevo.get("materiales", {}).values():
            if m.get("textura"):
                m["textura"] = os.path.join(dir0, m["textura"])
        for f in nuevo.get("muebles", []):
            if f.get("asset"):
                f["asset"] = os.path.join(dir0, f["asset"])
        nuevo.pop("plano", None)
        nuevo.setdefault("de_donde", {}).update({"techo": "supuesto", "alto del techo": "supuesto", "aleros": "supuesto"})
        d = os.path.join(carpeta, nombre.replace(" ", "-"))
        os.makedirs(d, exist_ok=True)
        if nombre in ("dos aguas", "cuatro aguas"):
            juntar(nuevo, os.path.join(d, "planta.json"))
        json.dump(nuevo, open(os.path.join(d, "planta.json"), "w"), ensure_ascii=False, indent=1)
        hechos.append(d)
    print("Build each one with modelo.py and run this same line again: it writes techos.jpg, the sheet to choose from.\n" + "\n".join(hechos))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("planta", nargs="?")
    ap.add_argument("--lamina")
    ap.add_argument("--techos")
    a = ap.parse_args()
    if a.lamina:
        lamina(a.planta, a.lamina)
    elif a.techos:
        otros_techos(a.planta, a.techos)
    else:
        sys.exit(preguntar(a.planta))
