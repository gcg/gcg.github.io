---
title: "Promptbook: Shared agentic prompt and plan database & TUI"
date: 2026-12-02T08:36:00+02:00
draft: false
tags: ["promptbook", "cli", "tui", "agents", "markdown", "side-project"]
topics: ["Development"]
---

I use both Claude Code and Antigravity actively, in some capacity, in almost all of my projects.

I have a personal Google One plan which comes with a very generous coding budget, a Vertex AI pay-as-you-go setup for sensitive codebases I don't want anyone to train on, and a Claude Team subscription at work, since most of my coworkers like Claude as well.

I am still actively involved in coding, reviewing and planning, so for each project (repo) I have a tmux window with a bunch of panes open running vim, claude, agy, lazygit, tests, docker, etc.

Since I am using at least claude and agy in almost all of my repos, whatever stack or flow I have should be agent and harness agnostic. And even though my coding contributions are getting smaller by the minute, I am still acting as the third agent, contributing slowly, so whatever flow I use should involve me as well :)

I use [superpowers](https://github.com/obra/superpowers/blob/main/skills/writing-plans/SKILL.md) heavily, even for small bugfixes, so even during the idea phase we can have at least 2-3 passes on the plan.

I like having local markdown files that hold all the context, so no matter which agent I run at what point, they can keep working. But I didn't like the fact that plans are their own thing. I use GitHub issues and I like them; I have worked like that for 20 years, agents can work with them no problem, so there's no need to change the flow.

I also didn't like manually managing tasks, and digging through folders trying to figure out which plans are running or pending.

That's why I built [`promptbook`](https://gcg.me/promptbook), for myself and for my agents.

[![Promptbook TUI — Dark Mode](tui-dark.png)](tui-dark.png)

If you have a similar old-fashioned style of working with agents and still want to be involved, it might be a good choice for you as well.

It is a small TUI for you, plus some skills and a CLI for your agents. It uses standard markdown files as its database, which you can either ignore from git or track in git.

[![Promptbook TUI — Implementation Plans](tui-plans-dark.png)](tui-plans-dark.png)

You can set up issue tracking so the agent creates and closes issues based on the plan status.

You can isolate tasks and plans per agent, or create plans and tasks for any agent to pick up.

[![Promptbook TUI — In-App Markdown Editor](tui-editor-dark.png)](tui-editor-dark.png)

It also fits nicely in a narrow tmux split, and there's a light mode too.

[![Promptbook TUI — Narrow tmux Split](tui-narrow-dark.png)](tui-narrow-dark.png)

[![Promptbook TUI — Light Mode](tui-light.png)](tui-light.png)

I am actively developing and using the project in my own workflows, so all additions are backwards compatible.

Give it a try if you think it might improve your workflow as well: [gcg.me/promptbook](https://gcg.me/promptbook) or the source on [GitHub](https://github.com/gcg/promptbook).
