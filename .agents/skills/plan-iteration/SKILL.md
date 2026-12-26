---
name: plan-iteration
description: Propose a small RPG iteration with project_lead, discuss it with the owner and record only the explicitly approved scope. Never start development during planning.
---

# Plan an iteration

Read AGENTS.md, local preferences and docs/backlog/README.md. The main agent coordinates. Use python3.11 dev/backlog.py from the repository root.

1. Run validate and summary. Check Git status and unfinished work. Reuse an existing proposal when the owner is responding to it. Resolve overlap with existing iterations before adding work.
2. For a new recommendation, delegate once to project_lead following AGENTS.md. Start a fresh lead for each new plan with `fork_turns="none"` when available. Send the goal, constraints, compact backlog state, relevant decisions and last known revision. The lead uses project-review read-only. Avoid a second repository survey. If delegation is unavailable, disclose the local fallback.
3. Discuss a small observable goal, exclusions and up to five ordered candidates. Give each a title, type, outcome, BR/BUG references where applicable, priority, S/M/L estimate, prerequisites and observable checks. Surface open owner choices. Keep tentative ideas in chat. Seek explicit approval of the concrete scope. Never count an agent suggestion as consent.
4. Only after approval, check for partially created records. Reuse matching drafts. Create missing tasks in dependency order with create, using returned IDs. Create the iteration with iteration create in the owner's preferred execution order. Include exclusions and planning revision in its body. Compare the records to the agreement before iteration approve. Supply the actual owner confirmation in English. Run prepare on each task and validate. Recover interrupted writes by checking existing records before retrying.
5. Report the approved IDs, dependencies and unresolved gaps. Approval alone never authorizes iteration start, development or Git commits. If the owner also explicitly requested execution, continue through develop-task under that separate authorization.
