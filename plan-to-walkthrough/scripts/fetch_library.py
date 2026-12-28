"""Downloads the free (CC0) third-party pieces of the library into biblioteca/.

The repository ships only what may be redistributed and is light: the catalogue, the material list, the
pictures and our own textures. Textures, skies and plant and stone models from Poly Haven and ambientCG
are CC0 and free, but heavy, so this script fetches them from their sites. BlenderKit models cannot be
redistributed: biblioteca/LICENSES.md says how to get them. Without them those pieces are drawn as a
plain block, and modelo.py says which ones.

    python3 fetch_library.py                 everything that is missing (about 650 MB to download)
    python3 fetch_library.py --list          what is there and what is missing, downloads nothing
    python3 fetch_library.py --dry-run       resolves every URL through the APIs, downloads nothing
    python3 fetch_library.py stone_wall lemon     only these
    python3 fetch_library.py --only textures      textures | hdris | models

Standard library only (Python 3.8+). Files are written next to this skill, in biblioteca/texturas and
biblioteca/modelos, with the names the catalogue expects. Run it again at any time: it skips what exists.
"""
import argparse
import io
import json
import os
import sys
import urllib.request
import zipfile

BIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "biblioteca")
SRC = json.load(open(os.path.join(BIB, "sources.json"), encoding="utf-8"))
UA = {"User-Agent": "plan-to-walkthrough-fetch/1.0"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def api(asset):
    return json.loads(get(f"https://api.polyhaven.com/files/{asset}"))


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def pick(entry, res, formats=("jpg", "png", "exr")):
    """entry = API map entry {res: {format: {url}}}: the asked resolution, else the nearest lower one."""
    order = ["1k", "2k", "4k", "8k"]
    tries = [res] + order[:order.index(res)][::-1] if res in order else [res]
    for r in tries:
        for f in formats:
            if r in entry and f in entry[r]:
                return entry[r][f]
    return None


def textures_ph(name):
    folder = os.path.join(BIB, "texturas", name)
    d = api(name)
    jobs = []
    for m in SRC["polyhaven_textures"]["_maps"]:
        alt = [m] + (["col_01", "Color"] if m == "Diffuse" else [])   # some fabrics come in colour variants
        e = next((x for x in (pick(d.get(k, {}), SRC["polyhaven_textures"]["_res"]) for k in alt) if x), None)
        if not e:
            print(f"  {name}: no {m} map, skipped")
            continue
        jobs.append((os.path.join(folder, os.path.basename(e["url"])), e["url"]))
    return jobs


def hdri_ph(name):
    res = SRC["polyhaven_hdris"]["_res"]
    e = api(name)["hdri"][res]["hdr"]
    return [(os.path.join(BIB, "texturas", f"{name}_{res}.hdr"), e["url"])]


def model_ph(name, res, fmt):
    d = api(name)
    e = d[fmt][res][fmt]
    folder = os.path.join(BIB, "modelos", name)
    jobs = [(os.path.join(folder, rel), inc["url"]) for rel, inc in e.get("include", {}).items()]
    if fmt == "gltf":   # the glTF never names the outline of the leaves; piezas.py looks for it in textures/
        for k in d:
            if k.lower() == "alpha":
                a = pick(d[k], res, ("png", "jpg"))
                if a:
                    jobs.append((os.path.join(folder, "textures", os.path.basename(a["url"])), a["url"]))
    return jobs + [(os.path.join(folder, f"{name}.{fmt}"), e["url"])]   # main file last: it marks the model as complete


def ambientcg(name):
    res = SRC["ambientcg_textures"]["_res"]
    url = f"https://ambientcg.com/get?file={name}_{res}.zip"
    return [(os.path.join(BIB, "texturas", name), url)]


def exists(path):
    return os.path.isdir(path) and os.listdir(path) if not os.path.splitext(path)[1] else os.path.exists(path)


def run(jobs, dry):
    n = 0
    for path, url in jobs:
        rel = os.path.relpath(path, BIB)
        if exists(path):
            continue
        if dry:
            print(f"  would get {rel}  <-  {url}")
            continue
        data = get(url)
        if url.endswith(".zip") or "ambientcg.com/get" in url:
            keep = SRC["ambientcg_textures"]["_maps"]
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for m in z.namelist():
                    if m.lower().endswith(".jpg") and any(f"_{k}." in m for k in keep):
                        save(os.path.join(path, os.path.basename(m)), z.read(m))
        else:
            save(path, data)
        n += 1
        print(f"  ok {rel} ({len(data) / 1e6:.1f} MB)")
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("names", nargs="*", help="only these assets")
    ap.add_argument("--only", choices=["textures", "hdris", "models"])
    ap.add_argument("--list", action="store_true", help="what is there and what is missing")
    ap.add_argument("--dry-run", action="store_true", help="resolve the URLs, download nothing")
    a = ap.parse_args()
    want = lambda n: not a.names or n in a.names
    groups = []
    if a.only in (None, "textures"):
        groups += [(n, lambda n=n: textures_ph(n), os.path.join(BIB, "texturas", n)) for n in SRC["polyhaven_textures"]["items"] if want(n)]
        groups += [(n, lambda n=n: ambientcg(n), os.path.join(BIB, "texturas", n)) for n in SRC["ambientcg_textures"]["items"] if want(n)]
    if a.only in (None, "hdris"):
        r = SRC["polyhaven_hdris"]["_res"]
        groups += [(n, lambda n=n: hdri_ph(n), os.path.join(BIB, "texturas", f"{n}_{r}.hdr")) for n in SRC["polyhaven_hdris"]["items"] if want(n)]
    if a.only in (None, "models"):
        groups += [(n, lambda n=n, r=r, f=f: model_ph(n, r, f), os.path.join(BIB, "modelos", n, f"{n}.{f}"))
                   for n, (r, f) in SRC["polyhaven_models"]["items"].items() if want(n)]
    if a.list:
        for n, _, p in groups:
            print(f"  {'ok     ' if exists(p) else 'missing'}  {os.path.relpath(p, BIB)}")
        for n, how in SRC["manual"]["items"].items():
            if want(n) and a.only in (None, "models"):
                p = os.path.join(BIB, "modelos", f"{n}.blend")
                print(f"  {'ok     ' if os.path.exists(p) else 'manual '}  modelos/{n}.blend  ({how})")
        return 0
    got, failed = 0, []
    for n, jobs, p in groups:
        if exists(p) and not a.dry_run:
            continue
        print(n)
        try:
            got += run(jobs(), a.dry_run)
        except Exception as e:  # one asset that fails must not stop the rest
            failed.append(n)
            print(f"  FAILED {n}: {e}")
    print(f"\n{got} files downloaded." if not a.dry_run else "\nDry run: nothing was downloaded.")
    if failed:
        print("Failed, run again later: " + ", ".join(failed))
    print("BlenderKit pieces are not downloaded by this script: see biblioteca/LICENSES.md.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
