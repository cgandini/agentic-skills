# Builds the CAD template: architecture-template.dxf (then .dwg with dxf2dwg, from LibreDWG).
# Usage: <python with ezdxf> create_dxf_template.py <output_folder>
# It holds: A-* layers with colour and lineweight (pens), the ARQ text style, the ARQ100 and ARQ50
# dimension styles (oblique ticks, decimal comma, 2 decimals), metres as units (1 unit = 1 m) and,
# in the "A3" paper space, an A3 landscape frame with a title block (rotulo) whose fields are filled per project.
# The labels on the sheet are in Spanish, as the Argentine sets this style comes from.
import sys, os, ezdxf
from ezdxf.enums import TextEntityAlignment as TA
out = sys.argv[1] if len(sys.argv) > 1 else '.'
CAPAS = {  # name: (ACI colour, lineweight in hundredths of a mm) -- pen = printed lineweight
    'A-MURO': (7, 50), 'A-MURO-RELLENO': (8, 0), 'A-MURO-EXIST': (7, 35), 'A-MURO-DEMOLER': (1, 18),
    'A-ABERTURA': (4, 25), 'A-ABERTURA-ALTA': (4, 18), 'A-MUEBLE': (8, 13), 'A-SANITARIO': (8, 13),
    'A-SOLADO': (8, 9), 'A-PLATAFORMA': (33, 25), 'A-TECHO-PROY': (30, 18), 'A-VISTA': (7, 18),
    'A-TERRENO': (7, 50), 'A-NIVEL': (1, 13), 'A-EJE': (8, 9), 'A-LIMITE': (6, 18), 'A-RETIRO': (6, 13),
    'A-COTA': (2, 13), 'A-TEXTO': (7, 18), 'A-LOCAL': (7, 18), 'A-CODIGO': (6, 18), 'A-ROTULO': (7, 25),
    'A-MARCO': (7, 60),
}
doc = ezdxf.new('R2013', setup=True)
doc.units = ezdxf.units.M
doc.header['$MEASUREMENT'] = 1; doc.header['$LUNITS'] = 2; doc.header['$INSUNITS'] = 6
doc.header['$LTSCALE'] = 0.5; doc.header['$LWDISPLAY'] = 1
for n, (c, lw) in CAPAS.items():
    doc.layers.add(n, color=c, lineweight=lw)
for n in ('A-TECHO-PROY', 'A-ABERTURA-ALTA', 'A-RETIRO', 'A-MURO-DEMOLER'):
    doc.layers.get(n).dxf.linetype = 'DASHED'
for n in ('A-EJE', 'A-LIMITE'):
    doc.layers.get(n).dxf.linetype = 'DASHDOT'
doc.styles.add('ARQ', font='arialn.ttf')
ds = doc.dimstyles.new('ARQ100')
for k, v in dict(dimtxsty='ARQ', dimtxt=0.18, dimtsz=0.08, dimasz=0.08, dimexo=0.06, dimexe=0.10,
                 dimgap=0.04, dimtad=1, dimdec=2, dimdsep=ord(','), dimzin=0, dimclrd=2, dimclre=2,
                 dimclrt=7, dimlunit=2, dimtih=0, dimtoh=0).items():
    setattr(ds.dxf, k, v)
ds50 = doc.dimstyles.duplicate_entry('ARQ100', 'ARQ50')
ds50.dxf.dimtxt = 0.09; ds50.dxf.dimtsz = 0.04; ds50.dxf.dimexe = 0.05; ds50.dxf.dimexo = 0.03

msp = doc.modelspace()
t = msp.add_text('DIBUJAR EN METROS (1 unidad = 1 m). Muros en A-MURO + relleno en A-MURO-RELLENO.',
                 height=0.2, dxfattribs={'layer': 'A-TEXTO', 'style': 'ARQ'})
t.set_placement((0, -2))

# Paper space, A3 landscape (mm)
ps = doc.layouts.new('A3')
ps.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units='mm')
def L(p, q, capa='A-MARCO'): ps.add_line(p, q, dxfattribs={'layer': capa})
def R(x, y, w, h, capa='A-ROTULO'): ps.add_lwpolyline([(x, y), (x+w, y), (x+w, y+h), (x, y+h)], close=True, dxfattribs={'layer': capa})
def T(x, y, s, h=2.5, capa='A-ROTULO', al=TA.LEFT):
    e = ps.add_text(s, height=h, dxfattribs={'layer': capa, 'style': 'ARQ'}); e.set_placement((x, y), align=al)
R(10, 10, 400, 277, 'A-MARCO')                    # frame with a 10 mm margin
rx, ry, rw = 300, 10, 110                          # title block, bottom right
filas = [('OBRA', '<NOMBRE DE LA OBRA>'), ('UBICACION', '<parcela / localidad / provincia>'),
         ('PROPIETARIO', '<a completar>'), ('PROYECTO', '<estudio / profesional / matricula>'),
         ('CONTENIDO', '<PLANTA / VISTAS / CORTES>'), ('ESCALA', '1:100'), ('FECHA', '<dd/mm/aaaa>'),
         ('LAMINA', '<N> de <T>')]
h = 7
for i, (k, v) in enumerate(filas):
    y = ry + h * i
    R(rx, y, rw, h)
    T(rx + 2, y + 4.3, k, 1.8); T(rx + 28, y + 2.2, v, 2.6)
    L((rx + 26, y), (rx + 26, y + h), 'A-ROTULO')
R(rx, ry + h * len(filas), rw, 22)
T(rx + 2, ry + h * len(filas) + 15, 'SUPERFICIES', 1.8)
T(rx + 2, ry + h * len(filas) + 10, 'Cubierta: <m2>   Semicubierta (100%): <m2>', 2.2)
T(rx + 2, ry + h * len(filas) + 5, 'Las cotas prevalecen sobre las medidas a escala. Verificar en obra.', 1.8)
# Viewport of the drawing at 1:100 (1 m of the model = 10 mm on paper)
ps.add_viewport(center=(155, 148), size=(280, 260), view_center_point=(10, 5), view_height=26.0)

os.makedirs(out, exist_ok=True)
p = os.path.join(out, 'architecture-template.dxf'); doc.saveas(p); print(p)
