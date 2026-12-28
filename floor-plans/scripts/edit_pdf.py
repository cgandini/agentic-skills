"""Change a plan that comes as a vector PDF (from AutoCAD, Archicad...), in metres, and give back PDF, PNG, DXF and DWG.

One script per house, that imports this and applies every change in order. A new request is one more step at the end; the earlier ones stay.

    import sys, os; sys.path.insert(0, os.path.expanduser('~/.claude/skills/floor-plans/scripts'))
    from edit_pdf import Plano
    p = Plano('plano.pdf', escala=100)                  # 1:100 on paper; or puntos_por_metro=22.477 measured on a dimension (see medir)
    p.origen(697.8, 133.7)                              # PDF point that will be 0,0. x grows to the right, y DOWN, as in the PDF
    print(p.que_hay((2, 0, 5, 3)))                      # what is in a box: layer, thickness, how many. Look before deleting
    p.borrar((2, .2, 5, 3), sin=('MURO',))              # whole pieces inside the box
    p.recortar((1, 0, 1.9, .2))                         # cuts what crosses it: an opening in a wall
    p.mover((6, 0, 9, 3), dx=1.5)                       # or copiar(...); espejo_x=7.5 mirrors around that x
    p.muro(0, 0, 4, 0, .20); p.linea(...); p.rect(...); p.puerta(3, 0, .8, 0, 90); p.texto(2, 1.5, 'LAVADERO'); p.cota(0, -.6, 4, -.6)
    p.guardar('plano-v2-patio')                          # .pdf .dxf .dwg and .png
    p.ampliar((1, 0, 5, 3), 'zoom.png')                 # look at every corner that changed, always

Boxes are (x0, y0, x1, y1) in metres. Needs `python3` with pymupdf; the DXF is written with ezdxf, by the Python in $CAD_PYTHON (default ~/.venvs/cad/bin/python if it exists, else this one), and the DWG with dxf2dwg (LibreDWG).
"""
import json, math, os, pathlib, subprocess, sys, tempfile
import fitz
_venv = os.path.expanduser('~/.venvs/cad/bin/python')
CAD_PYTHON = os.environ.get('CAD_PYTHON') or (_venv if os.path.exists(_venv) else sys.executable)   # a Python with ezdxf
NEGRO, ROJO, GRIS = (0, 0, 0), (1, 0, 0), (.73, .73, .73)
CAPAS = {'MURO': 60, 'LIMITE': 35, 'MUEBLE': 20, 'FINO': 12, 'COTA': 12, 'SOLADO': 12, 'TEXTO': 20}
DXF = '''import ezdxf,json,sys
g=json.load(open(sys.argv[1])); d=ezdxf.new('R2000',setup=True); d.units=6; m=d.modelspace()
for n,w in g['capas'].items(): d.layers.add('A-'+n,color=1 if n=='COTA' else 254 if n=='SOLADO' else 7,lineweight=[x for x in(13,18,20,25,35,50,60) if x>=w][0])
d.styles.add('ARQ',font='arial.ttf')
for k,p,ds,l in g['P']:
    a={'layer':'A-'+l}
    if ds: a.update(linetype='DASHED',ltscale=.2)
    if k=='f': m.add_hatch(color=256,dxfattribs={'layer':'A-'+l}).paths.add_polyline_path(p,is_closed=True)
    elif k=='c': m.add_lwpolyline([tuple((1-t)**3*p[0][i]+3*(1-t)**2*t*p[1][i]+3*(1-t)*t*t*p[2][i]+t**3*p[3][i] for i in(0,1)) for t in[i/8 for i in range(9)]],dxfattribs=a)
    elif abs(p[0][0]-p[1][0])+abs(p[0][1]-p[1][1])<.004: m.add_point(p[0],dxfattribs=a)
    else: m.add_line(p[0],p[1],dxfattribs=a)
for x,y,s,h,r,l in g['T']: m.add_text(s,height=h,rotation=r,dxfattribs={'layer':'A-'+l,'style':'ARQ'}).set_placement((x,y))
print('dxf',len(m),'errores',len(d.audit().errors)); d.saveas(sys.argv[2])'''


class Plano:
    """P: [kind 'l' line | 'c' curve | 'f' fill, points (PDF), width, colour, dashed, layer]. T: [x, y, text, size, rotation, colour, layer]."""
    def __init__(s, pdf, escala=None, puntos_por_metro=None, pagina=0, textos=True):
        s.pag = fitz.open(pdf)[pagina]; s.hoja = s.pag.rect; s.M = puntos_por_metro or 72 / .0254 / (escala or 100); s.ox = s.oy = 0; s.P = []; s.T = []
        cl = []                                                                                     # clips of the PDF: what they hide is left out
        for q in s.pag.get_drawings(extended=True):
            while cl and cl[-1][0] >= q.get('level', 0): cl.pop()
            if q['type'] == 'clip': cl.append((q['level'], q['scissor'])); continue
            if q['type'] == 'group': continue
            N = s._piezas(q)
            for _, r in cl: N = [p for p in N if not (max(x for x, _ in p[1]) < r.x0 or min(x for x, _ in p[1]) > r.x1 or max(y for _, y in p[1]) < r.y0 or min(y for _, y in p[1]) > r.y1)]
            s.P += N
        if textos:
            for b in s.pag.get_text('dict')['blocks']:
                for l in b.get('lines', []):
                    for t in l['spans']:
                        if t['text'].strip(): c = t['color']; s.T.append([*t['origin'], t['text'], t['size'], -math.degrees(math.atan2(l['dir'][1], l['dir'][0])), tuple((c >> k & 255) / 255 for k in (16, 8, 0)), 'TEXTO'])
    def _capa(s, w, c): return 'COTA' if c and c[0] > .8 and c[1] < .3 and c[2] < .3 else 'MURO' if w > .8 else 'LIMITE' if w > .5 else 'MUEBLE' if w > .2 else 'FINO'
    def _piezas(s, q):
        w, c = q.get('width') or 0, q.get('color') or NEGRO; l = s._capa(w, c); o = []; ds = bool(q.get('dashes') and q['dashes'] not in ('[] 0', '[ ] 0'))
        if 'f' in q['type'] and q.get('fill'):
            pts = []
            cur = lambda c: [tuple((1 - t) ** 3 * c[0][i] + 3 * (1 - t) ** 2 * t * c[1][i] + 3 * (1 - t) * t * t * c[2][i] + t ** 3 * c[3][i] for i in (0, 1)) for t in [j / 8 for j in range(9)]]
            for i in q['items']: pts += cur(i[1:5]) if i[0] == 'c' else [tuple(i[1]), tuple(i[2])] if i[0] == 'l' else [tuple(p) for p in ((i[1].tl, i[1].tr, i[1].br, i[1].bl) if i[0] == 're' else (i[1].ul, i[1].ur, i[1].lr, i[1].ll))]
            o.append(['f', list(dict.fromkeys(pts)), 0, q['fill'], 0, 'SOLADO' if .05 < q['fill'][0] < .98 else 'MURO'])
            if q['type'] == 'f': return o
        for i in q['items']:
            if i[0] == 'l': o.append(['l', [tuple(i[1]), tuple(i[2])], w, c, ds, l])
            elif i[0] == 'c': o.append(['c', [tuple(p) for p in i[1:5]], w, c, ds, l])
            else: k = [tuple(p) for p in ((i[1].tl, i[1].tr, i[1].br, i[1].bl) if i[0] == 're' else (i[1].ul, i[1].ur, i[1].lr, i[1].ll))]; o += [['l', [k[j], k[(j + 1) % 4]], w, c, ds, l] for j in range(4)]
        return o
    # --- metres <-> PDF points
    def origen(s, x, y): s.ox, s.oy = x, y
    def a(s, x, y): return s.ox + x * s.M, s.oy + y * s.M
    def m(s, p): return (p[0] - s.ox) / s.M, (p[1] - s.oy) / s.M
    def medir(s, p, q, metros): s.M = math.dist(p, q) / metros; return s.M                       # two PDF points of a known dimension
    def _caja(s, b): return (*s.a(b[0], b[1]), *s.a(b[2], b[3]))
    @staticmethod
    def _dentro(pts, b, e=.05): return all(b[0] - e <= x <= b[2] + e and b[1] - e <= y <= b[3] + e for x, y in pts)
    def _elegir(s, b, solo, sin): b = s._caja(b); return lambda p: s._dentro(p[1], b) and (not solo or p[5] in solo) and p[5] not in sin
    def que_hay(s, b):
        f = s._elegir(b, (), ()); R = {}
        for p in s.P:
            if f(p): k = (p[5], round(p[2], 2), 'linea' if p[0] == 'l' else 'curva' if p[0] == 'c' else 'relleno'); R[k] = R.get(k, 0) + 1
        return dict(sorted(R.items())), [t[2] for t in s.T if s._dentro([t[:2]], s._caja(b))]
    # --- changes
    def borrar(s, b, solo=(), sin=(), textos=True):
        f = s._elegir(b, solo, sin); n = len(s.P) + len(s.T); s.P = [p for p in s.P if not f(p)]
        if textos and not solo: s.T = [t for t in s.T if not s._dentro([t[:2]], s._caja(b))]
        return n - len(s.P) - len(s.T)
    def recortar(s, b, solo=()):
        c = s._caja(b); R = []
        for p in s.P: R += s._corte(p, c) if not solo or p[5] in solo else [p]
        s.P = R
    @staticmethod
    def _corte(p, b):
        if Plano._dentro(p[1], b): return []
        if p[0] != 'l': return [p]
        (x0, y0), (x1, y1) = p[1]; t0, t1 = 0, 1; dx, dy = x1 - x0, y1 - y0
        for k, m in ((-dx, x0 - b[0]), (dx, b[2] - x0), (-dy, y0 - b[1]), (dy, b[3] - y0)):
            if abs(k) < 1e-9:
                if m < 0: return [p]
            elif k < 0: t0 = max(t0, m / k)
            else: t1 = min(t1, m / k)
        if t0 >= t1: return [p]
        return [[p[0], [(x0 + a * dx, y0 + a * dy), (x0 + z * dx, y0 + z * dy)], *p[2:]] for a, z in ((0, t0), (t1, 1)) if z - a > 1e-4]
    def mover(s, b, dx=0, dy=0, espejo_x=None, solo=(), sin=(), copia=False):
        f = s._elegir(b, solo, sin); c = s._caja(b); ex = None if espejo_x is None else s.a(espejo_x, 0)[0]
        g = lambda x, y: ((2 * ex - x if ex is not None else x) + dx * s.M, y + dy * s.M); N = [[p[0], [g(*q) for q in p[1]], *p[2:]] for p in s.P if f(p)]; NT = [[*g(t[0], t[1]), *t[2:]] for t in s.T if s._dentro([t[:2]], c)]
        if not copia: s.P = [p for p in s.P if not f(p)]; s.T = [t for t in s.T if not s._dentro([t[:2]], c)]
        s.P += N; s.T += NT; return len(N)
    def copiar(s, b, **k): return s.mover(b, copia=True, **k)
    # --- drawing
    def linea(s, x0, y0, x1, y1, w=.3, color=NEGRO, corte=False, capa='MUEBLE'): s.P.append(['l', [s.a(x0, y0), s.a(x1, y1)], w, color, corte, capa])
    def rect(s, x0, y0, x1, y1, **k): [s.linea(*a, *b, **k) for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))]
    def relleno(s, pts, color=GRIS, capa='SOLADO'): s.P.insert(0, ['f', [s.a(*p) for p in pts], 0, color, 0, capa])
    def muro(s, x0, y0, x1, y1, esp=.15, w=1.1, puntas=True):                                       # by its axis, two thick lines
        l = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / l * esp / 2, (x1 - x0) / l * esp / 2; k = dict(w=w, capa='MURO')
        for q in (1, -1): s.linea(x0 + q * nx, y0 + q * ny, x1 + q * nx, y1 + q * ny, **k)
        if puntas: [s.linea(x + nx, y + ny, x - nx, y - ny, **k) for x, y in ((x0, y0), (x1, y1))]
    def arco(s, x, y, r, g0, g1, **k):
        n = 12; P = [(x + r * math.cos(math.radians(g0 + (g1 - g0) * i / n)), y + r * math.sin(math.radians(g0 + (g1 - g0) * i / n))) for i in range(n + 1)]; [s.linea(*a, *b, **k) for a, b in zip(P, P[1:])]
    def puerta(s, x, y, ancho, cerrada, abierta): g = math.radians(abierta); s.linea(x, y, x + ancho * math.cos(g), y + ancho * math.sin(g), w=.8, capa='MUEBLE'); s.arco(x, y, ancho, cerrada, abierta, w=.2, corte=True, capa='FINO')   # hinge, leaf, angles in degrees with y down
    def texto(s, x, y, t, tam=6.5, giro=0, color=NEGRO, capa='TEXTO'): w = fitz.get_text_length(t, 'helv', tam) / 2; g = math.radians(giro); px, py = s.a(x, y); s.T.append([px - w * math.cos(g), py + w * math.sin(g), t, tam, giro, color, capa])
    def cota(s, x0, y0, x1, y1, tam=6.5, texto=None):                                              # horizontal or vertical, number in the middle
        k = dict(w=.2, color=ROJO, capa='COTA'); v = abs(x1 - x0) < abs(y1 - y0); l = math.hypot(x1 - x0, y1 - y0); s.linea(x0, y0, x1, y1, **k); e = .08
        for x, y in ((x0, y0), (x1, y1)): s.linea(x - e, y + e, x + e, y - e, **k); s.linea(*((x - .15, y, x + .15, y) if v else (x, y - .15, x, y + .15)), **k)
        d = .06; s.texto((x0 + x1) / 2 - (d if v else 0), (y0 + y1) / 2 - (0 if v else d), texto or f'{l:.2f}'.replace('.', ','), tam, 90 if v else 0, capa='COTA')
    # --- output
    def _dibujar(s):
        d = fitz.open(); g = d.new_page(width=s.hoja.width, height=s.hoja.height); q = g.new_shape()
        for k, pts, w, c, ds, _ in s.P:
            if k == 'f' and len(pts) > 2: q.draw_polyline(pts); q.finish(fill=c, color=None, closePath=True)
        E = {}                                                                                      # one stroke per kind of line: a sheet of 15,000 lines in seconds
        for k, pts, w, c, ds, _ in s.P:
            if k != 'f': E.setdefault((max(w, .1), tuple(c), bool(ds)), []).append((k, pts))
        for (w, c, ds), R in sorted(E.items()):
            for k, pts in R: q.draw_line(*pts) if k == 'l' else q.draw_bezier(*pts)
            q.finish(width=w, color=c, dashes='[3 2] 0' if ds else None, lineCap=1, closePath=False)
        q.commit()
        for x, y, t, z, r, c, _ in s.T: p = fitz.Point(x, y); g.insert_text(p, t, fontsize=z, fontname='helv', color=c, morph=(p, fitz.Matrix(r)))
        return d
    def ampliar(s, b, png, dpi=200): d = s._dibujar(); d[0].get_pixmap(dpi=dpi, clip=fitz.Rect(*s._caja(b))).save(png)
    def guardar(s, nombre, dwg=True):
        n = str(pathlib.Path(nombre).with_suffix('')) if nombre.endswith('.pdf') else nombre; d = s._dibujar(); d.save(n + '.pdf', garbage=4, deflate=True); d[0].get_pixmap(dpi=152).save(n + '.png'); f = lambda p: (s.m(p)[0], -s.m(p)[1])
        j = pathlib.Path(tempfile.mkdtemp()) / 'g.json'; json.dump({'capas': CAPAS, 'P': [[p[0], [f(q) for q in p[1]], p[4], p[5]] for p in s.P], 'T': [[*f(t[:2]), t[2], t[3] / s.M * .72, t[4], t[6]] for t in s.T]}, open(j, 'w'))
        subprocess.run([CAD_PYTHON, '-c', DXF, str(j), n + '.dxf'], check=True)
        if dwg:
            subprocess.run(['dxf2dwg', '-y', n + '.dxf', '-o', n + '.dwg'], capture_output=True); r = subprocess.run(['dwgread', n + '.dwg', '-O', 'json', '-o', '/dev/null'], capture_output=True, text=True); print('dwg', (r.stderr.strip().splitlines() or ['?'])[-1])
