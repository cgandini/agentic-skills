# Source me. Gives you:  sv_cfg <dotted.key> [default]  and  sv_path <dotted.key> [default]   (read $WEEKLY_SOCIAL_HOME/config.json; sv_path returns an absolute path)
# and  sv_msg <key> [args...]  (a message from messages.json in the language of config.language; both languages if it cannot be read).
# WEEKLY_SOCIAL_HOME is the workspace folder; SOCIAL_OPS_HOME is accepted as an alias; REDES overrides both.
SV_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
sv_cfg() { python3 "$SV_SCRIPTS/sv_config.py" "$@"; }
sv_path() { python3 "$SV_SCRIPTS/sv_config.py" --path "$@"; }
sv_msg() { python3 "$SV_SCRIPTS/sv_config.py" --msg "$@"; }
sv_home() {
  REDES="${REDES:-${WEEKLY_SOCIAL_HOME:-${SOCIAL_OPS_HOME:-}}}"
  if [ -z "$REDES" ]; then sv_msg home_missing >&2; return 1; fi
  export REDES
}
