---
name: new-project
description: Kick off a new project the right way, from idea to a one-page brief, research, plan and folder, then register it in the user's project list. Use when the user says start a new project, I want to build, or new idea for a product/course/business.
---

# Start a new project

## 1. Shape the idea (ask; max 6 questions, one at a time)
Who is it for (be specific)? What problem do they feel today? What will they pay for, and how much?
What does "first version done" mean? What's the deadline? What's off the table?

## 2. Research (in parallel, in one message)
Launch `yara:researcher` agents, one per question. Typically:
- competitors and pricing for this exact audience
- where the audience gathers and the words they use for the problem
- the delivery platform or tech options and what they cost
Give each one the audience and the decision it feeds.

## 3. One-page brief
Write `<project>/BRIEF.md`: audience, problem, promise, offer and price, first version scope, non-goals,
risks, success metric, next 5 actions. Have `yara:reviewer` check it for unsupported claims.

## 4. Set up
- Create the folder under the user's code root. Ask before running `git init`.
- Add a short `CLAUDE.md` (purpose, commands, conventions, non-goals). If the user has a
  `standardize-repo` skill, offer to run it.
- Add a row to `$YARA_HOME/projects.md` and a dated decision to `decisions.md`.
- If it's now a top priority, update `priorities.md` with the user's OK.

## 5. Hand off
Return the brief path and the first action, and offer to start it.
