---
name: remember
description: Save a decision, priority, preference, project change or idea to Yara's private context so every future session knows it. Use when the user says remember, note that, we decided, from now on, or add to my ideas.
---

# Remember something

Resolve `CTX="${YARA_HOME:-$HOME/.yara}"`. Pick the single right file:

| It's a... | File | Format |
|---|---|---|
| decision | `decisions.md` | `- YYYY-MM-DD: <decision>. Why: <reason>.` (append; mark old ones `~~superseded~~`) |
| goal / priority | `priorities.md` | update the list, keep dates |
| how I like to work | `profile.md` | under "Working preferences", with the reason |
| project change | `projects.md` | edit that project's row |
| idea for later | `ideas.md` | `- YYYY-MM-DD: <idea> (related: <project>)` |
| writing style | `voice.md` | add the trait plus an example |

Rules: use absolute dates. Check for an existing entry and update it instead of duplicating. Never store
passwords, keys or tokens. Use "Client A" instead of real client names. Confirm in one line:
`Saved to <file>: <summary>`.
