---
name: ai-update
description: Catch up on what's new in AI and Claude since the last check, and get one concrete experiment per relevant project. Runs the ai-radar agent and logs findings to the private learning log. Use for "what's new in AI", "what did I miss", "latest Claude features", or a weekly learning routine.
---

# AI update

1. Launch the `yara:ai-radar` agent. Pass any topic the user named (for example "MCP", "Claude Code
   hooks", "voice"). If they named none, ask for a general sweep since the last `learning.md` entry.
2. When it returns, show the user:
   - the items (what changed / why it matters / try it in)
   - **one thing to try this week**, chosen against `priorities.md`
3. Offer to start that experiment now, in the named project.
4. If the user adopts something, record it with the `remember` format in `decisions.md`.

To run this automatically every week, the user can schedule it with the `schedule` skill, for example
"every Monday 8am run /yara:ai-update".
