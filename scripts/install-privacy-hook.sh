#!/usr/bin/env bash
# Install the privacy check as a git pre-commit hook in the given repo (default: current directory).
set -euo pipefail
repo="${1:-.}"
check="$(cd "$(dirname "$0")" && pwd)/privacy-check.sh"
hooks_dir="$(git -C "$repo" rev-parse --git-path hooks)"
case "$hooks_dir" in /*) ;; *) hooks_dir="$repo/$hooks_dir" ;; esac
hook="$hooks_dir/pre-commit"
if [ -e "$hook" ] && ! grep -q privacy-check "$hook"; then
  echo "A pre-commit hook already exists at $hook. Add this line to it yourself:"
  echo "  bash \"$check\" || exit 1"
  exit 1
fi
mkdir -p "$hooks_dir"
printf '#!/usr/bin/env bash\nbash "%s" || exit 1\n' "$check" > "$hook"
chmod +x "$hook"
echo "Installed privacy pre-commit hook in $repo"
