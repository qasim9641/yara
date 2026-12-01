# Architecture

## The core idea: public brain, private memory
| Lives in this repo (public) | Lives in `~/.yara` (private) |
|---|---|
| Agent definitions: *how* to work | Your profile, goals and projects: *what* matters to you |
| Skills: repeatable workflows | Decisions, learning log, voice samples |
| Templates for the private files | Private terms (clients, emails) |

Agents never hard-code anything about a person. They resolve `${YARA_HOME:-$HOME/.yara}` at run time and
read from it. Anyone can install the same plugin and get an assistant that knows *them*.

## Why the orchestrator runs as the main session
In Claude Code, subagents can't start other subagents. So the orchestrator must be the **main thread**.
`claude --agent yara:yara` does that: it replaces the default system prompt with Yara's, and Yara keeps the
Agent tool for delegating. If you call `yara` as a subagent from a normal session instead, it still works
as an advisor, but it can't delegate.

## Claude Code features used (and where)
| Feature | Where | What you learn |
|---|---|---|
| Plugins and marketplaces | `.claude-plugin/` | Ship agents and skills as one installable unit |
| Subagents | `agents/*.md` | Isolated context, restricted tools, per-agent model |
| Model routing | `project-scout` uses `haiku`, research uses `sonnet` | Cheap models for mechanical work |
| Parallel fan-out | `/yara:brief` | N scouts in one message, results combined |
| Skills | `skills/*/SKILL.md` | Workflows that load only when relevant (progressive disclosure) |
| Skill-bundled files | `skills/setup/templates/` | Ship assets alongside instructions |
| Main-thread agent | `claude --agent` | Custom orchestrator persona |
| Git hooks | `scripts/` | Deterministic guardrails beat instructions |

## Per-repo contract
Each repo carries `AGENTS.md` (rules every platform reads), a `CLAUDE.md` that imports it, and a
`.yara.yml` (stack, checks, risk, allowed agents). Yara reads the manifest before delegating. Run
`/yara:adopt` to add the files. See [yara-yml.md](yara-yml.md).

## Delegation contract
Each child starts with an empty context. Yara's brief to a child must include the goal, absolute paths,
constraints, the definition of done and the output shape. Children return evidence (command output,
file:line, URLs). Yara verifies the evidence before reporting.

## Adding your own agent
1. Add `agents/<name>.md` with `name`, `description` (when to use it), `tools` and `model`.
2. Add a row to the team table in `agents/yara.md` so the orchestrator knows to route to it.
3. If it needs personal data, read it from `$YARA_HOME`. Never embed it in the file.

## Roadmap ideas
- MCP connectors (calendar, email) for the brief, read-only first
- Scheduled weekly brief and AI update via cloud scheduled tasks
- Domain packs (for example a `course-builder` agent) as separate plugins in the same marketplace
