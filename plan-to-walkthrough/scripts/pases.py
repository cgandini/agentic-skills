"""Exact geometry of every frame, for proyectar_exacto.py: depth and kind of surface. No materials, no light: about a second per frame.

    blender -b -P pases.py -- recorrido.json --gancho escena_x.py --res 1280 [--tomas T03,T06] [--fotos 3]

Writes <salida>/cuadros/pases/<shot>/0000.npz ... (z = metres along the camera axis, k = kind) and camara.npz (poses, lens, moving parts).
Kinds: 0 anything, 1 water, 2 mirror, 3 parts that move during the shot, 4 plants, 7 sky. Glass is taken out, so what is seen through a window has
its true distance. Inside a mirror, z is the distance of the reflected image. Kinds come from material and object names; a hook may
define clase(objeto, material) -> "agua" | "espejo" | "vidrio" | "planta" | None to correct them.
"""
import math, os, re, sys, time
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camara, previa  # noqa: E402

KIND = {"agua": 1, "espejo": 2, "movil": 3, "planta": 4}
NOMBRES = (("vidrio", r"vidrio|glass"), ("agua", r"\bagua|water|lago\b|\blago"), ("espejo", r"espejo|mirror"))


def lente(p, i):                                        # a continuous take changes lens on the way
    return float(np.ravel(p["lente"])[min(i, np.size(p["lente"]) - 1)])


def main():
    a = previa.opciones()
    proy = camara.cargar(a.recorrido)
    g = previa.cargar_gancho(a.gancho)
    if hasattr(g, "configurar"):
        g.configurar(proy)
    if getattr(g, "BLEND", None) and bpy.data.filepath != g.BLEND:
        bpy.ops.wm.open_mainfile(filepath=g.BLEND)
    g.armar("cycles")                                   # same geometry as the final base
    planes = camara.planear(proy, [t for t in a.tomas.split(",") if t])
    scn = bpy.context.scene
    planta = getattr(g, "PLANTAS", None)

    def clase(ob, mat):
        c = g.clase(ob, mat) if hasattr(g, "clase") else None
        return c or next((k for k, r in NOMBRES if re.search(r, mat, re.I)), None) or ("planta" if planta and ob.startswith(planta) else None)

    # glass out, every other material becomes a flat colour that tells its kind
    mov = {n for p in planes for n in g.moviles(p["toma"])}
    espejos, copias = [], {}
    for ob in list(bpy.data.objects):
        if ob.type not in {"MESH", "CURVE", "SURFACE", "FONT", "META"} or ob.hide_render:
            continue
        ks = [clase(ob.name, s.material.name if s.material else "") for s in ob.material_slots]
        if ks and all(k == "vidrio" for k in ks):
            ob.hide_render = True
            continue
        if ob.type == "MESH" and "vidrio" in ks:
            import bmesh
            ob.data = ob.data.copy()
            bm = bmesh.new(); bm.from_mesh(ob.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index < len(ks) and ks[f.material_index] == "vidrio"], context="FACES")
            bm.to_mesh(ob.data); bm.free()
        if "espejo" in ks and ob.type == "MESH":
            espejos.append((ob.name, [i for i, k in enumerate(ks) if k == "espejo"]))
        for s, k in zip(ob.material_slots, ks):
            if ob.name in mov or (k == "planta" and ob.data.users == 1):
                kk = "movil" if ob.name in mov else k
                if (kk,) not in copias:
                    copias[(kk,)] = bpy.data.materials.new(f"pase_{kk}"); copias[(kk,)]["pase"] = KIND[kk]
                s.link = "OBJECT"; s.material = copias[(kk,)]
    for m in bpy.data.materials:
        k = m.get("pase")
        if k is None:
            k = KIND.get(next((c for c, r in NOMBRES if re.search(r, m.name, re.I)), ""), 0)
        m.diffuse_color = (k / 8.0, 0.0, 0.0, 1.0)
    print("[pases] mirrors:", espejos, "| water:", [m.name for m in bpy.data.materials if m.users and m.diffuse_color[0] == 0.125], "| moving:", sorted(mov), flush=True)

    scn.render.engine = "BLENDER_WORKBENCH"
    sh = scn.display.shading
    sh.light, sh.color_type, sh.show_shadows, sh.show_cavity, sh.show_object_outline, sh.show_specular_highlight = "FLAT", "MATERIAL", False, False, False, False
    scn.display.render_aa = "OFF"
    r = scn.render
    r.film_transparent, r.use_persistent_data, r.use_compositing, r.use_sequencer = True, True, False, False
    r.resolution_x, r.resolution_y, r.resolution_percentage = a.res, int(round(a.res * 9 / 16)), 100
    W, H = r.resolution_x, r.resolution_y
    bpy.context.view_layer.use_pass_z = True
    if hasattr(r.image_settings, "media_type"):          # Blender 5 and later
        r.image_settings.media_type = "MULTI_LAYER_IMAGE"
    r.image_settings.file_format = "OPEN_EXR_MULTILAYER"; r.image_settings.color_depth = "32"; r.image_settings.exr_codec = "NONE"
    cd = bpy.data.cameras.new("CamaraPases"); cam = bpy.data.objects.new("CamaraPases", cd); scn.collection.objects.link(cam)
    cd.sensor_width, cd.sensor_fit, cd.clip_start, cd.clip_end = proy.get("sensor_mm", 36.0), "HORIZONTAL", 0.05, 60000.0
    scn.camera = cam
    raiz = os.path.join(proy["_dir"], a.salida, "cuadros", "pases"); os.makedirs(raiz, exist_ok=True)
    open(os.path.join(raiz, ".gitignore"), "w").write("*\n")
    cola = []
    for p in planes:
        d = os.path.join(raiz, p["id"]); os.makedirs(d, exist_ok=True)
        R = np.stack([np.array(camara.matriz(p["rumbo"][i], p["cab"][i])) for i in range(p["n"])])
        np.savez(os.path.join(d, "camara.npz"), pos=p["pos"], R=R, f=W * p["lente"] / proy.get("sensor_mm", 36.0), tam=(W, H), firma=p["firma"])
        idx = sorted({int(x + 0.5) for x in np.linspace(0, p["n"] - 1, a.fotos)}) if a.fotos else range(p["n"])
        if a.rango:
            ini, fin = (int(v) if v else d for v, d in zip(a.rango.split(":"), (0, p["n"])))
            idx = [i for i in idx if ini <= i < fin]
        if a.lista:
            idx = [int(v) for v in a.lista.split(",") if int(v) < p["n"]] + (list(idx) if a.rango else [])       # with --rango too: these first
            idx = list(dict.fromkeys(idx))
        if a.rango or a.lista:                          # in parts: what is done stays done (delete the folder if the camera or the scene changed)
            idx = [i for i in idx if not os.path.exists(os.path.join(d, f"{i:04d}.npz"))]
        cola += [(p, i, os.path.join(d, f"{i:04d}.npz")) for i in idx]
    tmp = os.path.join(raiz, f"_tmp{os.getpid()}_"); r.filepath = tmp
    scn.frame_start, scn.frame_end, scn.frame_step = 1, len(cola), 1
    movs = {p["id"]: np.full((p["n"], 3), np.nan) for p in planes}
    cubos = {}

    def espejo(p, i, z, k):
        """Distance of the reflected image, by casting the reflected ray inside the room; what leaves by the window is far away."""
        ys, xs = np.nonzero(k == 2)
        if len(ys) < 0.002 * W * H or not espejos:               # a few reflected pixels far away do not matter
            return
        C, R, f = p["pos"][i], np.array(camara.matriz(p["rumbo"][i], p["cab"][i])), W * lente(p, i) / proy.get("sensor_mm", 36.0)
        D = np.stack([(xs + .5 - W / 2) / f, -(ys + .5 - H / 2) / f, -np.ones(len(xs))], 1) @ R.T      # z along the axis = 1
        P = C + D * z[ys, xs][:, None]
        if p["id"] not in cubos:
            c = np.median(P, 0); w, v = np.linalg.eigh(np.cov((P[np.linalg.norm(P - c, axis=1) < 1.0] - c).T)); n = v[:, 0]
            obst = previa.malla(lambda nn, ms: nn not in [e[0] for e in espejos], (c - 9.0, c + 9.0))[0]
            cubos[p["id"]] = (c, n, obst); print(f"[pases] {p['id']} mirror plane at {c.round(2)}, normal {n.round(3)}, flat to {math.sqrt(max(w[0], 0)):.4f} m", flush=True)
        c, n, obst = cubos[p["id"]]
        S = D - 2 * (D @ n)[:, None] * n
        extra = np.full(len(P), 2500.0)
        for j in range(len(P)):
            q = Vector(S[j]); L = q.length; h = obst.ray_cast(Vector(P[j]) + q * (0.004 / L), q / L, 14.0)
            if h[0] is not None:
                extra[j] = h[3] / L
        z[ys, xs] += extra.astype(np.float32)

    def poner(e, *_):
        p, i, _ = cola[min(max(e.frame_current, 1), len(cola)) - 1]
        cam.location = p["pos"][i]; cam.rotation_euler = (math.pi / 2 + p["cab"][i], 0.0, -p["rumbo"][i]); cd.lens = lente(p, i)
        g.cuadro(p["toma"], float(p["t"][i]), i / (p["n"] - 1))
        ms = [bpy.data.objects[n] for n in g.moviles(p["toma"])]
        if ms and not ms[0].hide_render:
            movs[p["id"]][i] = ms[0].location

    t0 = time.time()

    def guardado(e, *_):
        import OpenImageIO as oiio
        n = e.frame_current; p, i, destino = cola[n - 1]; f = f"{tmp}{n:04d}.exr"
        im = oiio.ImageInput.open(f); z = c = al = None; s = 0
        while im.seek_subimage(s, 0):
            sp = im.spec(); px = im.read_image(s, 0, 0, sp.nchannels, oiio.FLOAT)
            for j, nom in enumerate(sp.channelnames):
                u = nom.split(".")
                if u[-1] == "Z" and ("Depth" in u or z is None): z = px[..., j]
                if "Combined" in u and u[-1] == "R": c = px[..., j]
                if "Combined" in u and u[-1] == "A": al = px[..., j]
            s += 1
        im.close(); os.remove(f)
        k = np.rint(c * 8).astype(np.uint8); k[al < .5] = 7; z = np.where(k == 7, 1e5, z).astype(np.float32)
        espejo(p, i, z, k)
        np.savez_compressed(destino, z=z, k=k)
        if n <= 2 or n % 40 == 0 or n == len(cola):
            print(f"[pases] {n}/{len(cola)} {p['id']} {i:04d} {time.time() - t0:.0f} s, z {z[k != 7].min():.2f}..{np.median(z):.2f} m, kinds {dict(zip(*[v.tolist() for v in np.unique(k, return_counts=True)]))}", flush=True)

    bpy.app.handlers.frame_change_pre.append(poner); bpy.app.handlers.render_write.append(guardado)
    bpy.ops.render.render(animation=True)
    for p in planes:                                    # joined with what other parts of the same shot already saved
        f = os.path.join(raiz, p["id"], "moviles.npz"); v = np.load(f)["loc"] if os.path.exists(f) else movs[p["id"]]
        np.savez(f, loc=np.where(np.isfinite(movs[p["id"]]), movs[p["id"]], v) if v.shape == movs[p["id"]].shape else movs[p["id"]])
    print(f"[pases] {len(cola)} frames in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":                              # so that another script can import this one
    main()
