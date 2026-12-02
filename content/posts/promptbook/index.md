---
title: "New Side Project: A notebook you can share with your agents: Promptbook"
date: 2026-12-02T08:36:00+02:00
draft: false
tags: ["promptbook", "cli", "tui", "agents", "markdown", "side-project"]
topics: ["Development"]
---

If you work across a bunch of repos and bounce between different coding agents (`claude`, `codex`, `gemini`, `agy`, `cursor`, `opencode`, and whatever shows up next month), you probably have the same problem I kept running into: prompts, half-finished ideas, and follow-up TODOs end up buried in chat histories or scattered across random scratch files.

So I built [Promptbook](https://gcg.me/promptbook) ([source on GitHub](https://github.com/gcg/promptbook)) — a local, Markdown-first prompt notebook and todo CLI/TUI that lives right inside your workspace in `.promptbook/`.

### Why a shared notebook?

I wanted something dead simple that works equally well for me in a terminal and for any agent I point at a repo:

- **Plain Markdown in `.promptbook/`**: No database, no cloud account, no lock-in. Just files next to your code.
- **CLI + TUI**: Browse and manage prompts interactively in the terminal, or script everything with `--json` (usually aliased as `pb`).
- **Agent-aware**: Assign a prompt to a specific agent with `--agent`, or leave it unassigned so whichever agent you open next can pick it up.
- **Priorities, due times, and history**: Tag tasks with `--priority` or `--due`, mark them done with `--actor` and `--note`, reopen them, or check the audit trail with `promptbook log`.
- **Built-in agent skill**: Run `promptbook skill` to print or install the embedded skill so your agents know how to check open prompts, record follow-ups, and close tasks when they finish.

```sh
promptbook init
promptbook add --title "Refactor webhook retries" --body "Add exponential backoff" --priority=high
promptbook --agent=claude
```

That's really it — a small tool that stays out of the way and gives you and your agents a shared place to leave notes for each other.

Check it out at [gcg.me/promptbook](https://gcg.me/promptbook) or grab the code on [GitHub](https://github.com/gcg/promptbook).
