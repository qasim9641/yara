#!/usr/bin/env bash
# Repo checks: manifests parse, every agent/skill has required frontmatter, scripts parse, no private terms.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0
for j in .claude-plugin/*.json; do
  python3 -m json.tool "$j" >/dev/null && echo "ok   $j" || { echo "FAIL $j"; fail=1; }
done
for f in agents/*.md skills/*/SKILL.md; do
  head -1 "$f" | grep -q '^---$' || { echo "FAIL $f: no frontmatter"; fail=1; continue; }
  fm=$(awk 'NR==1{next} /^---$/{exit} {print}' "$f")
  for key in name description; do
    echo "$fm" | grep -q "^$key:" || { echo "FAIL $f: missing $key"; fail=1; }
  done
  echo "ok   $f"
done
# Every agent named in the orchestrator's team table must exist.
for a in $(grep -o '`yara:[a-z-]*`' agents/yara.md | tr -d '`' | sed 's/yara://' | sort -u); do
  [ -f "agents/$a.md" ] && echo "ok   route yara:$a" || { echo "FAIL route yara:$a has no agents/$a.md"; fail=1; }
done
for s in scripts/*.sh; do bash -n "$s" && echo "ok   $s" || { echo "FAIL $s"; fail=1; }; done
for p in scripts/*.py tests/*.py; do python3 -m py_compile "$p" && echo "ok   $p" || { echo "FAIL $p"; fail=1; }; done
python3 -m json.tool hooks/hooks.json >/dev/null && echo "ok   hooks/hooks.json" || { echo "FAIL hooks/hooks.json"; fail=1; }
# Activity log + Console: privacy allowlist, opt-in, tokens, localhost-only server.
t_out=$(python3 -m unittest discover -s tests -q 2>&1)
echo "$t_out" | grep -q "^Ran [1-9]" && echo "$t_out" | tail -1 | grep -q "^OK" && echo "ok   tests" || { echo "FAIL tests (run: python3 -m unittest discover -s tests -v)"; fail=1; }
# No absolute home paths in tracked content.
if git rev-parse --git-dir >/dev/null 2>&1; then
  # git grep: exit 0 = found (fail), 1 = none (ok), >1 = error (fail). Handles any file name.
  git grep -n -I -e '/Users/' -e '/home/' -- ':/' ':!scripts/check.sh'; rc=$?
  if [ $rc -eq 0 ]; then echo "FAIL absolute home path"; fail=1
  elif [ $rc -gt 1 ]; then echo "FAIL home-path scan could not run (exit $rc)"; fail=1
  else echo "ok   no absolute home paths"; fi
  bash scripts/privacy-check.sh --all || fail=1
fi
[ $fail -eq 0 ] && echo "ALL CHECKS PASSED" || { echo "CHECKS FAILED"; exit 1; }
