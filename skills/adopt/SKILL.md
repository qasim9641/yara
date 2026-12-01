---
name: adopt
description: Connect a repo to Yara. Adds the per-repo contract, which is AGENTS.md (shared rules for every agent platform), a CLAUDE.md that imports it, and a .yara.yml with the stack, checks, risk tier and allowed agents. Then registers the repo in the private project registry. Use when the user says adopt, onboard a repo, connect this project to Yara, or set up a repo for Codex and Claude.
---

# Adopt a repo into Yara

Goal: any agent on any platform (Claude Code, Codex) opening this repo knows its rules, checks and risk.
The spec is in `docs/yara-yml.md`, two levels above this skill's folder. Templates are in `templates/`.

## 1. Inspect (read only)
- `TARGET` = the **absolute** path the user gave, or the current directory. Confirm it's a git repo.
  Use `$TARGET/...` for every file path below. `CTX="${YARA_HOME:-$HOME/.yara}"`; never hardcode `~/.yara`.
- `git status --short`. **If the tree is dirty, don't branch or stash.** Tell the user, and only proceed if
  they agree to add new files alongside their uncommitted work.
- Read the existing `CLAUDE.md`, `AGENTS.md`, `README.md`, the stack files (`package.json`, `pyproject.toml`,
  `requirements*.txt`, `Dockerfile`, `fly.toml`, `vercel.json`) and the CI workflows. Find the real check
  commands: prefer what CI runs, then `package.json` scripts, then the commands in `CLAUDE.md`.
- Read this project's row in `$CTX/projects.md` and any existing `$TARGET/.yara.yml`.

## 2. Propose (show the plan, wait for OK)
Show the user a short plan covering all four cases below, plus the drafted `.yara.yml`:
| Situation | Action |
|---|---|
| `CLAUDE.md` only | Move the platform-neutral content into a new `AGENTS.md`. Leave `CLAUDE.md` as `@AGENTS.md` plus any Claude-only lines (skills, hooks, `/commands`) |
| `AGENTS.md` only | Create `CLAUDE.md` containing `@AGENTS.md` |
| both | Make sure `CLAUDE.md` imports `@AGENTS.md`. Flag content duplicated in both files |
| neither | Draft `AGENTS.md` from `templates/AGENTS.md` and the inspection |
| `.yara.yml` exists | **Never replace it.** Keep every existing value, add only missing fields, and show the diff. Never lower its `risk` |

Risk tier: suggest one using the spec's risk-tier table and ask the user to confirm it. Never set **low**
for repos that touch money, client data, auth, equipment or production data; those are **high**.

## 3. Apply (only after OK)
- Write the files. Never delete content: anything moved must land in `AGENTS.md` word for word.
- Add a `## Working with Yara` section to `AGENTS.md` if it's missing (see the template).
- **Privacy check:** `bash <plugin-root>/scripts/privacy-check.sh --files "$TARGET/AGENTS.md" "$TARGET/CLAUDE.md" "$TARGET/.yara.yml"`
  (`<plugin-root>` is two levels above this skill's folder). If it blocks, replace real client names with
  "Client A" and so on, then re-run it. Exit 2 means it couldn't check: fix the cause, never treat it as clean.
- Update or add the repo's row in `$CTX/projects.md`, and append to `$CTX/decisions.md`:
  `YYYY-MM-DD: adopted <repo> into Yara (risk: <tier>).`
- Offer the privacy pre-commit hook: `bash <plugin-root>/scripts/install-privacy-hook.sh <repo>`.

## 4. Report
List the files created or changed (`git status --short`), the risk tier, and the checks. **Don't commit.**
Offer to commit on a branch, following the repo's own rules.
