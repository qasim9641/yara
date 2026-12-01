#!/usr/bin/env bash
# Fail if content contains any term from the private-terms list. Fails CLOSED: if it can't check, it blocks.
# Usage: privacy-check.sh                 # check added lines of `git diff --cached` (pre-commit)
#        privacy-check.sh --all           # check every tracked file in the repo
#        privacy-check.sh --files a b ... # check the named files (e.g. new, unstaged ones)
# Terms file: ${YARA_HOME:-$HOME/.yara}/private-terms.txt (one per line, # comments, case-insensitive).
# Exit: 0 clean (or no terms file), 1 private term found, 2 could not check.
set -uo pipefail
terms_file="${YARA_HOME:-$HOME/.yara}/private-terms.txt"
[ -f "$terms_file" ] || { echo "privacy-check: no $terms_file, skipping"; exit 0; }
[ -r "$terms_file" ] || { echo "privacy-check: CANNOT CHECK: unreadable $terms_file" >&2; exit 2; }

patterns=$(mktemp) || exit 2
trap 'rm -f "$patterns"' EXIT
grep -v '^[[:space:]]*#' "$terms_file" | sed 's/[[:space:]]*$//' | grep -v '^$' > "$patterns"
[ -s "$patterns" ] || { echo "privacy-check: terms file is empty, skipping"; exit 0; }

cant_check() { echo "privacy-check: CANNOT CHECK: $1" >&2; exit 2; }

# Runs grep on the given input; sets $hits. grep exit 0 = match, 1 = none, anything else = error.
scan() {
  hits=$("$@"); rc=$?
  [ $rc -le 1 ] || cant_check "grep failed (exit $rc)"
}

case "${1:-}" in
  --files)
    shift
    [ $# -gt 0 ] || cant_check "--files needs at least one file"
    for f in "$@"; do [ -f "$f" ] && [ -r "$f" ] || cant_check "not a readable file: $f"; done
    scan grep -n -i -F -f "$patterns" -- "$@"
    ;;
  --all)
    git rev-parse --git-dir >/dev/null 2>&1 || cant_check "not a git repo"
    # git grep searches tracked files only; -I skips binaries. Exit 0 = match, 1 = none, >1 = error.
    # ':/' = whole repo, even when run from a subdirectory.
    scan git grep -n -I -i -F -f "$patterns" -- ':/'
    ;;
  "")
    # Ignore the user's diff config (external diff tools, textconv, binary/-diff attributes) so nothing is hidden.
    diff=$(git diff --cached -U0 --no-color --no-ext-diff --no-textconv -a) || cant_check "git diff --cached failed"
    # File and folder names being added or changed (not deleted: removing a leak is fine).
    names=$(git diff --cached --name-only --diff-filter=d) || cant_check "git diff --name-only failed"
    # Added lines inside hunks only (a content line "++x" shows as "+++x", so don't filter on "+++").
    added=$(printf '%s\n' "$diff" | awk '/^diff --git/{h=1} /^@@/{h=0; next} !h && /^\+/')
    # Also scan file and folder names being committed.
    scan grep -n -i -F -f "$patterns" <<< "$added
$names"
    ;;
  *) cant_check "unknown option: $1" ;;
esac

if [ -n "$hits" ]; then
  echo "privacy-check: BLOCKED. Private terms found:" >&2
  echo "$hits" | head -20 >&2
  echo "Remove them (use \"Client A\" etc.), or edit $terms_file if a term is wrong." >&2
  exit 1
fi
echo "privacy-check: clean"
