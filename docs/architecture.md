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

## Activity log and Console
An opt-in record of what your agents did, and a local page to read it.

- **Opt-in.** `hooks/hooks.json` runs on `SessionStart`, `PostToolUse`, `SubagentStop`, `Stop` and
  `SessionEnd`. A shell check runs first and exits at once unless `$YARA_HOME/events/` exists, so nothing is
  logged (and Python never starts) until you say yes in `/yara:console`. Delete that folder to stop.
- **Metadata only.** `scripts/yara_log.py` builds each record from an allowlist: event, time, session id,
  project *folder name*, agent name, tool name, duration, MCP server, model, and token counts. It never runs
  on `UserPromptSubmit` and never writes prompts, tool inputs or outputs, message text or file paths.
  `tests/test_event_log.py` feeds it secrets in every content field and checks none reach disk.
- **Tokens.** No hook reports tokens directly, so the logger reads only the numeric `message.usage` fields
  from the session transcript (at the end of each turn, resuming where it stopped) and from each subagent's
  transcript (when it finishes). Repeated lines for one message are counted once.
- **Never blocks.** Every hook is `async` and the logger always exits 0.
- **Retention.** Daily files `events/YYYY-MM-DD.jsonl`; files older than 30 days are deleted at session
  start and when the Console starts.
- **Console.** `scripts/console.py` serves `console/index.html` on `127.0.0.1:4747` with the standard
  library only. It answers GET only, rejects any Host header other than localhost (DNS-rebinding guard) and
  loads nothing from the internet.

## Roadmap ideas
- MCP connectors (calendar, email) for the brief, read-only first
- Scheduled weekly brief and AI update via cloud scheduled tasks
- Domain packs (for example a `course-builder` agent) as separate plugins in the same marketplace
