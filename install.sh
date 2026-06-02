#!/usr/bin/env bash
# hermes-skills install script
# Copies wechat-archive + web-content-archiver into ~/.hermes/skills/
# Idempotent: safe to re-run (will overwrite skill files but not touch other skills)
set -euo pipefail

SKILL_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
SKILLS_DST="$HERMES_HOME/skills"

# --- Sanity checks ---
echo "==> hermes-skills installer"
echo "    Source:  $SKILL_SRC"
echo "    Target:  $SKILLS_DST"
echo ""

# Python ≥ 3.11
if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 not found. Install Python ≥ 3.11 first." >&2
  exit 1
fi
PY_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"; then
  echo "ERROR: Python $PY_VERSION found, need ≥ 3.11." >&2
  exit 1
fi
echo "    Python:  $PY_VERSION (OK)"

# ~/.hermes exists
if [ ! -d "$HERMES_HOME" ]; then
  echo "ERROR: $HERMES_HOME not found. Install Hermes Agent first:" >&2
  echo "  pip install hermes-agent" >&2
  echo "  See https://hermes-agent.nousresearch.com/docs" >&2
  exit 1
fi
echo "    Hermes:  $HERMES_HOME (OK)"

# --- Install skills ---
mkdir -p "$SKILLS_DST"
for skill in wechat-archive web-content-archiver; do
  if [ ! -d "$SKILL_SRC/$skill" ]; then
    echo "WARNING: $skill not found in $SKILL_SRC, skipping" >&2
    continue
  fi
  echo "==> Installing $skill ..."
  # Use cp -r (user prefers cp/mv over tee) — rsync would be ideal but adds dep
  cp -r "$SKILL_SRC/$skill" "$SKILLS_DST/$skill"
  echo "    OK: $SKILLS_DST/$skill/"
done

# --- Optional: OpenCode Go API key check ---
echo ""
if [ -z "${OPENCODE_API_KEY:-}" ]; then
  echo "==> OPTIONAL: OPENCODE_API_KEY not set"
  echo "    web-content-archiver browser-use path will fail and fall back to camoufox/curl."
  echo "    Get a key from: https://opencode.ai/zen/go/"
  echo "    Then: export OPENCODE_API_KEY=\"<your key>\""
else
  echo "==> OPENCODE_API_KEY: set (browser-use fallback enabled)"
fi

# --- Run sanity checks ---
echo ""
echo "==> Running sanity checks ..."
for skill in wechat-archive web-content-archiver; do
  if [ -x "$SKILLS_DST/$skill/tests/sanity_check.sh" ]; then
    echo "--- $skill ---"
    bash "$SKILLS_DST/$skill/tests/sanity_check.sh" || echo "WARNING: $skill sanity check failed (non-fatal)"
  fi
done

echo ""
echo "==> Install complete."
echo "    Skills installed at: $SKILLS_DST/"
echo "    Next: try archiving a WeChat article with wechat-archive skill"
