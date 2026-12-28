#!/usr/bin/env python3
"""The finishes sheet: one file with materials, light, view and pieces of every room. Everything else comes out of it.

  python3 acabados.py acabados.json                              what is still missing, as questions ready to send (Spanish)
  python3 acabados.py acabados.json --planta planta.json         writes its materials (and swapped furniture) into the plan; then modelo.py --actualizar
  python3 acabados.py acabados.json --tablero tablero.jpg        the board to approve: sample, reference photo, where each material goes
  python3 acabados.py acabados.json --pedidos pedidos.md         the prompts for Flow, one block per room, always with the same words
  python3 acabados.py acabados.json --contra otro.json           what changed between two sheets and what has to be redone

Format and questions: references/finishes.md. Paths are relative to the sheet. Uses Pillow only for the board.
"""
import argparse, json, os, re, sys

ap = argparse.ArgumentParser(); ap.add_argument('hoja'); ap.add_argument('--planta'); ap.add_argument('--salida', help='write the plan here instead of over --planta')
ap.add_argument('--tablero'); ap.add_argument('--pedidos'); ap.add_argument('--contra'); a = ap.parse_args()
D = json.load(open(a.hoja)); DIR = os.path.dirname(os.path.abspath(a.hoja)); M, A = D.get('materiales', {}), D.get('ambientes', {})
es, en = (lambda z: z.split('|')[0].strip()), (lambda z: z.split('|')[-1].strip())      # a zone is written "Muros | Walls"
BIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'biblioteca', 'texturas')     # "biblioteca:rough_linen" = texture of the skill
ruta = lambda p, d=DIR: os.path.join(BIB, p[11:]) if p.startswith('biblioteca:') else p if os.path.isabs(p) else os.path.join(d, p)
MODELO = ('color', 'rugosidad', 'textura', 'medida', 'tenir', 'metal', 'vidrio', 'emite', 'grano')


def faltan(D):
    q = []; f = lambda c, t: None if c else q.append(t)
    f(D.get('referencias'), 'Mandame de 3 a 10 fotos que te gusten y, de cada una, qué te gusta: la piedra, la madera, los muebles, la luz o el clima general.')
    f(D.get('evitar'), 'Mandame una o dos fotos de lo que NO querés, y decime por qué.')
    f(D.get('hora'), '¿A qué hora del día lo imaginás: mañana, mediodía, tarde con sol bajo o noche con luces prendidas?')
    f(D.get('estilo'), '¿Cómo describirías el estilo en pocas palabras (cálido y rústico, minimalista, industrial, clásico)?')
    f(D.get('inventar') is not None, '¿Qué puedo proponer yo (objetos sueltos, plantas, cuadros) y qué tiene que ser exactamente lo que elegiste?')
    f(D.get('paisaje'), '¿Qué se ve por cada ventana? Si hay fotos del terreno, mandámelas y decime hacia dónde miran.')
    for n, m in M.items():
        if not m.get('en'): q.append(f'Falta describir el material "{m.get("nombre", n)}": cómo es, qué color tiene y si es liso o rugoso.')
        if not (m.get('textura') or m.get('color')): q.append(f'¿Tenés marca, modelo o foto de "{m.get("nombre", n)}"?')
        for k in ('textura', 'referencia'):
            if m.get(k) and not os.path.exists(ruta(m[k])): q.append(f'(interno) no encuentro {k} de "{n}": {m[k]}')
    for r, x in A.items():
        for n in x.get('materiales', {}).values():
            if n not in M: q.append(f'(interno) "{r}" usa el material "{n}", que no está en la hoja')
        f(x.get('piezas'), f'¿Qué muebles y objetos tienen que estar sí o sí en {r}?')
    for n in sorted({n for x in A.values() for n in x.get('materiales', {}).values()} ^ set(M)):
        if n in M and not M[n].get('modelo'): q.append(f'(interno) el material "{n}" no se usa en ningún ambiente')
    return q


def pedidos(D):
    ed = D.get('edificio_en', 'house'); luz = D.get('luz_en', 'soft natural daylight, true contact shadows'); out = [f'# Pedidos para Flow — {D.get("proyecto", "")}', '', 'Salen de la hoja de acabados: no editarlos acá, cambiar la hoja.', '']
    render = f'This is a 3D render of a real {ed}. Turn it into ONE real photograph of the same frame: same 16:9 crop, camera and lens. Only the finish of the surfaces changes. Everything is LOCKED in position, size, outline and count: '
    medio = ('This frame of an architectural shot is only partly finished: most areas already look like a real photograph, others still look like a 3D render, or are plain, blurred, smeared or stained. Complete it so that the whole frame is ONE real photograph, '
             'with exactly the finish, colours, light, sky and landscape that the photographic areas already have; those areas stay as they are. Keep this exact frame: same 16:9 crop, camera and lens. Everything is LOCKED in position, size, outline and count: ')
    fin = ' Only what this frame shows: some of those things may be outside it, do not bring them in. Add, remove, move or replace nothing: no people, no extra objects. The attached images are surface samples, never objects or layout to copy. '
    p = D.get('paisaje', {})
    for r, x in A.items():
        mat = ' '.join(f'{en(donde)}: {M[n]["en"]}.' for donde, n in x.get('materiales', {}).items() if n in M and M[n].get('en'))
        pat = [n for n in x.get('materiales', {}).values() if M.get(n, {}).get('piezas')]
        fijo = ' Every ' + ' and every '.join(sorted({M[n]['piezas'] for n in pat})) + ' is LOCKED one by one: same outline, same size, same joints; do not redraw them larger or smaller.' if pat else ''
        cola = f'{", ".join(x.get("piezas_en", x.get("piezas", [])))}.{fin}{mat}{fijo} ' + ('The landscape behind every window is already photographic and stays exactly as it is. ' if p.get('fijo') and not x.get('afuera') else f'Outside: {p.get("en", "")}. ' if p.get('en') else '') \
            + (f'There is NO {", NO ".join(x["no_hay_en"])}. ' if x.get('no_hay_en') else '') + f'Light: {x.get("luz_en", luz)}. High-end architectural magazine photograph.'
        out += [f'## {r}', '', 'Primera foto (sobre el cuadro 3D):', '', '> ' + render + cola, '', 'Las siguientes (sobre un cuadro a medio terminar):', '', '> ' + medio + cola, '', 'Muestras para adjuntar: ' + (', '.join(sorted({M[n]['muestra'] for n in x.get('materiales', {}).values() if M.get(n, {}).get('muestra')})) or 'ninguna'), '']
    if p.get('en'):
        out += ['## Paisaje fijo (sin la casa)', '', '> ' + medio + 'the ridge lines, the horizon or far shoreline, every tree, shrub and stone, the edge between shade and sun on the ground, and the flat pure black area, which is a mask and must stay flat pure black with exactly the same outline.' + fin
                + f'This is an open landscape without any building. It is ONE continuous picture: {p["en"]}. Replace every blurred, smeared, vertical seam or rectangular patch with that same continuous landscape. Light: {luz}. High-end landscape photograph.', '']
    return '\n'.join(out)


def cambios(V, N):
    q = []; mv, mn = V.get('materiales', {}), N.get('materiales', {})
    usa = lambda D, n: [r for r, x in D.get('ambientes', {}).items() if n in x.get('materiales', {}).values()]
    for k in ('hora', 'luz_en'):
        if V.get(k) != N.get(k): q.append(('TODO', f'cambia {k}: base completa y todas las fotos')); break
    if V.get('paisaje') != N.get('paisaje'): q.append(('VENTANAS Y EXTERIOR', 'paisaje: su foto fija y los cuadros donde se ve; los interiores no se tocan'))
    toc = {}
    for n in sorted(set(mv) | set(mn)):
        if {k: v for k, v in mv.get(n, {}).items() if k != 'referencia'} != {k: v for k, v in mn.get(n, {}).items() if k != 'referencia'}:
            for r in sorted(set(usa(V, n)) | set(usa(N, n))): toc.setdefault(r, set()).add(n)
    for lista, que in (('muebles', 'mueble'), ('muros', 'muro'), ('techo', 'techo')):
        for i in sorted(set(V.get(lista, {})) | set(N.get(lista, {}))):
            if V.get(lista, {}).get(i) != N.get(lista, {}).get(i): q.append((f'{que} "{i}"', 'base y fotos de los cuadros donde se ve' + (', y revisar que la camara no lo choque' if 'medidas' in str((V.get(lista, {}).get(i), N.get(lista, {}).get(i))) else '')))
    for r in sorted(set(V.get('ambientes', {})) | set(N.get('ambientes', {}))):
        x, y = V.get('ambientes', {}).get(r, {}), N.get('ambientes', {}).get(r, {}); s = set(toc.get(r, ()))
        s |= {f'{es(d)}: {x.get("materiales", {}).get(d)} -> {y.get("materiales", {}).get(d)}' for d in set(x.get('materiales', {})) | set(y.get('materiales', {})) if x.get('materiales', {}).get(d) != y.get('materiales', {}).get(d)}
        s |= {f'pieza: {p}' for p in set(x.get('piezas', [])) ^ set(y.get('piezas', []))}
        if s: q.append((r, ', '.join(sorted(s)) + ': base y fotos de los cuadros donde se ve'))
    return q or [('NADA', 'las dos hojas dan lo mismo')]


def tablero(D, out):
    from PIL import Image, ImageDraw, ImageFont
    def letra(t):
        for f in ('/System/Library/Fonts/Helvetica.ttc', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
            if os.path.exists(f): return ImageFont.truetype(f, t)
        return ImageFont.load_default()
    def foto(p, w, h):
        im = Image.open(p).convert('RGB'); s = max(w / im.width, h / im.height); im = im.resize((round(im.width * s), round(im.height * s))); x, y = (im.width - w) // 2, (im.height - h) // 2; return im.crop((x, y, x + w, y + h))
    def muestra(m, w, h):
        for k in ('muestra', 'textura'):
            if not m.get(k) or not os.path.exists(ruta(m[k])): continue
            p = ruta(m[k])
            if os.path.isdir(p):
                fs = sorted(f for f in os.listdir(p) if re.search(r'(diff|color|albedo|basecolor|_col)', f.lower()) and f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')))
                if not fs: continue
                p = os.path.join(p, fs[0])
            im = foto(p, w, h)
            if k == 'textura' and m.get('tenir'):              # only the grain of the picture, with the colour of the sheet
                g = im.convert('L'); media = max(sum(i * c for i, c in enumerate(g.histogram())) / (w * h), 1); c = [int(m['color'][i:i + 2], 16) for i in (1, 3, 5)]
                im = Image.merge('RGB', [g.point([min(255, round(q * (v / media) ** float(m['tenir']))) for v in range(256)]) for q in c])
            return im
        return Image.new('RGB', (w, h), m.get('color', '#CCCCCC'))
    V = [(n, m) for n, m in M.items() if any(n in x.get('materiales', {}).values() for x in A.values())]; col, W, H, G = 4, 440, 300, 28; fil = -(-len(V) // col); T = Image.new('RGB', (G + col * (W + G), 130 + fil * (H + 120)), 'white'); d = ImageDraw.Draw(T)
    d.text((G, 28), D.get('proyecto', 'Acabados'), fill='#1A1A1A', font=letra(40)); d.text((G, 82), ' · '.join(x for x in (D.get('estilo'), D.get('hora')) if x), fill='#555555', font=letra(22))
    for i, (n, m) in enumerate(V):
        x, y = G + i % col * (W + G), 130 + i // col * (H + 120); ref = m.get('referencia') and os.path.exists(ruta(m['referencia'])); w = W * 2 // 3 if ref else W; T.paste(muestra(m, w, H), (x, y))
        if ref: T.paste(foto(ruta(m['referencia']), W - w - 6, H), (x + w + 6, y))
        d.text((x, y + H + 12), m.get('nombre', n), fill='#1A1A1A', font=letra(24)); usos = '; '.join(f'{r}: {", ".join(es(k).lower() for k, v in z["materiales"].items() if v == n)}' for r, z in A.items() if n in z.get('materiales', {}).values())
        r, fila = '', []
        for p in usos.split():
            if d.textlength(r + ' ' + p, font=letra(18)) > W: fila.append(r); r = p
            else: r = (r + ' ' + p).strip()
        for k, l in enumerate((fila + [r])[:2]): d.text((x, y + H + 46 + 24 * k), l, fill='#555555', font=letra(18))
    T.save(out, quality=90); print(f'{out}: {len(V)} materiales')


hecho = False
if a.planta:
    P = json.load(open(a.planta)); dp = os.path.dirname(os.path.abspath(a.salida or a.planta)); P.setdefault('materiales', {})
    for n, m in M.items():
        x = {k: m[k] for k in MODELO if k in m}
        if 'textura' in x and not x['textura'].startswith('biblioteca:'): x['textura'] = os.path.relpath(ruta(x['textura']), dp)
        for destino in m.get('modelo', [n]): P['materiales'][destino] = dict(x)
    hechos = 0
    for lista in ('muebles', 'muros', 'ambientes', 'techo'):     # one piece, wall, floor or ceiling: same place, other asset, size or material
        ids = {f.get('id', f.get('nombre')): f for f in P.get(lista, [])}
        for i, c in D.get(lista, {}).items() if lista != 'ambientes' else [(r, x['plano']) for r, x in A.items() if x.get('plano')]:
            if i not in ids: sys.exit(f'{lista}: "{i}" is not in the plan ({", ".join(map(str, ids))})')
            ids[i].update(c); hechos += 1
            if 'asset' in c: ids[i]['asset'] = os.path.relpath(ruta(c['asset']), dp)
    json.dump(P, open(a.salida or a.planta, 'w'), ensure_ascii=False, indent=1); print(f'{a.salida or a.planta}: {len(M)} materiales, {hechos} cambios en muebles, muros, pisos y techos. Sigue: modelo.py --actualizar'); hecho = True
if a.tablero: tablero(D, a.tablero); hecho = True
if a.pedidos: open(a.pedidos, 'w').write(pedidos(D)); print(a.pedidos, len(A), 'ambientes'); hecho = True
if a.contra:
    for r, t in cambios(json.load(open(a.contra)), D): print(f'- {r}: {t}')
    hecho = True
if not hecho:
    q = faltan(D); print('\n'.join(f'{i}. {t}' for i, t in enumerate(q, 1)) if q else 'La hoja está completa.'); sys.exit(1 if q else 0)
