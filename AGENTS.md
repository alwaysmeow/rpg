# RPG development guidelines

This project is an original RPG built on a custom Python simulation engine.

If `AGENTS.local.md` exists beside this file, read it before starting work and apply its additional collaboration preferences. If absent, proceed with these guidelines.

## Language

Always use English for all project content, including file names, identifiers, comments, docstrings, documentation, tests, configuration, UI text, log messages and commit messages. Use the user's preferred language in conversation.

## Project workflows

- For a requirements interview or an explicit `analyst` request, apply the `analyst` profile in the current chat so the owner can answer directly. Read `.codex/agents/analyst.toml` if present, otherwise `dev/agents/analyst.toml`. Keep the interview in one conversation.
- For project planning, read `docs/vision.md` and relevant linked requirements. Base priorities on confirmed outcomes and label assumptions about open decisions.
- For `$project-review` alone, run the skill locally. If unavailable, read `.agents/skills/project-review/SKILL.md` or fall back to `dev/skills/project-review/SKILL.md`.
- When asked to use `project_lead`, delegate the review once to that role. If unavailable, ask one fresh subagent to follow `developer_instructions` in `.codex/agents/project-lead.toml` or `dev/agents/project-lead.toml`. Pass the current goal and constraints. If delegation is unavailable, apply the profile locally. Disclose fallbacks and avoid a second review pass.
- For an explicit `developer` request, apply `.codex/agents/developer.toml` in the current chat so the owner can discuss decisions directly. If the owner requests delegation, pass the agreed scope and decisions to the named role and relay unresolved questions.
- For RPG feature implementation or a scoped refactor, use `$implement-feature`. If unavailable, read `.agents/skills/implement-feature/SKILL.md`. Keep design discussions read-only until implementation is requested.
- If the requested `$fix-bug` skill is unavailable, disclose the fallback and follow `.agents/skills/fix-bug/SKILL.md` manually.
- When the user requests an independent `reviewer`, spawn the named `reviewer` agent with the scope and requirements, omitting the proposed solution. If the role is unavailable, disclose the fallback and ask a fresh subagent to follow `developer_instructions` in `.codex/agents/reviewer.toml`. If delegation is unavailable, disclose that the review is local.

## Backlog coordination

- For iteration planning use `$plan-iteration`. For approved task execution or resumption use `$develop-task`. If unavailable, read the matching `.agents/skills/<name>/SKILL.md` locally. Keep direct interviews, pairing and standalone reviews under the workflows above.
- Read `docs/backlog/README.md` and start with `python3.11 dev/backlog.py summary`. The main agent coordinates and owns state changes. Use the CLI for transitions. Keep owner decisions distinct from proposals. Record confirmed chat answers in the task and notify the owner about unresolved questions.
- In this workflow delegate planning once to project_lead, implementation to developer and independent checks to reviewer. Only the host delegates. Respect an explicit request to work locally. Never certify a local self-check as independent.
- Scope approval alone never starts work. Execute one requested task by default. Run multiple approved tasks sequentially only under an explicit batch or iteration request. Stop if unfinished edits cannot be isolated. Leave Git staging, commits and pushes to the owner.

## Context and tool output

- Prefer one coordinator chat per iteration. At completion or a long pause, leave a concise outcome or handoff in the backlog so a fresh chat can recover. If the owner continues in the same chat, follow the current request using the latest records. Never require a chat switch or infer permission to resume.
- Start each delegated specialist, including fallback agents, with `fork_turns="none"` when available. Supply a self-contained assignment with relevant decisions, constraints and precise file or section references. Keep direct interviews and pairing in the current chat.
- Reuse the developer and independent reviewer in their respective roles for related tasks and corrections within an iteration. Use a fresh reviewer for the affected work if the previous reviewer missed a confirmed defect in that logic or a revised requirement or core contract invalidates their assumptions.
- Start fresh at a new iteration, after a long pause with substantial history, or when moving to unrelated work with a large context. If context size is visible, use 60–80k tokens as a reminder to reassess at a safe boundary. Finish or hand off active work before replacing an agent.
- Locate symbols with `rg` and read relevant sections and callers first. Reuse unchanged information within a session. Recheck mutable state on recovery. Start diff inspection with changed paths and stats, including a separate check for untracked files. Expand to the actual changes and surrounding code needed for verification.
- Group independent reads when practical. Prefer quiet test output and aggregate counts or selected events for repeated scenarios. Preserve exit status, warnings, failures and relevant tracebacks. Expand output whenever needed to diagnose a failure or substantiate a result.

## Architecture

- `engine/` owns simulation time, entities, components, scheduling and event delivery. Preserve fixed-step simulation and keep the engine independent of `game/` and `ui/`.
- `game/` owns RPG rules. Use components for state, systems for mechanics and behaviours for composing abilities and effects. Keep simulation runnable without a graphical window.
- Design each behaviour around one reusable mechanic. Name it for the operation and parameterize what varies across abilities and effects. Compose and configure behaviours where the ability or effect is defined. For example, Fireball uses `InstantDamageBehaviour(amount=30, damage_type=DamageType.Magic)`. Other spells can reuse the same behaviour with different values.
- Use commands to request scheduled actions and events to report what happened. Check execution order and cancellation semantics before changing the scheduler.
- `ui/` owns Pyglet rendering and input. Read simulation state through snapshots and the bridge. Keep gameplay decisions and direct world mutations out of the renderer.
- `config/` holds runtime settings, `templates/` holds entity data and `dev/` contains development scenarios.

## Run and verify

- Run commands from the repository root using Python 3.11. Launch the graphical app with `python3.11 main.py`. The app uses Pyglet and Rich.
- For a headless duel, create a `GameWorld`, call `dev.test_scripts.test_script(world)`, attach `ui.logger.Logger(world, sink=lambda _: None)` to `world.logger` and advance with `world.update(1 / 60)`. This scenario has no assertions of its own.
- Reproduce bugs before fixing them when possible. Control randomness, use fixed simulation steps and add focused regression tests for changed behaviour.
- Check relevant boundary cases, such as entity ID zero, simultaneous lethal hits or commands pending after combat ends.
- Report what you ran, what you observed and what remains unverified. Distinguish headless checks from visual inspection.
