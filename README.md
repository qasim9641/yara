# Yara: your open-source personal AI chief of staff

Yara gives you one **master agent** that knows your goals and projects and hands work to **specialist
agents**: research, writing, AI news, project status and review. Everything personal stays in local files
you own, never in this repo.

Yara is designed to be platform-neutral. Its agents, skills and context are plain Markdown.

| Platform | Status |
|---|---|
| Claude Code | ✅ available now (plugin) |
| Codex | 🛠 planned |
| Others | open to contributions |

```mermaid
flowchart TD
    You((You)) --> Yara["yara (orchestrator, main session)"]
    Yara -->|reads/updates| Ctx[("~/.yara<br/>private context")]
    Yara --> Scout["project-scout ×N<br/>(parallel, small model)"]
    Yara --> Radar["ai-radar<br/>what's new in AI"]
    Yara --> Res["researcher<br/>sourced answers"]
    Yara --> Wri["writer<br/>drafts in your voice"]
    Yara --> Rev["reviewer<br/>independent check"]
    Yara --> GP["built-in general-purpose<br/>coding in a project"]
    Radar -->|appends| Ctx
```

## Install (Claude Code)

```bash
# In Claude Code:
/plugin marketplace add qasim9641/yara
/plugin install yara@yara

# Then, once:
/yara:setup          # creates ~/.yara and interviews you
```

Run Yara as your main session so it can delegate:

```bash
claude --agent yara:yara
# tip: alias yara='claude --agent yara:yara'
```

To try it from a local clone, run `claude --plugin-dir ./yara --agent yara:yara`.

## What's inside

| Type | Name | What it does |
|---|---|---|
| Agent | `yara` | Orchestrator. Loads your context, plans, routes work, updates memory |
| Agent | `project-scout` | Read-only status of one repo (runs on Haiku, fans out in parallel) |
| Agent | `ai-radar` | What's new in AI/Claude since your last check, mapped to your projects |
| Agent | `researcher` | Web research with citations and a recommendation |
| Agent | `writer` | Drafts in your voice (posts, emails, lessons, copy). Never publishes |
| Agent | `reviewer` | Fresh-context review of a diff or document, including privacy leaks |
| Skill | `/yara:setup` | First run: private folder, interview, project registry |
| Skill | `/yara:brief` | Portfolio status plus your top 3 next actions |
| Skill | `/yara:remember` | Save a decision, priority, preference or idea |
| Skill | `/yara:ai-update` | Catch up on AI news plus one experiment to try this week |
| Skill | `/yara:adopt` | Connect a repo: `AGENTS.md` + `CLAUDE.md` bridge + `.yara.yml` ([spec](docs/yara-yml.md)) |
| Skill | `/yara:new-project` | Idea → research → one-page brief → set up repo |
| Skill | `/yara:console` | Local dashboard: tokens per agent and model, tool calls, projects (opt-in activity log) |
| Hook | `hooks/hooks.json` | Opt-in activity log: metadata only, local, kept 30 days ([how it works](docs/architecture.md#activity-log-and-console)) |

## Your private context

```
~/.yara/            # or set YARA_HOME
├── profile.md          who you are, how you like to work
├── priorities.md       top 3 goals, dated
├── projects.md         your project registry
├── decisions.md        append-only decision log
├── learning.md         ai-radar's log
├── voice.md            your writing style (for the writer)
├── ideas.md
├── private-terms.txt   words that must never appear in public work
└── events/            opt-in activity log (metadata only, 30 days); see /yara:console
```

It's plain Markdown, so you can read and edit it yourself. Back it up however you like (a private repo,
iCloud, etc.), but **never inside a public repo**. Setup refuses to create it inside a git repo.

**Privacy guard:** `scripts/install-privacy-hook.sh <repo>` adds a pre-commit hook. It blocks any commit
that contains a term from `private-terms.txt`.

## How it works and why

See [docs/architecture.md](docs/architecture.md). It covers which Claude Code features this uses and the
design choices behind it.

## License
Apache-2.0
