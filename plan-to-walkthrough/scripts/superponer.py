"""Gate A when there is a CAD file: its lines in red over control-planta.jpg. Wall over wall, or the model is wrong.

    P superponer.py plano.dxf planta.json [--de x,y --a x,y [--giro 90]] [--espejo]

Metres. --de is a point of the drawing and --a the same point in planta.json; --giro turns the drawing (degrees, counter-clockwise) and --espejo mirrors x first.
Writes control-superpuesto.jpg next to planta.json. The DXF is read with ezdxf, by the Python in $CAD_PYTHON (default ~/.venvs/cad/bin/python if it exists, else this one), as in floor-plans.
"""
import argparse, json, math, os, subprocess, sys
_venv = os.path.expanduser('~/.venvs/cad/bin/python')
CAD_PYTHON = os.environ.get('CAD_PYTHON') or (_venv if os.path.exists(_venv) else sys.executable)   # a Python with ezdxf
from PIL import Image, ImageDraw
LEER = """import sys, json, ezdxf
from ezdxf import path
R = []
for e in ezdxf.readfile(sys.argv[1]).modelspace():
    if e.dxftype() in ('LINE', 'LWPOLYLINE', 'POLYLINE', 'ARC', 'CIRCLE') and not any(q and q in e.dxf.layer.upper() for q in sys.argv[2].upper().split(',')):
        try: R.append([(round(q.x, 4), round(q.y, 4)) for q in path.make_path(e).flattening(.02)])
        except Exception: pass
print(json.dumps(R))"""
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('dxf'); ap.add_argument('planta'); ap.add_argument('--de', default='0,0'); ap.add_argument('--a', default='0,0'); ap.add_argument('--giro', type=float, default=0); ap.add_argument('--espejo', action='store_true'); ap.add_argument('--sin', default='COTA,TEXT', help='layers left out')
a = ap.parse_args(); B = os.path.dirname(os.path.abspath(a.planta)); p = json.load(open(B + '/recorrido.json'))['plano']; k = p['px_m']; ox, oy = p['origen']
(dx, dy), (ax, ay) = (map(float, q.split(',')) for q in (a.de, a.a)); g = math.radians(a.giro); im = Image.open(B + '/control-planta.jpg').convert('RGB'); d = ImageDraw.Draw(im); n = 0
for P in json.loads(subprocess.run([CAD_PYTHON, '-c', LEER, a.dxf, a.sin], check=True, capture_output=True, text=True).stdout):
    Q = []
    for x, y in P:
        x, y = (-(x - dx) if a.espejo else x - dx), y - dy; x, y = x * math.cos(g) - y * math.sin(g) + ax, x * math.sin(g) + y * math.cos(g) + ay; Q.append(((x - ox) * k, (oy - y) * k))
    if len(Q) > 1: d.line(Q, fill=(255, 0, 0), width=1); n += 1
im.save(B + '/control-superpuesto.jpg', quality=90); print(B + '/control-superpuesto.jpg', n, 'lines')
