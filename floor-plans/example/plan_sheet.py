"""Drawing helpers for A3 architectural sheets in SVG, in the house style of floor-plans (SKILL.md, section 3):
black line on white, four pens, a narrow technical font, no decorative colour.

Sheet units are millimetres (420 x 297, y down). Every dimension text is registered so that verificar()
can say whether it lands on a line or on another text before the sheet is delivered.
Copy what you need into a project; do not import this file from the skill folder.
"""
import math
from house import sub, add, mul, length as largo, unit, num

# ---- Pens (mm on A3 paper) ----
PEN_F = 0.12   # finest: dimensions, hatching, reference lines, callouts
PEN_T = 0.20   # fine: openings, furniture, table rules
PEN_M = 0.35   # medium: elevation outlines, roof, table frames
PEN_G = 0.60   # thick: ground line, sheet frame, title block
# ---- Colour: black and greys only ----
NEGRO = '#000000'; TINTA = NEGRO
GRIS = '#555555'      # secondary text
GRIS_M = '#8c8c8c'    # furniture, soft hatching
GRIS_C = '#c4c4c4'    # thin table rules
FUENTE = "'Arial Narrow', Arial, Helvetica, sans-serif"
HOJA = (420, 297)   # A3 landscape, mm
# ---- Text sizes (mm) ----
T_TIT, T_SUB, T_NOM, T_CUERPO, T_COTA, T_NOTA = 4.2, 2.6, 2.4, 2.0, 1.9, 1.7
def tw(t, tam): return len(t) * tam * 0.47   # estimated width of a text (Arial Narrow)
def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;')

DEFS = ('<defs>'
        '<pattern id="suelo" width="1.4" height="1.4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.4" stroke="#000" stroke-width="0.12"/></pattern>'
        '<pattern id="semi" width="1.8" height="1.8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.8" stroke="#000" stroke-width="0.13"/></pattern>'
        '<pattern id="punto" width="1.7" height="1.7" patternUnits="userSpaceOnUse"><circle cx="0.85" cy="0.85" r="0.12" fill="#777"/></pattern>'
        '<pattern id="deck" width="20" height="1.5" patternUnits="userSpaceOnUse"><line x1="0" y1="0.75" x2="20" y2="0.75" stroke="#9a9a9a" stroke-width="0.08"/></pattern>'
        '<pattern id="chapa" width="20" height="3.0" patternUnits="userSpaceOnUse"><line x1="0" y1="1.5" x2="20" y2="1.5" stroke="#a0a0a0" stroke-width="0.07"/></pattern>'
        '<pattern id="cantero" width="1.6" height="1.6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.6" stroke="#8c8c8c" stroke-width="0.1"/></pattern>'
        '</defs>')


class Hoja:
    def __init__(s):
        s.e = []; s.lin = []; s.txt = []
    def w(s, x): s.e.append(x)
    def linea(s, p, q, ancho=PEN_F, color=NEGRO, dash=None, reg=False):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        s.w(f'<line x1="{p[0]:.2f}" y1="{p[1]:.2f}" x2="{q[0]:.2f}" y2="{q[1]:.2f}" stroke="{color}" stroke-width="{ancho}"{d}/>')
        if reg: s.lin.append((p, q))
    def poli(s, pts, ancho=PEN_T, color=NEGRO, fill='none', dash=None, cerrar=True):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        tag = 'polygon' if cerrar else 'polyline'
        s.w(f'<{tag} points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="{fill}" stroke="{color}" stroke-width="{ancho}"{d} stroke-linejoin="round"/>')
    def texto(s, p, t, tam=T_CUERPO, ang=0, anc='middle', color=NEGRO, peso=400, base='auto', esp=0, reg=None):
        r = f' transform="rotate({ang:.2f} {p[0]:.2f} {p[1]:.2f})"' if ang else ''
        ls = f' letter-spacing="{esp}"' if esp else ''
        s.w(f'<text x="{p[0]:.2f}" y="{p[1]:.2f}" font-size="{tam}" text-anchor="{anc}" fill="{color}" font-weight="{peso}" dominant-baseline="{base}"{ls}{r}>{esc(t)}</text>')
        if reg is not None: s.txt.append(reg)
    def svg(s):
        return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{HOJA[0]}mm" height="{HOJA[1]}mm" viewBox="0 0 {HOJA[0]} {HOJA[1]}" font-family="{FUENTE}">' + DEFS
                + '\n'.join(s.e) + '</svg>')


# ---- Dimension check: no dimension text lands on a line or on another text ----
def _rect_pisa(c, w, h_, ang, p, q):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    def loc(pt):
        dx, dy = pt[0] - c[0], pt[1] - c[1]
        return (dx * ca + dy * sa, -dx * sa + dy * ca)
    (x0, y0), (x1, y1) = loc(p), loc(q)
    hw, hh = w / 2, h_ / 2
    t0, t1 = 0.0, 1.0
    for d0, d1, lo, hi in ((x0, x1, -hw, hw), (y0, y1, -hh, hh)):
        dd = d1 - d0
        if abs(dd) < 1e-9:
            if d0 < lo or d0 > hi: return False
        else:
            ta, tb = (lo - d0) / dd, (hi - d0) / dd
            if ta > tb: ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
            if t0 > t1: return False
    return True


def _rects_pisan(a, b):
    # a, b = (centre, w, h, angle): separating axis test
    def esq(r):
        c, w, h_, ang = r; t = math.radians(ang); ca, sa = math.cos(t), math.sin(t)
        return [(c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca) for dx, dy in ((-w/2, -h_/2), (w/2, -h_/2), (w/2, h_/2), (-w/2, h_/2))]
    for r in (a, b):
        t = math.radians(r[3])
        for ax in ((math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))):
            pa = [p[0] * ax[0] + p[1] * ax[1] for p in esq(a)]; pb = [p[0] * ax[0] + p[1] * ax[1] for p in esq(b)]
            if max(pa) < min(pb) or max(pb) < min(pa): return False
    return True


def verificar(nombre, h):
    malos = 0
    for i, (c, w, h_, ang, t) in enumerate(h.txt):
        for (p, q) in h.lin:
            if _rect_pisa(c, w, h_, ang, p, q):
                print(f'  [dimension] {nombre}: text "{t}" lands on a line at {c[0]:.1f},{c[1]:.1f}'); malos += 1; break
        for (c2, w2, h2, a2, t2) in h.txt[i + 1:]:
            if _rects_pisan((c, w, h_, ang), (c2, w2, h2, a2)):
                print(f'  [dimension] {nombre}: text "{t}" lands on the text "{t2}"'); malos += 1
    print(f'{nombre}: {len(h.txt)} dimension texts, {malos} clashes')
    return malos


def cota_base(h, A_, B_, desde_a=None, desde_b=None, texto='', tam=T_COTA):
    """Dimension between A_ and B_ (points of the dimension line). Extension lines start at 'desde_*'.
    The text sits above the line (in its reading direction), with clearance."""
    u = unit(sub(B_, A_)); n = (-u[1], u[0])
    for Q, Po in ((A_, desde_a), (B_, desde_b)):
        if Po is not None and largo(sub(Q, Po)) > 1.8:
            d = unit(sub(Q, Po))
            h.linea(add(Po, mul(d, 0.8)), add(Q, mul(d, 0.6)), PEN_F, reg=True)
    h.linea(A_, B_, PEN_F, reg=True)
    for Q in (A_, B_):  # architectural oblique tick
        d = mul(unit(add(u, n)), 0.9)
        h.linea(sub(Q, d), add(Q, d), PEN_T, reg=True)
    ang = math.degrees(math.atan2(u[1], u[0]))
    if ang > 90 - 1e-6: ang -= 180
    if ang < -90 - 1e-6: ang += 180
    up = (math.sin(math.radians(ang)), -math.cos(math.radians(ang)))
    m = mul(add(A_, B_), 0.5)
    GAP = 0.9
    base = add(m, mul(up, GAP))
    w_ = tw(texto, tam); alt = tam * 0.72
    cen = add(m, mul(up, GAP + alt / 2))
    h.texto(base, texto, tam, ang, reg=(cen, w_, alt, ang, texto))


def cota(h, P0, P1, off, texto, tam=T_COTA, ext=True):
    """Aligned dimension between P0 and P1 (sheet mm), moved 'off' mm to the left of P0->P1."""
    u = unit(sub(P1, P0)); n = (-u[1], u[0])
    A_ = add(P0, mul(n, off)); B_ = add(P1, mul(n, off))
    cota_base(h, A_, B_, P0 if ext and abs(off) > 1.8 else None, P1 if ext and abs(off) > 1.8 else None, texto, tam)


def cadena_h(h, puntos, y_linea, textos):
    """Horizontal chain: puntos = consecutive [(x, y_object)]; the line runs at y_linea."""
    for (a, b), t in zip(zip(puntos, puntos[1:]), textos):
        cota_base(h, (a[0], y_linea), (b[0], y_linea), (a[0], a[1]), (b[0], b[1]), t)


def cadena_v(h, puntos, x_linea, textos):
    """Vertical chain: puntos = [(y, x_object)] from bottom to top (sheet y decreasing)."""
    for (a, b), t in zip(zip(puntos, puntos[1:]), textos):
        cota_base(h, (x_linea, a[0]), (x_linea, b[0]), (a[1], a[0]), (b[1], b[0]), t)


def tabla(h, x, y, cols, filas, ancho=136.0, alto=4.7, tam=T_CUERPO, negrita_col0=False):
    """cols = [(title, dx, anchor)]; filas = lists of texts (a tuple (1, [...]) is a bold row). Returns the last y."""
    h.linea((x, y - 3.6), (x + ancho, y - 3.6), PEN_M)
    for t, dx, an in cols: h.texto((x + dx, y), t, tam, anc=an, peso=700)
    h.linea((x, y + 1.6), (x + ancho, y + 1.6), PEN_T)
    for f in filas:
        y += alto
        negro = isinstance(f, tuple)
        f = f[1] if negro else f
        for (t, dx, an), v in zip(cols, f): h.texto((x + dx, y), v, tam, anc=an, peso=700 if negro else 400)
        h.linea((x, y + 1.6), (x + ancho, y + 1.6), PEN_F, color=GRIS_C)
    h.linea((x, y + 1.6), (x + ancho, y + 1.6), PEN_M)
    return y + 1.6

def titulo_seccion(h, x, y, t):
    h.texto((x, y), t, T_SUB, anc='start', peso=700, esp=0.25)

def notas(h, x, y, lineas, tam=T_NOTA, paso=3.3, color=GRIS):
    for t in lineas:
        h.texto((x, y), t, tam, anc='start', color=color); y += paso
    return y

def circ_num(h, c, n, r=2.5, tam=2.3):
    h.w(f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{r}" fill="white" stroke="{NEGRO}" stroke-width="{PEN_T}"/>')
    h.texto(c, str(n), tam, base='central', peso=700)

def rotulo_local(h, q, n, nombre, linea2=None):
    ancho = max(tw(nombre, T_NOM) + len(nombre) * 0.15, tw(linea2 or '', T_NOTA + 0.2)) + 3
    h.w(f'<rect x="{q[0]-ancho/2:.2f}" y="{q[1]-9.3:.2f}" width="{ancho:.2f}" height="{14.0 if linea2 else 10.8:.2f}" fill="white" fill-opacity="0.9"/>')
    circ_num(h, (q[0], q[1] - 6.0), n)
    h.texto((q[0], q[1] - 0.6), nombre, T_NOM, esp=0.15, peso=700)
    if linea2: h.texto((q[0], q[1] + 2.6), linea2, T_NOTA + 0.2)

def simbolo_nivel(h, c, texto, lado='der'):
    r = 1.7
    h.w(f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{r}" fill="white" stroke="{NEGRO}" stroke-width="{PEN_T}"/>')
    h.w(f'<path d="M{c[0]:.2f},{c[1]:.2f} L{c[0]+r:.2f},{c[1]:.2f} A{r},{r} 0 0 1 {c[0]:.2f},{c[1]+r:.2f} Z M{c[0]:.2f},{c[1]:.2f} L{c[0]-r:.2f},{c[1]:.2f} A{r},{r} 0 0 1 {c[0]:.2f},{c[1]-r:.2f} Z" fill="{NEGRO}"/>')
    h.linea((c[0] + r, c[1]), (c[0] + r + 14, c[1]), PEN_F)
    h.texto((c[0] + r + 1, c[1] - 0.9), texto, T_NOTA, anc='start')

def norte(h, nx, ny):
    h.w(f'<circle cx="{nx}" cy="{ny}" r="6" fill="none" stroke="{NEGRO}" stroke-width="{PEN_T}"/>')
    h.poli([(nx, ny - 6), (nx - 2.2, ny + 3), (nx, ny + 1.4), (nx + 2.2, ny + 3)], PEN_F, fill=NEGRO)
    h.texto((nx, ny - 8), 'N', 3, peso=700)

def barra(h, x, y, mm_por_m=10.0, metros=5):
    """Scale bar: 10 mm per metre is 1:100, 20 is 1:50."""
    for i in range(metros):
        h.w(f'<rect x="{x + i * mm_por_m:.2f}" y="{y}" width="{mm_por_m:.2f}" height="1.4" fill="{NEGRO if i % 2 == 0 else "white"}" stroke="{NEGRO}" stroke-width="{PEN_F}"/>')
        h.texto((x + i * mm_por_m, y + 4.2), str(i), T_NOTA)
    h.texto((x + metros * mm_por_m, y + 4.2), f'{metros} m', T_NOTA)

def flecha(h, p, q, ancho=PEN_T):
    h.linea(p, q, ancho)
    u = unit(sub(q, p)); n = (-u[1], u[0])
    base = sub(q, mul(u, 2.6))
    h.poli([q, add(base, mul(n, 0.9)), sub(base, mul(n, 0.9))], PEN_F, fill=NEGRO)


def rotulo(h, obra, subtitulo, titulo, escala, n, total, fecha):
    """Sheet frame and title block, bottom right: obra, ubicacion/subtitle, content, scale, date, 'Lamina N de T'."""
    x, y, w_, h_ = 272, 262, 136, 25
    h.w(f'<rect x="10" y="10" width="400" height="277" fill="none" stroke="{NEGRO}" stroke-width="{PEN_G}"/>')
    h.w(f'<rect x="{x}" y="{y}" width="{w_}" height="{h_}" fill="white" stroke="{NEGRO}" stroke-width="{PEN_M}"/>')
    h.linea((x, y + 11), (x + w_, y + 11), PEN_T)
    h.linea((x + 96, y + 11), (x + 96, y + h_), PEN_T)
    h.texto((x + 4, y + 5.4), obra.upper(), 4.0, anc='start', peso=700, esp=0.3)
    h.texto((x + 4, y + 9.2), subtitulo, T_NOTA + 0.2, anc='start', color=GRIS)
    h.texto((x + 4, y + 16.8), titulo, T_SUB + 0.4, anc='start', peso=700)
    h.texto((x + 4, y + 21.8), 'Las cotas prevalecen sobre las medidas a escala. Verificar en obra.', T_NOTA, anc='start', color=GRIS)
    h.texto((x + 100, y + 16.8), f'Esc. {escala}', T_SUB, anc='start')
    h.texto((x + 100, y + 21.8), f'{fecha} · Lámina {n} de {total}', T_CUERPO, anc='start')


def html(paginas, titulo):
    """One A3 page per sheet, ready for Chrome --print-to-pdf."""
    return ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>' + esc(titulo) + '</title>'
            '<style>@page{size:420mm 297mm;margin:0}html,body{margin:0;padding:0}'
            '.p{width:420mm;height:297mm;page-break-after:always;break-after:page;overflow:hidden}</style></head><body>'
            + ''.join(f'<div class="p">{p.svg()}</div>' for p in paginas) + '</body></html>')
