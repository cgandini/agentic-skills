# Shared config + message reader for screen-stories.
# CLI:   python3 sv_config.py [--path] <dotted.key> [default]   -> prints the value ("" if missing and no default); --path resolves it against $WEEKLY_SOCIAL_HOME
#        python3 sv_config.py --msg <key> [args...]            -> prints a message from messages.json (language of config.language; both if unreadable)
# Import: from sv_config import home, cfg, cfg_path, check_complete, msg, die
import json, os, sys

PLACEHOLDER = '<COMPLE' + 'TAR'   # split so the publish check does not flag this file
HERE = os.path.dirname(os.path.abspath(__file__))

def _home_raw():
    # REDES overrides; WEEKLY_SOCIAL_HOME is the name; the old name is accepted as alias
    return os.environ.get('REDES') or os.environ.get('WEEKLY_SOCIAL_HOME') or os.environ.get('SOCIAL_OPS_HOME')

def lang():
    """'es' / 'en' from config.language ('es*' -> es, else en); 'both' if it cannot be read."""
    h = _home_raw()
    if not h:
        return 'both'
    try:
        v = json.load(open(os.path.join(os.path.abspath(os.path.expanduser(h)), 'config.json'))).get('language')
    except (OSError, ValueError, AttributeError):
        return 'both'
    if not isinstance(v, str) or not v:
        return 'both'
    return 'es' if v.lower().startswith('es') else 'en'

def msg(key, *args):
    m = json.load(open(os.path.join(HERE, 'messages.json')))[key]
    l = lang()
    return m['es'].format(*args) + ' / ' + m['en'].format(*args) if l == 'both' else m[l].format(*args)

def die(key, *args):
    sys.exit(msg(key, *args))

def home():
    h = _home_raw()
    if not h:
        die('home_missing')
    return os.path.abspath(os.path.expanduser(h))

def _load():
    p = os.path.join(home(), 'config.json')
    if not os.path.exists(p):
        return {}
    try:
        return json.load(open(p))
    except ValueError as e:
        die('config_invalid', p, e)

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
        die('placeholders', path)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--msg':
        print(msg(a[1], *a[2:])); sys.exit(0)
    as_path = a[0] == '--path'
    if as_path: a = a[1:]
    v = cfg_path(a[0]) if as_path else cfg(a[0])
    if v is None and len(a) > 1:
        v = a[1]
    print('' if v is None else v)
