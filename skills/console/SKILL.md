---
name: console
description: Open the Yara Console, a local dashboard of what your agents did (sessions, tokens per agent and model, tool calls, projects). Turns on the opt-in activity log the first time, after asking. Use when the user says console, dashboard, usage, how many tokens, what did my agents do, or turn logging on/off.
---

# Yara Console

The plugin root is two levels above this skill's folder. Call it `ROOT`. Resolve
`CTX="${YARA_HOME:-$HOME/.yara}"`; never hardcode `~/.yara`.

## 1. Check the log
Run `python3 "$ROOT/scripts/console.py" --status`.

## 2. If logging is OFF, ask before turning it on
Explain in plain words, then ask (yes/no):
- Yara will record **metadata only**: which agents and tools ran, how long they took, token counts, and the
  project folder name. Never prompts, code, tool inputs or outputs, or file paths.
- It covers **every** Claude Code session on this machine while the plugin is installed, including scripted
  `claude --print` runs.
- Files stay in `$CTX/events/` on this machine, are never sent anywhere, and are deleted after 30 days.
- To stop at any time: delete `$CTX/events/` (this also deletes the log).

Only on a clear yes: `python3 "$ROOT/scripts/console.py" --enable`. On no, stop here.

## 3. Start the Console
Run it in the background: `python3 "$ROOT/scripts/console.py"` (add `--port N` if 4747 is taken). Then give
the user `http://127.0.0.1:4747`. It listens on this machine only and is read-only. Note that a fresh log fills
up as sessions run; the first numbers appear after the next tool call or turn.

## 4. Turning it off
If the user asks to stop logging, confirm first (it deletes the history), then remove `$CTX/events/`.
Stop a running Console with Ctrl+C in its terminal, or by ending the background task.

Never copy anything from the log into a repo, issue or external service.
