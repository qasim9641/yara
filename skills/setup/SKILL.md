---
name: setup
description: First-run setup for Yara. Creates the private context folder (~/.yara or $YARA_HOME) from templates, interviews the user to fill in their profile, priorities and voice, and builds the project registry by scanning their code folder. Use when the user says set up Yara, onboard, or when the context folder is missing.
---

# Set up Yara's private context

The context folder holds everything personal. It lives **outside** any git repo, so it is never published.

## 1. Create the folder (never overwrite)
- `CTX="${YARA_HOME:-$HOME/.yara}"`. If it already exists, list what's there and only add missing files.
- Copy each file from this skill's `templates/` folder into `$CTX`. Rename
  `private-terms.example.txt` to `private-terms.txt`.
- If `$CTX` resolves to a path inside a git repository (`git -C "$CTX" rev-parse 2>/dev/null`), stop and
  warn the user: private context must not live in a repo.

## 2. Interview (short; one question at a time; skip anything already filled)
1. Name, role and what you're building. Fill in `profile.md`.
2. Top 3 goals for the next 90 days, with target dates. Fill in `priorities.md`.
3. How you like to work (review style, tools, check commands, things to never do). Add to `profile.md`.
4. Voice: paste 2–3 things you've written that sound like you, and list the languages you write in.
   Fill in `voice.md` with observed traits (sentence length, tone, words used, words avoided).
5. Private terms: client names, personal emails, internal domains that must never appear in public work.
   Add one per line to `private-terms.txt`.

## 3. Project registry
- Ask for the folder that holds the user's code (often `~/Documents/Programming` or `~/code`).
- If the user already keeps a portfolio file (for example `~/.claude/portfolio.md`), offer to import it.
- Otherwise find repos: `find <root> -maxdepth 3 -name .git -type d -prune`. For each one, read the first
  lines of `CLAUDE.md` or `README.md` and the stack files (`package.json`, `pyproject.toml`).
- Write one table row per project in `projects.md`: name, path, one-line purpose, stack, status. Ask the
  user to confirm the status column.

## 4. Optional: privacy guard for repos
Offer to install the pre-commit privacy hook in the user's public repos:
`bash <plugin-root>/scripts/install-privacy-hook.sh <repo-path>`, where `<plugin-root>` is two levels
above this skill's folder. It blocks commits that contain any term from `private-terms.txt`.

## 5. Finish
Show the folder tree and a 5-line summary, then suggest:
`alias yara='claude --agent yara:yara'` in `~/.zshrc`, followed by `/yara:brief`.
