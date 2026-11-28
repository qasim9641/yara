---
name: brief
description: Portfolio brief. Checks every active project in parallel with project-scout agents, compares the result with the user's priorities, and returns what needs attention plus the top 3 next actions. Use for "what should I work on", a morning/weekly review, or "status of everything".
---

# Portfolio brief

1. Resolve `CTX="${YARA_HOME:-$HOME/.yara}"`. Read `priorities.md` and `projects.md`. If either is missing,
   suggest `/yara:setup` and stop.
2. For every project whose status isn't `archived` or `assets`, launch one `yara:project-scout` agent
   **in a single message** so they run in parallel. Give each one the project name and absolute path.
3. Combine the results into this shape:

```
# Brief: YYYY-MM-DD
## Priorities check
<each priority → on track / slipping / no activity, with evidence from the scouts>
## Needs attention
<risks: uncommitted work, unpushed branches, stale PRs, tracked secrets>
## Quiet projects
<one line listing projects with no activity in 14+ days>
## Top 3 next actions
1. ... (project, why now, first step)
```
4. If the user passes `weekly`, also suggest a priority change if the evidence supports one. Write it
   to `priorities.md` only after the user agrees.
