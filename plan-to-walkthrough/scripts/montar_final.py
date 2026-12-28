#!/usr/bin/env python3
"""Join the finished shots of a recorrido.json into the final video, with the 2D sheet dissolving over the opening shot.

  python3 montar_final.py recorrido.json --clips previa/terminadas --out final.mp4 [--crf 14] [--tomas T01,T02] [--ancho 1920]
Every clip must have exactly the frames of its shot. Straight cuts. The sheet goes on last, so no AI step ever touches it.
"""
import argparse, os, subprocess, sys
import numpy as np
from PIL import Image, ImageChops
import camara, previa

ap = argparse.ArgumentParser(); ap.add_argument('recorrido'); ap.add_argument('--clips', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--crf', default='14'); ap.add_argument('--tomas', default=''); ap.add_argument('--ancho', type=int, default=0)
a = ap.parse_args(); proy = camara.cargar(a.recorrido); planes = camara.planear(proy, [t for t in a.tomas.split(',') if t]); o = proy.get('apertura')
hoja = Image.open(os.path.join(proy['_dir'], o['imagen'])).convert('RGB') if o else None; fps = proy['fps']


def leer(f):
    W, H = (int(v) for v in subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f], text=True).strip().split(',')[:2])
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(W * H * 3)) == W * H * 3: yield Image.frombytes('RGB', (W, H), b)


ff = None; total = 0
for p in planes:
    n = 0
    for i, im in enumerate(leer(os.path.join(a.clips, p['id'] + '.mp4'))):
        if o and o['toma'] == p['id']:
            t = i / fps; papel = 1 - camara.suave3((t - o['fijo_s']) / o['funde_s']); lin = 1 - camara.suave3((t - o['fijo_s'] - o.get('lineas_s', 0)) / o['funde_s'])
            if lin > 0:
                h = previa.plano_en_camara(hoja, o, p, i, im.size); im = Image.blend(im, ImageChops.multiply(im, h), float(lin)); im = Image.blend(im, h, float(max(papel, 0)))
        if ff is None:
            ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{im.width}x{im.height}', '-r', str(fps), '-i', '-']
                                  + (['-vf', f'scale={a.ancho}:-2:flags=lanczos'] if a.ancho else []) + ['-c:v', 'libx264', '-crf', a.crf, '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
        ff.stdin.write(im.tobytes()); n += 1
    if n != p['n']: sys.exit(f"{p['id']}: {n} frames, expected {p['n']}")
    total += n
ff.stdin.close(); ff.wait(); print(f'{a.out}: {len(planes)} shots, {total} frames, {total / fps:.2f} s')
