#!/usr/bin/env bash
# Fail if staged changes (default) or the given files contain any term from the private-terms list.
# Usage: privacy-check.sh            # check `git diff --cached` (pre-commit)
#        privacy-check.sh --all      # check every tracked file in the repo
# Terms file: ${YARA_HOME:-$HOME/.yara}/private-terms.txt (one per line, # comments, case-insensitive)
set -euo pipefail
terms_file="${YARA_HOME:-$HOME/.yara}/private-terms.txt"
[ -f "$terms_file" ] || { echo "privacy-check: no $terms_file, skipping"; exit 0; }

patterns=$(mktemp); trap 'rm -f "$patterns"' EXIT
grep -v '^[[:space:]]*#' "$terms_file" | sed 's/[[:space:]]*$//' | grep -v '^$' > "$patterns" || true
[ -s "$patterns" ] || exit 0

if [ "${1:-}" = "--all" ]; then
  hits=$(git ls-files -z | xargs -0 grep -n -i -F -f "$patterns" -- 2>/dev/null || true)
else
  # Only added lines of the staged diff; ignore the diff's own header lines.
  hits=$(git diff --cached -U0 --no-color | grep '^+' | grep -v '^+++' | grep -n -i -F -f "$patterns" || true)
fi

if [ -n "$hits" ]; then
  echo "privacy-check: BLOCKED. Private terms found:" >&2
  echo "$hits" | head -20 >&2
  echo "Remove them (use \"Client A\" etc.), or edit $terms_file if a term is wrong." >&2
  exit 1
fi
echo "privacy-check: clean"
