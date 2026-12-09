# Source me. Gives you:  sv_cfg <dotted.key> [default]  and  sv_path <dotted.key> [default]
# (they read $SOCIAL_OPS_HOME/config.json; sv_path returns an absolute path)
SV_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
sv_cfg() { python3 "$SV_SCRIPTS/sv_config.py" "$@"; }
sv_path() { python3 "$SV_SCRIPTS/sv_config.py" --path "$@"; }
