#!/usr/bin/env bash
# Install the privacy check as a git pre-commit hook in the given repo (default: current directory).
# The check script is COPIED into the repo's hooks folder, so the hook keeps working after the Yara
# plugin is updated or moved. Re-run this script to refresh the copy.
set -euo pipefail
repo="${1:-.}"
src="$(cd "$(dirname "$0")" && pwd)/privacy-check.sh"
hooks_dir="$(git -C "$repo" rev-parse --git-path hooks)"
case "$hooks_dir" in /*) ;; *) hooks_dir="$repo/$hooks_dir" ;; esac
hook="$hooks_dir/pre-commit"
copy="$hooks_dir/yara-privacy-check.sh"
if [ -e "$hook" ] && ! grep -q yara-privacy-check "$hook"; then
  echo "A pre-commit hook already exists at $hook. Add this line to it yourself:"
  echo "  bash \"\$(git rev-parse --git-path hooks)/yara-privacy-check.sh\" || exit 1"
  mkdir -p "$hooks_dir" && cp "$src" "$copy" && chmod +x "$copy"
  exit 1
fi
mkdir -p "$hooks_dir"
cp "$src" "$copy" && chmod +x "$copy"
cat > "$hook" <<'EOF'
#!/usr/bin/env bash
# Yara privacy guard: blocks commits containing terms from ${YARA_HOME:-~/.yara}/private-terms.txt
check="$(git rev-parse --git-path hooks)/yara-privacy-check.sh"
if [ ! -f "$check" ]; then
  echo "yara privacy hook: $check is missing, so this commit can't be checked." >&2
  echo "Re-run Yara's scripts/install-privacy-hook.sh, or commit with --no-verify to bypass." >&2
  exit 1
fi
bash "$check" || exit 1
EOF
chmod +x "$hook"
echo "Installed privacy pre-commit hook in $repo"
