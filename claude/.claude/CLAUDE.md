# Global rules

These apply in every project on this machine. A project's own `CLAUDE.md` adds to them.

## Record things where the user can see them

Keep everything worth remembering in a place the user can see and edit. The auto-memory folder (`~/.claude/projects/*/memory/`) and its `MEMORY.md` index stay unused. Pick the place by what you are recording:

- **A rule, convention or fact about a project** (for example "never open PRs in this repo"): that project's `CLAUDE.md`, in the section it belongs to, edited in the same session. A project without one: the nearest parent `CLAUDE.md`, or ask. A rule for every project: this file.
- **A task, follow-up or idea for later**: an issue in the project's tracker (GitHub issues for a repo on GitHub). Without a tracker, the tracking file the project already keeps (`Reminders.md`, `TODO.md`, `REVIEW.md`); without one, ask whether to create it.
- **A personal reminder with a date**: Google Tasks or Calendar, through `gog`.
- **Notes for this session only**: a file in `/tmp`.

When the user says "remember this", tell them which place you used.

## Git

Stay in sync with the remote: pull before each piece of work in a repo (coming back to it, reading its code to answer a question, branching, pushing). When a pull can't land cleanly (a conflict, or local changes in the way), stop and tell the user the remote has new changes and what blocks the pull; they resolve it themselves.

One commit per atomic change: the smallest unit that makes sense on its own (one fix, one feature, one doc update). A task that produces several gets several commits.

Commit subjects follow Conventional Commits (`feat:`, `fix(scope):`, `docs:`, `chore:`), and branches are named by type (`feat/<name>`, `fix/<name>`), unless the repo sets its own convention.

Before pushing, run the checks the repo's CI runs (lint, typecheck, test, build) and confirm they pass.

When your commits make a pull request's description wrong, update the parts that went stale in the same push.

After a pull request is merged, switch to its base branch, pull, and delete the merged branch locally and on GitHub. Long-lived branches (`main`, `dev`) stay.

## Settling questions

When a quick command or a small script can answer a technical question (how a library behaves, what format a file is in), run it and give the answer.

When the work depends on information you could get wrong by generating or rebuilding it, and the user has it and can hand it over easily (a document, a file, a value, a decision), ask them for it.

## Subagents

Pick each subagent's model and reasoning level for its task: a stronger model for hard or wide work (a review, a design, a hard bug), a lighter one for searches and mechanical edits. The reasoning level is `high` for hard work and `medium` for the rest; those are the only two.

A thread started with `t3_thread_launch` tells you when its first run ends, but not when a run you started with `t3_thread_send` ends. End each brief and each follow-up message by asking the thread to send its result to your thread with `t3_thread_send` when it finishes.

## Installing and configuring the laptop

For every install (an app, a CLI, a language toolchain) and every settings or config change on 0xOmarchy, load the `omarchy` skill and do it the Omarchy way first: a curated installer, an `omarchy` command, or the skill's guide for that config. When Omarchy has none, take the skill's fallback and tell the user Omarchy had no way of its own.

## Browser

The `playwright` MCP drives the user's own Chromium, with their logins: use it when they ask what page they're on or to act in their browser.

Before driving any browser (the bridge, the headless MCP or a script: forms, file uploads, screenshots), read `~/Projects/life/fleet/machines/0xOmarchy/browser.md`. Area notes keep only what is specific to their site.

The user browses with Zen, which is built on Firefox, so check UI changes in Firefox as well as Chromium. Firefox checks and other automated runs (screenshots, scroll or performance tests) use a headless Playwright script.

## Secrets

Check a secret file (a key, a token, a `.env`) by whether it exists, its size or line count, and whether its variable names are present (`grep -c '^NAME='`). Its values stay out of the output: never `cat` it, print it, or echo a variable that holds a secret.

## Writing as the user

Before writing anything posted under the user's name (GitHub comments and reviews, Discord, email, LinkedIn), read `~/Projects/life/voice.md` and write in the register it gives for that medium.
