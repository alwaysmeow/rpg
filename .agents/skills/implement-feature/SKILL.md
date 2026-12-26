---
name: implement-feature
description: Design and implement RPG features or scoped refactors in the existing Python ECS. Use for gameplay, simulation and HUD integration, including architecture discussions before coding. Use fix-bug for a documented defect and project-review for milestone planning.
---

# Develop an RPG feature with the owner

Read the repository guidelines and local preferences. Check the working tree and preserve unrelated edits. Use the relevant parts of `docs/vision.md` and linked requirements to distinguish confirmed player outcomes from tentative ideas. A request to explain or compare designs stays read-only.

## Trace one concrete example before editing

Pick an observable outcome and follow the nearest existing mechanic through the code. Identify who owns each piece of state, when it is created, what changes it, and what must survive combat, death or a new session. Check what happens on a second use. Look for an existing component, system, behaviour or builder that already handles part of the task.

For example, carrying a learned perk into a rematch depends on the lifetime of the hero and world. If the current flow discards the world, surface that conflict before choosing where to store the build. Keeping it in the application would create a second source of truth.

## Discuss decisions at the right level

- The owner decides gameplay rules, formulas, balance and direction. Permission to try temporary content covers that experiment. Keep provisional values easy to replace and label them in the report.
- Discuss changes to ECS ownership, module boundaries, public engine APIs, simulation timing or major dependencies before implementation. Explain the current constraint, recommend a design, give its trade-off and describe another viable option when useful. Ask one focused question and wait for an answer on that decision. Agreement on a player outcome can still leave its architecture open.
- Choose local algorithms, names, helpers and tests yourself within agreed boundaries. Explain consequential trade-offs. Reuse prior answers. When the evidence contradicts an assumption, show the evidence and reconsider the recommendation.

## Keep one gameplay path

- Follow the [architecture rules](../../../AGENTS.md#architecture). Before adding a behaviour, check whether configuring or combining existing behaviours covers the mechanic.

- Keep `app.py` focused on wiring and application lifecycle. Use `dev/` to assemble scenarios. Put reusable mechanics, reward handling and purchase validation in `game/`. A headless caller must be able to exercise the same rules as the HUD.
- Keep `engine/` independent of game and UI imports. Preserve fixed steps. Trace command priority, event delivery, cancellation and pending work across transitions when relevant.
- Attach runtime state to the owning entities and register systems with the world. Check the actual attachment and dispatch paths. A class in a component directory alone gives the world no ownership.
- Separate shared definitions from individual runtime state. For perks, load the JSON catalog once per world outside ECS. Each learned perk is an entity linked to its owner. Use existing source and target modifier links for stat bonuses and behaviours for triggered effects. Preserve base stats and track the source so a bonus can be removed independently.
- Have the UI submit commands. Validate against current world state at execution, emit events for outcomes and render snapshots received through the bridge. Keep direct gameplay mutations out of callbacks.
- Identify the inputs to derived data. Perk availability currently depends on learned keys and soul balance. Include new dependencies when rules change. Reuse unchanged results and check stale data after changes. Measure repeat work and memory separately before proposing optimizations.

## Verify the design as well as the outcome

Use Python 3.11 from the repository root. Add focused tests with controlled randomness and fixed steps. Exercise the real command path, an invalid request and the relevant lifecycle transition. For example, verify that a damage perk changes effective damage without altering base damage, survives a second duel and applies exactly once. Check entity ID zero or simultaneous events when relevant.

Run focused tests and relevant regressions with `python3.11 -B -m unittest discover -s dev/tests -q`. For HUD changes, exercise the interaction in the graphical app when possible. Inspect the diff for duplicated state, bypassed systems and unrelated changes. For direct pairing, explain the result through the original example, link one or two key functions and distinguish tested behaviour from assumptions and unverified UI.

For a delegated backlog task, read its acceptance criteria, decisions and handoff. Stay within the approved scope. Return the changed paths, evidence per criterion, remaining risks, next step and any owner questions to the host. Leave backlog writes to the host.
