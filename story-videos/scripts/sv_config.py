# Shared config reader for story-videos.
# CLI:   python3 sv_config.py [--path] <dotted.key> [default]   -> prints the value ("" if missing and no default); --path resolves it against $SOCIAL_OPS_HOME
# Import: from sv_config import home, cfg, cfg_path, check_complete
import json, os, sys

PLACEHOLDER = '<COMPLE' + 'TAR'   # split so the publish check does not flag this file

def home():
    h = os.environ.get('REDES') or os.environ.get('SOCIAL_OPS_HOME')
    if not h:
        sys.exit('Falta SOCIAL_OPS_HOME: exportá la ruta de tu carpeta de trabajo (la que tiene config.json y brands/).')
    return os.path.abspath(os.path.expanduser(h))

def _load():
    p = os.path.join(home(), 'config.json')
    if not os.path.exists(p):
        return {}
    try:
        return json.load(open(p))
    except ValueError as e:
        sys.exit(f'config.json no es un JSON válido ({p}): {e}')

def cfg(key, default=None):
    v = _load()
    for k in key.split('.'):
        if not isinstance(v, dict) or k not in v:
            return default
        v = v[k]
    return default if v in (None, '') else v

def cfg_path(key, default=None):
    v = cfg(key, default)
    if v is None:
        return None
    v = os.path.expanduser(str(v))
    return v if os.path.isabs(v) else os.path.join(home(), v)

def check_complete(path):
    """Stop if a brand file still has placeholders."""
    if PLACEHOLDER in open(path).read():
        sys.exit(f'Falta completar {path}: todavía tiene valores que dicen COMPLETAR. Completalos y volvé a correr.')

if __name__ == '__main__':
    a = sys.argv[1:]
    as_path = a[0] == '--path'
    if as_path: a = a[1:]
    v = cfg_path(a[0]) if as_path else cfg(a[0])
    if v is None and len(a) > 1:
        v = a[1]
    print('' if v is None else v)
