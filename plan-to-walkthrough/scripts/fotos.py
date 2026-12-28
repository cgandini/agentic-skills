"""Stills of a house built with modelo.py: one good picture per room, the outside, the plan from above and the cut-away view.

    P fotos.py planta.json --proponer                                      writes fotos.json with a first camera for every room and four outside
    B -b -P fotos.py -- fotos.json [names,with,commas | todas] [width 960] [samples 24] [folder pruebas]
    P fotos.py --hoja folder hoja.jpg [names,with,commas]                  contact sheet

Try at 960 and 24 samples (seconds each), correct the cameras, and only then 1920 and 64 into "finales".
fotos.json: {"modelo": "modelo.blend", "luz": {...}, "tomas": {name: {"ojo": [x, y, z], "mira": [x, y, z], "lente": 18, "expo": 0.4, "aspecto": 0.5625, "corte": 0}}}
    ojo, mira   metres of planta.json. The camera stays level and the picture is shifted, so verticals stay vertical
    lente       mm: 17 to 22 in a room, 50 for a bathroom seen from outside it, 22 to 30 for a facade
    expo        stops: +0.3 to +0.5 in a room, +0.9 in a bathroom, -0.8 to -1.0 outside with full sun, +0.2 to +0.5 on a side in the shade
    aspecto     height / width. corte: metres in front of the camera that are not drawn: that is how a small bathroom is seen from afar, through its wall
    ocultar     names of pieces that are in the way, for this picture only
"planta" and "axonometria" as names take the roof off and cut the walls at 1.20 m; they only need "ojo" and "mira" ("axonometria") or nothing ("planta").
"""
import json, math, os, sys, time
K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K); sys.dont_write_bytecode = True
try: import bpy
except ImportError: bpy = None


def proponer(ruta):
    import modelo as m
    av = m.Avisos(); pl = m.leer(ruta, av); casa = m.resolver(pl, av) if not av.errores else sys.exit(av.mostrar())
    T = {}; X = [p for q in casa['muros'] for p in (q['a'], q['b'])]; x0, y0 = min(p[0] for p in X), min(p[1] for p in X); x1, y1 = max(p[0] for p in X), max(p[1] for p in X); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    altos = [f['pol'] for f in casa['muebles'] if f['z1'] > 1.3 and f['z0'] < 1.6]
    for q in casa['ambientes']:
        if q['datos'].get('abierto'): continue
        P = q['pol']; c = sum(P) / len(P); mejor = None                         # from the corner with the longest view to the opposite one
        for e in P:
            d = c - e; l = math.hypot(*d)
            if l < .5: continue
            o = e + d / l * min(.55, l * .4)
            if any(m.dentro(k, o) for k in altos) or not m.dentro(P, o): continue
            for g in P:
                v = math.hypot(*(g - o))
                if m.dentro(P, (o + g) / 2) and (mejor is None or v > mejor[0]): mejor = (v, o, o + (g - o) * .85)
        if mejor:
            chico = m.area(P) < 6; v, o, t = mejor
            T[q['id']] = dict(ojo=[round(float(o[0]), 2), round(float(o[1]), 2), 1.45], mira=[round(float(t[0]), 2), round(float(t[1]), 2), 1.15], lente=17 if chico else 19, expo=.9 if chico else .4, aspecto=1.2 if chico else .5625)
    r = max(x1 - x0, y1 - y0); sol = casa['ext'].get('sol', {}).get('rumbo', 320); rumbos = dict(norte=0, este=90, sur=180, oeste=270)
    for n, (dx, dy) in dict(sur=(.35, -1), norte=(-.35, 1), este=(1, .35), oeste=(-1, -.35)).items():
        T['fuera ' + n] = dict(ojo=[round(cx + dx * ((x1 - x0) / 2 + r * .75 * abs(dx)), 2), round(cy + dy * ((y1 - y0) / 2 + r * .75 * abs(dy)), 2), 1.4], mira=[round(cx, 2), round(cy, 2), 1.7], lente=26, expo=-.8 if math.cos(math.radians(sol - rumbos[n])) > .25 else .3, aspecto=.5625)   # a side in the shade needs one stop more
    T['planta'] = {}; T['axonometria'] = dict(ojo=[round(cx - r * .9, 2), round(cy - r * 1.1, 2), round(r * 1.2, 2)], mira=[round(cx, 2), round(cy, 2), 0], lente=32, expo=-.6, aspecto=.5625)
    s = os.path.join(pl['_dir'], 'fotos.json')
    if os.path.exists(s): sys.exit(f'{s} already exists: it is not overwritten')
    with open(s, 'w') as f:
        f.write('{\n "modelo": "modelo.blend",\n "luz": {"ventana": 8, "cielorraso": 1.6, "blanco": 5900},\n "tomas": {\n' + ',\n'.join(f'  {json.dumps(n, ensure_ascii=False)}: {json.dumps(d)}' for n, d in T.items()) + '\n }\n}\n')
    print(s, len(T), 'cameras: a first guess, look at them small and correct')


def hoja(carpeta, salida, nombres=None):
    from PIL import Image, ImageDraw, ImageFont
    try: letra = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 22)
    except OSError: letra = ImageFont.load_default(22)
    L = nombres or sorted(f[:-4] for f in os.listdir(carpeta) if f.endswith('.png')); w, h = 900, 506; im = Image.new('RGB', (2 * w, (len(L) + 1) // 2 * h), '#222'); d = ImageDraw.Draw(im)
    for i, n in enumerate(L):
        q = Image.open(f'{carpeta}/{n}.png').convert('RGB'); q.thumbnail((w, h)); x, y = i % 2 * w, i // 2 * h; im.paste(q, (x, y)); d.text((x + 10, y + 8), n, fill='#ff4030', font=letra)
    im.save(salida, quality=88); print(salida, im.size)


def sacar(a):
    a += ['', 'todas', '960', '24', 'pruebas'][len(a):]; ruta, cuales, W, MU, carpeta = os.path.abspath(a[0]), a[1], int(a[2]), int(a[3]), a[4]; B = os.path.dirname(ruta)
    import modelo as m, gancho_modelo as G
    from mathutils import Vector
    D = json.load(open(ruta)); T = D['tomas']; os.makedirs(f'{B}/{carpeta}', exist_ok=True); L = list(T) if cuales == 'todas' else cuales.split(',')
    mal = [n for n in L if n not in T]
    if mal: sys.exit(f'not in fotos.json: {mal}')
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B, D.get('modelo', 'modelo.blend'))); scn = bpy.context.scene
    r = B + '/recorrido.json'; proy = json.load(open(r)) if os.path.exists(r) else {'cuartos': []}; proy.update(modelo=D.get('modelo', 'modelo.blend'), _dir=B, luz=D.get('luz', {}))
    G.configurar(proy); G.armar('cycles'); G.preparar('cycles', W, MU); scn.render.image_settings.file_format = 'PNG'; scn.render.use_persistent_data = True
    cd = bpy.data.cameras.new('foto'); cam = bpy.data.objects.new('foto', cd); scn.collection.objects.link(cam); scn.camera = cam; cd.clip_end = 400
    # the sky that the camera sees is lighter than the one that gives the light: with the exposure right for white walls, a sky picture comes out almost black
    q = scn.world.node_tree; fo = next(x for x in q.nodes if x.type == 'BACKGROUND'); sal = next(x for x in q.nodes if x.type == 'OUTPUT_WORLD'); hs = q.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .62
    hs.inputs['Color'].default_value = fo.inputs[0].default_value
    if fo.inputs[0].links: q.links.new(fo.inputs[0].links[0].from_socket, hs.inputs['Color'])
    h2 = q.nodes.new('ShaderNodeHueSaturation'); h2.inputs['Saturation'].default_value = D.get('azul', .45)            # and its light is less blue, or white walls in the shade come out blue
    if fo.inputs[0].links: q.links.new(fo.inputs[0].links[0].from_socket, h2.inputs['Color']); q.links.new(h2.outputs[0], fo.inputs[0])
    f2 = q.nodes.new('ShaderNodeBackground'); f2.inputs[1].default_value = fo.inputs[1].default_value * D.get('cielo', 2.6); lp = q.nodes.new('ShaderNodeLightPath'); mx = q.nodes.new('ShaderNodeMixShader'); antes = sal.inputs['Surface'].links[0].from_socket
    for x, y in ((hs.outputs[0], f2.inputs[0]), (lp.outputs['Is Camera Ray'], mx.inputs[0]), (antes, mx.inputs[1]), (f2.outputs[0], mx.inputs[2]), (mx.outputs[0], sal.inputs['Surface'])): q.links.new(x, y)
    # lawn in full sun paints green every white wall in the shade: what bounces off it is almost grey, what the camera sees stays green
    for mt in bpy.data.materials:
        if not mt.use_nodes or 'pasto' not in mt.name.lower(): continue
        NO, LI = mt.node_tree.nodes, mt.node_tree.links; b = next((x for x in NO if x.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        c = b.inputs['Base Color']; k = NO.new('ShaderNodeMix'); k.data_type = 'RGBA'; lp0 = NO.new('ShaderNodeLightPath'); LI.new(lp0.outputs['Is Diffuse Ray'], k.inputs[0]); k.inputs[6].default_value = c.default_value; k.inputs[7].default_value = (.13, .125, .10, 1)
        if c.links: LI.new(c.links[0].from_socket, k.inputs[6])
        LI.new(k.outputs[2], c)
    de_arriba = ('planta', 'axonometria'); L.sort(key=lambda n: n in de_arriba); cortado = False
    muros = [o for o in bpy.data.objects if o.get('clase') == 'muro']; E = [o.matrix_world @ Vector(c) for o in muros for c in o.bound_box]; x0, x1, y0, y1 = min(e.x for e in E), max(e.x for e in E), min(e.y for e in E), max(e.y for e in E)
    for n in L:
        t = T[n]
        if n in de_arriba and not cortado:                                      # roof off, walls cut, plants whole (cutting every leaf takes minutes)
            for o in bpy.data.objects:
                if o.get('movil') == 'techo' or o.name.startswith('Suave '): o.hide_render = True
            verde = [o for o in bpy.data.objects if o.name.startswith(('Mueble arbol', 'Mueble mata'))]
            for o in verde: o.users_collection[0].objects.unlink(o)
            m.seccionar(); cortado = True
            for o in verde: scn.collection.objects.link(o)
            for o in bpy.data.objects:
                if o.get('clase') == 'terreno': o.hide_render = False
        fuera = [o for o in bpy.data.objects if o.get('mueble') in t.get('ocultar', []) and not o.hide_render]
        for o in fuera: o.hide_render = True
        cd.clip_start = t.get('corte') or .05; asp = t.get('aspecto', .5625); cd.shift_y = 0
        if n == 'planta':
            m_ = 3; w, h = x1 - x0 + 2 * m_, y1 - y0 + 2 * m_; cam.location = ((x0 + x1) / 2, (y0 + y1) / 2, 40); cam.rotation_euler = (0, 0, 0); cd.type = 'ORTHO'; cd.ortho_scale = max(w, h); k = W / max(w, h); tam = (int(w * k), int(h * k)); expo = t.get('expo', -.35)
        else:
            o, v = Vector(t['ojo']), Vector(t['mira']); d = v - o; cd.type = 'PERSP'; cd.lens = t.get('lente', 20); cam.location = o; expo = t.get('expo', .4); tam = (W, int(W * asp))
            if n != 'axonometria': cd.shift_y = d.z / d.to_2d().length * cd.lens / 36 / max(1, asp); d.z = 0
            cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        scn.render.resolution_x, scn.render.resolution_y = tam; scn.render.resolution_percentage = 100; scn.view_settings.exposure = expo; scn.render.filepath = f'{B}/{carpeta}/{n}.png'
        z = time.time(); bpy.ops.render.render(write_still=True); print('FOTO', n, round(time.time() - z, 1), 's', flush=True)
        for o in fuera: o.hide_render = False


if __name__ == '__main__':
    a = sys.argv[1:] if bpy is None else sys.argv[sys.argv.index('--') + 1:]
    if '--proponer' in a: proponer(a[0])
    elif a and a[0] == '--hoja': hoja(a[1], a[2], a[3].split(',') if len(a) > 3 else None)
    elif bpy and a: sacar(a)
    else: print(__doc__)
