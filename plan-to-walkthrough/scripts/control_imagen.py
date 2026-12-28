"""Did the finished picture keep the geometry of the render? Compares the strong lines of both, cell by cell.

    P control_imagen.py render.png photo.png [--salida folder] [--tolerancia 3]
    P control_imagen.py finales/ fotos/ --salida control/          every picture that is in both folders

Score: share of the render's strong lines that have a line of the same direction within the tolerance (pixels at 1280 wide).
A plant, a painting, cloth or hills may score low: they are allowed to change. A wall, a window or a cabinet may not.
It does not count objects: that is done by eye. Exit 1 if a picture is under 0.80.
"""
import argparse, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
W = 1280


def bordes(im):
    g = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1.2)), np.float32)
    dy, dx = np.gradient(g)
    m = np.hypot(dx, dy)
    # local contrast: a line in the shade counts as much as one in the sun
    loc = np.asarray(Image.fromarray(np.clip(m * 8, 0, 255).astype('uint8')).filter(ImageFilter.BoxBlur(24)), np.float32) / 8
    return m, m / (loc + 1.5), np.abs(dx) > np.abs(dy)


def crece(a, r):
    return np.asarray(Image.fromarray((a * 255).astype('uint8')).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


def medir(render, foto, tol=3, nx=12):
    a = Image.open(render).convert('RGB'); b = Image.open(foto).convert('RGB')
    if abs(a.width / a.height - b.width / b.height) > .012 * a.width / a.height:
        print(f'WARNING  {os.path.basename(foto)}: another ratio ({a.width}x{a.height} and {b.width}x{b.height}): it was cropped or extended')
    h = round(W * a.height / a.width); a, b = a.resize((W, h), Image.LANCZOS), b.resize((W, h), Image.LANCZOS)
    ma, ra, va = bordes(a); mb, rb, vb = bordes(b)
    fuerte = (ma > 5) & (ra > 2.2); hay = (mb > 1.6) & (rb > 1.1)
    ok = np.zeros_like(fuerte)
    for v in (True, False): ok |= fuerte & (va == v) & crece(hay & (vb == v), tol)
    c = W / nx; ny = max(1, round(h / c)); G = np.full((ny, nx), np.nan)
    for j in range(ny):
        for i in range(nx):
            q = (slice(int(j * h / ny), int((j + 1) * h / ny)), slice(int(i * c), int((i + 1) * c))); n = fuerte[q].sum()
            if n > 60: G[j, i] = ok[q].sum() / n
    return a, b, fuerte, ok, G, ok.sum() / max(1, fuerte.sum())


def lamina(ruta, a, b, fuerte, ok, G):
    c = np.asarray(b).copy() // 2 + 60; c[ok] = (40, 200, 90); c[crece(fuerte & ~ok, 1)] = (255, 30, 30); c = Image.fromarray(c.astype('uint8')); d = ImageDraw.Draw(c); ny, nx = G.shape
    for j in range(ny):
        for i in range(nx):
            if G[j, i] < .7: d.rectangle((i * W / nx + 2, j * a.height / ny + 2, (i + 1) * W / nx - 3, (j + 1) * a.height / ny - 3), outline=(255, 30, 30), width=3); d.text((i * W / nx + 8, j * a.height / ny + 6), f'{G[j, i]:.2f}', fill=(255, 255, 255))
    s = Image.new('RGB', (W * 3 + 20, a.height), 'white'); [s.paste(q, (k * (W + 10), 0)) for k, q in enumerate((a, b, c))]; s.save(ruta, quality=88)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('render'); p.add_argument('foto'); p.add_argument('--salida'); p.add_argument('--tolerancia', type=int, default=3); x = p.parse_args()
    if os.path.isdir(x.render):
        ex = lambda d: {os.path.splitext(f)[0]: os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))}; A, B = ex(x.render), ex(x.foto); L = [(n, A[n], B[n]) for n in B if n in A]
    else: L = [(os.path.splitext(os.path.basename(x.foto))[0], x.render, x.foto)]
    if x.salida: os.makedirs(x.salida, exist_ok=True)
    mal = 0
    for n, r, f in L:
        a, b, fu, ok, G, t = medir(r, f, x.tolerancia); mal += t < .80; bajas = [f'{chr(65 + j)}{i + 1} {G[j, i]:.2f}' for j, i in zip(*np.where(G < .7))]
        print(f"{'OK  ' if t >= .80 else 'LOOK'} {n}: {t:.2f}" + (f'   low cells (row letter, column): {", ".join(bajas)}' if bajas else ''))
        if x.salida: lamina(os.path.join(x.salida, n + '.jpg'), a, b, fu, ok, G)
    sys.exit(1 if mal else 0)
