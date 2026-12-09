# Source me:  . <skill folder>/scripts/env.sh     (in EVERY shell call)
# Sets REDES (= $WEEKLY_SOCIAL_HOME; SOCIAL_OPS_HOME is accepted as alias), NODE_PATH (Playwright) and CHROME_BIN (optional headless browser).
# Order for each: the variable you already exported > $WEEKLY_SOCIAL_HOME/config.json (tools.node_path / tools.chrome_bin) > global install / Playwright's own browser.
. "$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)/config.sh"
sv_home || return 1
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
[ -d "$NODE_PATH/playwright" ] || sv_msg env_no_playwright "$NODE_PATH" >&2
