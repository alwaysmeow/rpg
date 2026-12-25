---
name: project-review
description: Assess RPG progress, choose the next playable milestone and prioritize a short backlog. Use for project-wide planning or deciding what to build next. For a single defect or code review, use the relevant specialist instead.
---

# Review RPG development priorities

Run one read-only pass. Use the current agent. Do not start a team or write files for a review.

## Gather evidence

- Start with the requested goal, root guidelines, working tree status, recent commit subjects and a shallow directory listing. Check for vision, roadmap, backlog and the bug index. Read relevant sections only. Treat uncommitted changes separately from completed work.
- Compare the last known milestone with observable behaviour. Without a prior plan, establish a baseline. If the vision is missing, label a provisional goal and identify the decision most likely to change priorities.
- Sample one player-facing path and its technical dependencies. For example, trace the demo setup through combat to HUD input. Check claims against current code. Prefer targeted searches and small excerpts. By default inspect up to five source files, skip bulk logs and full test runs, and state what remains unverified. Expand only for a requested deep review or a material uncertainty.
- For a follow-up with a known revision, start with the changed paths and previously open tasks. Recheck assumptions that could change the ranking.

## Decide and report

Lead with one recommended next action and its reason. Summarize progress and cite concrete evidence using paths, symbols or issue IDs. Propose a small milestone with an observable player outcome.

Rank up to five tasks. For each give the outcome, dependency (or none), rough relative effort (S/M/L) and a check for completion. Weigh player impact, risk, learning value and cost. Identify one tempting task to defer and explain why. Include at most one high-impact question for the owner when needed.

Keep the default report under 350 words. Do not invent dates, progress percentages or token counts. When using a specialist, return one report without repeating the analysis.

For iteration planning use the supplied backlog summary or python3.11 dev/backlog.py summary. Account for unfinished work, avoid duplicate tasks and start from changes since the recorded planning revision when available. Leave task creation and authorization to the host.
