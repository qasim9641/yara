# Yara

Open-source, platform-neutral personal AI chief of staff. Claude Code is the first adapter (plugin). It has a master agent (`agents/yara.md`) plus specialist agents and skills.
Personal data lives in `${YARA_HOME:-~/.yara}`, never in this repo. Architecture: `docs/architecture.md`.

## Layout
`.claude-plugin/` manifest + marketplace · `agents/` subagents · `skills/<name>/SKILL.md` · `docs/yara-yml.md` per-repo contract · `scripts/` privacy guard, activity logger (`yara_log.py`) and Console server · `hooks/` opt-in activity log · `console/` dashboard page · `tests/`

## Check
CI runs the same on every PR (`.github/workflows/check.yml`, required on `main`). `bash scripts/check.sh` (validates manifests, frontmatter, shell and Python syntax, `hooks.json`, runs `tests/` and the privacy check on tracked files)
Try locally: `claude --plugin-dir . --agent yara:yara`

## Conventions
- Nothing personal in source: no names, clients, emails or absolute home paths. Read from `$YARA_HOME`.
- Every agent: `name`, `description` (says *when* to use it), least-privilege `tools`, a `model`.
- New agent → add it to the team table in `agents/yara.md` and to the README.
- Bump `version` in `.claude-plugin/plugin.json` on any user-visible change.

## Non-goals
Not a hosted service, no telemetry (the activity log is opt-in, local, metadata only and never leaves the machine), and no agent acts outward (send/post/commit) without the user's OK.
