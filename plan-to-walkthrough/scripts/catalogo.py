"""Picture of every piece of the library. Run it again after adding or changing one.

    B -b -P catalogo.py -- folder [names,with,commas]      one picture per piece, about 2 s each
    P catalogo.py folder                                   joins them in biblioteca/catalogo.jpg
"""
import json, math, os, sys
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K); sys.dont_write_bytecode = True; BIB = os.path.join(os.path.dirname(K), 'biblioteca'); C = json.load(open(BIB + '/catalogo.json'))
MUESTRA = {'vestidor abierto': dict(op={'modulos': ['corto', 'cajones', 'zapatos'], 'cajas': 'tela'}), 'mueble tv': dict(z=.24), 'alacena': dict(z=1.5, op={'campana': .4}), 'nicho abierto': dict(z=1.5), 'lampara ratan campana': dict(z=.6), 'lampara ratan ovalada': dict(z=.6), 'lampara domo': dict(z=.6), 'lampara cono': dict(z=.6), 'lampara cesto': dict(z=.6), 'laptop': dict(z=.02), 'pulsador': dict(z=.1)}
try: import bpy
except ImportError: bpy = None
if bpy:
    a = sys.argv[sys.argv.index('--') + 1:]; import modelo as m, piezas; from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); mat = m.Materiales({'materiales': {'fondo': {'color': '#D9D4CB', 'rugosidad': .9}}, '_dir': K}); scn = bpy.context.scene
    m.objeto('Fondo', [(-9, 9, 0), (9, 9, 0), (9, -2, 0), (-9, -2, 0), (-9, -2, 7), (9, -2, 7)], [[0, 1, 2, 3][::-1], [3, 2, 5, 4][::-1]], [mat('fondo')], [0, 0], 'Exterior')
    w = m.con_nodos(bpy.data.worlds.new('w')); scn.world = w; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.8, .85, 1, 1); next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[1].default_value = .45
    q = bpy.data.lights.new('l', 'AREA'); q.energy = 420; q.size = 3; o = bpy.data.objects.new('l', q); o.location = (3.5, 4.5, 4.5); o.rotation_euler = (Vector((0, 0, .5)) - o.location).to_track_quat('-Z', 'Y').to_euler(); scn.collection.objects.link(o)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); scn.collection.objects.link(cam); scn.camera = cam; cd.lens = 50; r = scn.render; r.engine = 'CYCLES'; scn.cycles.samples = 32; scn.cycles.transparent_max_bounces = 64; scn.cycles.use_denoising = True
    try: p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; scn.cycles.device = 'GPU'
    except Exception: pass
    r.resolution_x, r.resolution_y = 480, 400; scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; os.makedirs(a[0], exist_ok=True)
    for n in (a[1].split(',') if len(a) > 1 else C):
        antes = set(bpy.data.objects); x = MUESTRA.get(n, {}); med = C[n]['medidas']; z = x.get('z', 0); M = m.marco_local((0, 0), (1, 0), z)
        try: piezas.construir(dict(id=n, datos=dict(pieza=n, op=x.get('op', {})), med=med, z0=z, z1=z + med[2], c=(0, 0), eje=(1, 0)), M, mat, dict(clase='mueble', mueble=n))
        except piezas.FaltaModelo as e:
            print('SKIPPED', n, e, flush=True); [bpy.data.objects.remove(o) for o in set(bpy.data.objects) - antes]; continue
        bpy.context.view_layer.update()
        nue = [o for o in bpy.data.objects if o not in antes]; E = [o.matrix_world @ Vector(c) for o in nue for c in o.bound_box]; lo, hi = [min(e[i] for e in E) for i in range(3)], [max(e[i] for e in E) for i in range(3)]
        c = Vector([(p + q) / 2 for p, q in zip(lo, hi)]); d = max(math.dist(lo, hi), .2); cam.location = c + Vector((.55, 1, .42)).normalized() * d * (2.0 if hi[2] - lo[2] > .6 * d else 1.6); cam.location.z = max(cam.location.z, .12); cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.clip_start = .01
        r.filepath = f'{a[0]}/{n}.png'; r.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); print('PIEZA', n, len(nue), [round(q - p, 2) for p, q in zip(lo, hi)], 'pedido', med, flush=True)
        for o in nue: bpy.data.objects.remove(o)
elif __name__ == '__main__':
    from PIL import Image, ImageDraw, ImageFont
    if len(sys.argv) < 2 or not os.path.isdir(sys.argv[1]): sys.exit(__doc__)
    col, w, h = 6, 320, 306; L = [n for n in C if os.path.exists(f'{sys.argv[1]}/{n}.png')]
    if not L: sys.exit(f'no piece pictures in {sys.argv[1]}: run the Blender step first')
    falta = [n for n in C if n not in L]; destino = BIB + '/catalogo.jpg' if not falta else os.path.join(sys.argv[1], 'catalogo.jpg')   # a partial sheet never replaces the library's
    if falta: print(f'{len(falta)} pieces have no picture ({", ".join(falta[:6])}...): writing {destino}, not the library sheet')
    im = Image.new('RGB', (col * w, -(-len(L) // col) * h), 'white'); d = ImageDraw.Draw(im)
    try: f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 18)
    except OSError: f = ImageFont.load_default()
    for i, n in enumerate(L): x, y = i % col * w, i // col * h; im.paste(Image.open(f'{sys.argv[1]}/{n}.png').convert('RGB').resize((w - 8, 260)), (x + 4, y + 4)); d.text((x + 8, y + 272), n, fill='#222', font=f)
    im.save(destino, quality=88); print(destino, im.size)
