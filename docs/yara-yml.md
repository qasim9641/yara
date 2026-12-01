# `.yara.yml`: the per-repo contract

Every repo that uses Yara has three small files:

| File | Read by | Holds |
|---|---|---|
| `AGENTS.md` | Codex, Claude Code (via import), Copilot, Cursor | Project rules for any agent: commands, conventions, non-goals |
| `CLAUDE.md` | Claude Code | `@AGENTS.md` on the first line, then anything Claude-specific |
| `.yara.yml` | Yara agents | Machine-readable facts: stack, checks, risk tier, allowed agents |

All three are committed, so none of them may contain private data. Private context stays in `$YARA_HOME` (default `~/.yara`).

## Fields (version 1)
| Field | Type | Meaning |
|---|---|---|
| `version` | int | Schema version, currently `1` |
| `name` | string | Project name, matching the row in `$YARA_HOME/projects.md` |
| `purpose` | string | One line |
| `stack` | list | Lowercase tags (`python`, `nextjs`, `mcp`…) |
| `checks` | list | Commands that prove a change works, run in order |
| `risk` | `low` / `medium` / `high` | High = money, client data, auth, equipment, production data |
| `risk_notes` | string | Why this tier |
| `agents.allow` | list | Agents allowed to work here, both Yara's and the built-ins (`general-purpose` for coding, `Plan` for planning). Anything unlisted is not used. Names match without the `yara:` prefix (`reviewer` = `yara:reviewer`). Default: all of them |
| `agents.review_before_pr` | bool | `reviewer` must pass before a PR |
| `always_ask_before` | list | Actions that always need the user's OK |

## Risk tiers (the only definition; the orchestrator copies it)
| Tier | When | What agents may do |
|---|---|---|
| `low` | Docs, static sites, prototypes. No money, client data, auth, equipment or production data | Edit and run checks freely; ask before `always_ask_before` actions |
| `medium` | Normal product work (default, including repos without a `.yara.yml`) | Edit on a branch and run checks; ask before `always_ask_before` actions |
| `high` | Money, client data, auth, equipment control, production data | Read and propose only. Every change needs the user's explicit OK first |

Any repo touching money, client data, auth, equipment or production data is `high`, never `low`.

## How Yara uses it
- The orchestrator reads it before delegating any work in the repo and passes `checks` and `risk` to the child.
- `risk: high` means children may read and propose but never apply changes without the user's explicit OK
  for each change.
- If `agents.review_before_pr` is true, the `reviewer` agent must run and its important findings must be
  fixed before a PR is opened.
- An existing `.yara.yml` is never replaced. `/yara:adopt` merges into it and shows the diff.
- `project-scout` reports the tier and checks whether the repo matches the contract.
