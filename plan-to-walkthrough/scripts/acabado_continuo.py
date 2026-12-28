#!/usr/bin/env python3
"""Runs the exact finish of a long continuous take from one file, acabado.json. No AI here: it only decides which stills go where and calls the other programs.

  acabado_continuo.py acabado.json hibrido 680,712 [folder]     those frames with what the existing stills already cover: the picture to finish in Nano Banana
  acabado_continuo.py acabado.json parte 0:400                  those frames finished, as PNG. Run it again to resume
  acabado_continuo.py acabado.json cadena 0:2307                fills and finishes in blocks of 120 while the base render is still running
  acabado_continuo.py acabado.json armar final.mp4 [0:445]      the video. It refuses to write it if a frame is missing
  acabado_continuo.py acabado.json captura 680=screen.jpg ...   saves a finished still and says how far each area moved from its 3D frame

To redo a stretch, give it a revision, never delete: --rev 2. The video always takes the newest revision of each frame.

acabado.json (paths from its own folder):
  { "pases": "pases/C01", "base": "cuadros/C01", "completa": "completa/C01", "salida": "acabado", "fijas": "fijas", "cuadros": 2307, "fps": 24, "salto": 4,
    "fotos": [[0,"C01-0000"], [64,"C01-0064"], [600,"T04-191",{"pases":"viejo/pases/T04","base":"viejo/cuadros/T04","cuadro":191}]],
    "solo_cerca": {"592": 25}, "margen": {}, "agua": true,
    "fondos": [[1190,1604,"P01-0000",{"pases":"paisaje/pases/P01","base":"paisaje/cuadros/P01","cuadro":0}]], "luz_fondo": 0.2 }
  fotos: [frame of the take, name of the still in "fijas"]. The third value is for a still that was made on another render of the same model.
  solo_cerca: from that still use only what is nearer than so many metres. For a still with a good room and a wrong landscape.
  agua: there is open water in the picture.
  fondos: from frame A to frame B, one finished landscape (rendered with gancho_paisaje.py, without the house) behind every window. luz_fondo: how much
          of the change of light of the 3D landscape it follows, 0 to 1."""
import argparse, json, os, re, subprocess, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); py = sys.executable


def tramo(s): a, b = s.split(':'); return int(a), int(b)


def leer(p):
    d = json.load(open(p)); os.chdir(os.path.dirname(os.path.abspath(p))); d['fotos'] = sorted(d['fotos'], key=lambda x: x[0]); return d


def orden(d, a, b, base, hilos):
    """The stills that can touch frames a..b: six before, five after."""
    F = [(f[0], f'{d["fijas"]}/{f[1]}.png', f[2] if len(f) > 2 else {'pases': d['pases'], 'base': d['base'], 'cuadro': f[0]}) for f in d['fotos']]
    falta = [p for _, p, _ in F if not os.path.exists(p)]
    if falta: sys.exit('missing stills: ' + ', '.join(falta))
    F = F[max(0, sum(k <= a for k, *_ in F) - 6):sum(k < b for k, *_ in F) + 5]; ks = {str(k) for k, *_ in F}; q = [py, AQUI + '/proyectar_exacto.py', '--pases', d['pases'], '--base', base]
    for k, p, o in F: q += ['--cuadro', f'{k}:{p}@{o["pases"]}@{o["base"]}@{o["cuadro"]}']
    for op, v in (('--margen', d.get('margen', {})), ('--solo-cerca', d.get('solo_cerca', {}))):
        v = {k: x for k, x in v.items() if k in ks}
        if v: q += [op, ','.join((['9'] if op == '--margen' else []) + [f'{k}:{x}' for k, x in v.items()])]
    for i, j, n, o in d.get('fondos', []):
        if j >= a and i < b: q += ['--fondo', f'{i}:{j}:{d["fijas"]}/{n}.png@{o["pases"]}@{o["base"]}@{o["cuadro"]}']
    if d.get('fondos'): q += ['--luz-fondo', str(d.get('luz_fondo', .2))]
    return q + (['--lago'] if d.get('agua') else []) + ['--hilos', str(hilos)]


def carpeta(d, rev): return d['salida'] + (f'/r{rev}' if rev > 1 else '/r1')


def completar(d, a, b, hilos): return subprocess.run([py, AQUI + '/completar_base.py', '--pases', d['pases'], '--base', d['base'], '--out', d['completa'], '--rango', f'{a}:{b}', '--hilos', str(hilos)]).returncode


def parte(d, a, b, rev, hilos):
    s = carpeta(d, rev); os.makedirs(s, exist_ok=True); return subprocess.Popen(orden(d, a, b, d['completa'], hilos) + ['--rango', f'{a}:{b}', '--png', s])


def cadena(d, a, fin, rev, hilos, paso=120, espera=5400):
    N, s, V, mal = d['cuadros'], d.get('salto', 4), [], 0
    while a < fin:
        b = min(a + paso, fin); m = min((b + s - 1) // s * s, (N - 1) // s * s); t0 = time.time()
        for q in range(a // s * s, m + 1, s):       # every rendered frame of the block, not only the last: the last one may have been rendered long before
            f = f'{d["base"]}/{q:04d}.png'
            while not (os.path.exists(f) and os.path.getsize(f)):
                if time.time() - t0 > espera: sys.exit(f'{f} did not arrive')
                time.sleep(5)
        time.sleep(2); mal |= completar(d, a, b, hilos)
        while sum(v.poll() is None for v in V) >= 2: time.sleep(2)
        V.append(parte(d, a, b, rev, hilos)); a = b
    return max([mal] + [v.wait() for v in V])


def armar(d, sal, a, b, crf):
    D = sorted((x for x in os.listdir(d['salida']) if re.fullmatch(r'r\d+', x)), key=lambda x: -int(x[1:])); F, falta, uso = [], [], {}
    for k in range(a, b):
        r = next((x for x in D if os.path.exists(f'{d["salida"]}/{x}/{k:04d}.png')), None)
        if r: F.append(f'{d["salida"]}/{r}/{k:04d}.png'); uso[r] = uso.get(r, 0) + 1
        else: falta.append(k)
    print(len(F), 'frames', uso, '| missing', len(falta), falta[:8])
    if falta: return 1
    q = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(d.get('fps', 24)), '-c:v', 'png', '-i', '-', '-c:v', 'libx264', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sal], stdin=subprocess.PIPE)
    for p in F: q.stdin.write(open(p, 'rb').read())
    q.stdin.close(); return q.wait()


def captura(d, pares):
    import cv2, numpy as np
    for x in pares:
        k, p = x.split('=', 1); k = int(k); b = cv2.imread(f'{d["base"]}/{k:04d}.png'); im = cv2.imread(p); h, w = b.shape[:2]
        if im is None: sys.exit('cannot read ' + p)
        if abs(im.shape[1] / im.shape[0] - w / h) > .01: sys.exit(f'{p}: crop the capture to the picture first, it is {im.shape[1]}x{im.shape[0]}')
        im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA); os.makedirs(d['fijas'], exist_ok=True); s = f'{d["fijas"]}/{os.path.basename(d["pases"])}-{k:04d}.png'; cv2.imwrite(s, im)
        e = cv2.createCLAHE(3, (8, 8)); g = lambda z: e.apply(cv2.cvtColor(z, 6)); o = cv2.DISOpticalFlow_create(1); o.setFinestScale(1); f = o.calc(g(b), g(im), None); m = np.hypot(f[..., 0], f[..., 1])
        print(s, '| shift per area, px:', ' / '.join(' '.join(f'{np.median(m[i * h // 4:(i + 1) * h // 4, j * w // 4:(j + 1) * w // 4]):.1f}' for j in range(4)) for i in range(4)), '(sky and water do not count; more than 2 on a wall: look at it)')
    return 0


if __name__ == '__main__':
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    P.add_argument('datos'); P.add_argument('modo', choices='hibrido parte cadena armar captura'.split()); P.add_argument('que', nargs='+'); P.add_argument('--rev', type=int, default=1); P.add_argument('--hilos', type=int, default=2); P.add_argument('--crf', type=int, default=16)
    a = P.parse_args(); d = leer(a.datos); q = a.que
    if a.modo == 'hibrido':
        F = [int(x) for x in q[0].split(',')]; out = q[1] if len(q) > 1 else 'hibridos'; os.makedirs(out, exist_ok=True); base = d['completa'] if all(os.path.exists(f'{d["completa"]}/{k:04d}.png') for k in F) else d['base']
        falta = [k for k in F if not os.path.exists(f'{base}/{k:04d}.png')]
        if falta: sys.exit(f'not rendered yet: {falta}')
        r = subprocess.run(orden(d, min(F), max(F) + 1, base, a.hilos) + ['--agua', '0', '--ver', q[0], out + '/hoja.jpg', '--png', out]).returncode
    elif a.modo == 'parte': r = parte(d, *tramo(q[0]), a.rev, a.hilos).wait()
    elif a.modo == 'cadena': r = cadena(d, *tramo(q[0]), a.rev, a.hilos)
    elif a.modo == 'captura': r = captura(d, q)
    else: r = armar(d, q[0], *(tramo(q[1]) if len(q) > 1 else (0, d['cuadros'])), a.crf)
    sys.exit(r)
