# Source me:  . <skill folder>/scripts/env.sh     (in EVERY shell call)
# Sets REDES (= $SOCIAL_OPS_HOME), NODE_PATH (Playwright) and CHROME_BIN (optional headless browser).
# Order for each: the variable you already exported > $SOCIAL_OPS_HOME/config.json (tools.node_path / tools.chrome_bin) > global install / Playwright's own browser.
. "$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)/config.sh"
export REDES="${REDES:-${SOCIAL_OPS_HOME:?Falta SOCIAL_OPS_HOME: exportá la ruta de tu carpeta de trabajo (la que tiene config.json y brands/)}}"
if [ -z "$NODE_PATH" ] || [ ! -d "$NODE_PATH/playwright" ]; then
  for c in "$(sv_path tools.node_path)" "$(npm root -g 2>/dev/null)"; do
    [ -n "$c" ] && [ -d "$c/playwright" ] && export NODE_PATH="$c" && break
  done
fi
if [ -z "$CHROME_BIN" ] || [ ! -x "$CHROME_BIN" ]; then
  unset CHROME_BIN
  c="$(sv_path tools.chrome_bin)"
  # optional: without it Playwright uses the browser installed by `npx playwright install chromium`
  [ -n "$c" ] && [ -x "$c" ] && export CHROME_BIN="$c"
fi
[ -d "$NODE_PATH/playwright" ] || echo "env.sh: no encuentro Playwright (NODE_PATH=$NODE_PATH). Instalalo (npm i playwright && npx playwright install chromium) y poné la ruta de su node_modules en tools.node_path de config.json." >&2
