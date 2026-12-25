# RPG backlog

The owner approves scope and controls gameplay, architecture and direction. Approval and execution are separate decisions. The owner can authorize one task or a sequence in an approved iteration. **Only the owner stages and commits changes.** No automatic push, stash, resets or background execution.

Use the main agent for coordination. Only the coordinator writes workflow state via the CLI. The owner may edit discussions directly. The analyst maintains confirmed requirements, project_lead recommends scope, developer implements and reviewer independently checks the actual result. Keep project content in English.

## Start here

Run from the root with Python 3.11. All output is JSON. Read only the records needed after the summary.

```sh
python3.11 dev/backlog.py validate
python3.11 dev/backlog.py summary
python3.11 dev/backlog.py list
python3.11 dev/backlog.py ready
python3.11 dev/backlog.py next
python3.11 dev/backlog.py blocked
python3.11 dev/backlog.py questions
python3.11 dev/backlog.py decisions
```

Ask for `$plan-iteration` to discuss an outcome. After explicit approval the host records only that scope. Ask for `$develop-task next`, `$develop-task RPG-001`, or explicitly authorize a batch such as `$develop-task iteration ITER-001`. An active iteration is a selection filter. Never infer permission to run from its status.

## Storage and planning

Each tasks/RPG-NNN.md or iterations/ITER-NNN.md file starts with TOML between two lines containing only `+++`. Keep CLI-managed headers flat, using strings, integers and arrays of strings. Keep notes in the Markdown body since header comments and formatting are regenerated. IDs are permanent. Keep closed files in place. The iteration's ordered tasks array is the sole membership record. A task belongs to at most one iteration.

The following commands illustrate a hypothetical approval. Never run examples against the real backlog without the corresponding owner instruction. Use the actual IDs printed by create. Use --help for options.

```sh
python3.11 dev/backlog.py create --type bug --title "Verify effect cancellation" --estimate S --priority 1 --bugs BUG-05 --description "See docs/bugs/effects.md#bug-05." --check "Cancelled ticks stay cancelled when the key is reused." --check "Only the new sequence runs after reapplication."
python3.11 dev/backlog.py iteration create --title "Reliable effects" --goal "Prevent duplicate ticks after reapplication." --tasks RPG-001
python3.11 dev/backlog.py iteration approve ITER-001 --owner "Owner approved the stated goal and checks in chat."
python3.11 dev/backlog.py prepare RPG-001
```

Use --requirements BR-001 BR-002 for confirmed outcomes, --depends-on RPG-001 for prerequisites and repeat --check for each observable acceptance criterion. Reference the bug registry for a bug. Investigate uncertain behavior before treating it as a confirmed defect. Sizes S/M/L are relative. Priority 1 is highest, 4 lowest. Change it with `priority RPG-001 2` on owner direction.

Keep scope, exclusions and baseline in the plan. Changes to agreed outcomes, dependencies or membership require explicit owner approval. Pause execution, record the revised scope and actual confirmation in the plan, update the affected records together and validate before resuming. Never silently repurpose an approved task. Prefer a new task for a new defect after completion.

## Execution

Commands below are suffixes for `python3.11 dev/backlog.py`.

| Command | Transition and guard |
| --- | --- |
| iteration start ITER-001 | Approved or explicitly resumed paused plan becomes active under a separate execution request |
| prepare RPG-001 | draft to ready after the readiness checks |
| start RPG-001 | ready to in_progress if eligible |
| review RPG-001 | in_progress to review after recording verification |
| request-changes RPG-001 | review to in_progress, archive old evidence and require fresh checks, at most twice |
| block RPG-001 --reason "owner_decision C-001" | Save Handoff first. Preserve the previous working state |
| resume RPG-001 | Restore the saved state after resolving all questions and clearing the reason |
| complete RPG-001 | review to done after the completion checks |
| cancel RPG-001 --owner "Reason" | Stop unfinished work by owner decision, preserving files and history |
| reopen RPG-001 --owner "Reason" | done or cancelled to draft. Recheck impact and approval before preparing again |
| iteration pause ITER-001 | Suspend an active plan. Preserve work and update Handoff |
| iteration complete ITER-001 | After verifying the goal and all tasks. Supply --owner for a revised goal after cancellation |
| iteration reopen ITER-001 --owner "Reason" | Return a completed plan to paused before reopening its tasks |

**Ready.** Confirm the description, boundaries, observable checks, references, priority, estimate, valid dependencies and explicit scope approval. Resolve known owner questions first. A ready task becomes eligible when all prerequisites are done, its iteration is active, no questions remain and no task is running or under review. Sort by priority then iteration order. Cancelled dependencies never count as done. Reassess downstream tasks when reopening a dependency.

**Done.** Verify every check against the latest work. Mark fulfilled criteria with `- [x]`. Record actual commands, results, regression evidence, controls, visual checks and gaps under Verification. For an investigation or documentation task describe the evidence checked. Record the independent verdict under Review beginning with `Passed: ` followed by reviewed changes, checks, findings and remaining gaps. Never reuse stale evidence after a change. Clear all material findings and questions. Check the diff, update affected documentation and verify the iteration outcome separately. Completion requires no commit.

## Questions, decisions and recovery

Use a proposal or discussion for tentative ideas. Reserve question for owner input that must be resolved before review or completion. Explain why the decision matters, options, consequences, recommendation and affected work. Notify the owner in chat. Continue independent work within scope. When no meaningful work remains, save Handoff and block. Use a reason such as owner_pause, technical, environment, review or conflict for other interruptions. Only the owner can lift an owner pause.

```sh
python3.11 dev/backlog.py comment RPG-001 --author developer --kind question --text "Should a tick at expiration apply? Applying it adds one hit. I recommend skipping it. The boundary test depends on this rule."
```

The owner can append a reply directly under Discussion. Use the next unused comment number, a timestamp with time zone and the original question ID. Keep the header on one line. The following reply is illustrative only.

```markdown
### C-002 | owner | decision | 2026-12-27T09:00:00Z

Reply-To: C-001

Skip a tick at expiration.
```

For a chat decision, use `comment RPG-001 --author owner --kind decision --reply C-001 --text "Source: chat. Recorded by orchestrator. ..."` with the actual confirmed decision. Then run `resolve RPG-001 C-001 --decision C-002`. An answer, proposal or recommendation alone never resolves a question. Use kind reopen with --reply pointing to the question to require a fresh decision. Preserve superseded decisions and identify them in new comments. Update requirements for confirmed general rules.

Discussion is the final section. Use plain paragraphs inside comments and evidence, without Markdown headings. Append only significant progress, questions, findings, decisions and handoffs. The host can edit the other body sections directly. Use validate after manual edits. Keep the generated section headings unchanged.

Before interruption record completed work, remaining work, affected files, Git baseline and pre-existing changes, checks, review round, stop reason, open IDs and next safe action under Handoff. A new session checks the actual working tree including untracked files before resuming. Uncommitted work exists only in this checkout. Never start overlapping work if changes or test results cannot be isolated.

## Limits

CLI operations use a local POSIX directory lock, reread known files before writing and replace one record at a time. Avoid concurrent manual edits. A sequence of commands can stop halfway. Inspect existing IDs and validate before retrying. Hand edits bypass transition enforcement. Validation checks structure and recorded evidence. The coordinator must verify consent, scope, substantive results and review independence. The CLI cannot authenticate authors or launch agents.
