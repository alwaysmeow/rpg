---
name: develop-task
description: Coordinate an approved RPG task, resume a handoff or run an explicitly authorized sequence of tasks with independent review. Use for backlog execution and owner replies.
---

# Execute approved work

The main agent owns coordination and backlog writes. Read AGENTS.md, local preferences and docs/backlog/README.md. Use python3.11 dev/backlog.py. Keep all Git commits and staging with the owner.

## Select and recover

- A status request is read-only. For a reply, record the actual decision, resolve the corresponding question and report readiness. A reply alone never starts work.
- Default to one named or next task. Run a batch only on explicit request for a limit or an entire named iteration. Count distinct attempts, including blocked tasks. Stay inside that iteration. A previous active status alone gives no execution authority in a new chat.
- Run validate and summary. Read the selected plan, current task, handoff and relevant references. Start an approved iteration only under an execution request. Respect pauses. Check next or the specified task against ready. Never silently substitute a different task in single mode.
- Check Git status, staged and unstaged diffs, and new files. Record a per-task baseline including pre-existing changes and untracked content. Check whether another worker is active before taking over. For interrupted work, reconcile actual files and evidence with the handoff, recheck dependencies and rerun uncertain checks. Continue the recorded phase. Use resume only when all blockers are cleared and an owner pause has been explicitly lifted. Use start for a ready task.
- Keep one writer at a time. Preserve unrelated edits. If changes cannot be attributed or isolated, stop and explain. Never stash, discard, stage or commit changes automatically.

## Implement and review

1. Delegate to developer for implementation with task ID, approved scope, checks, baseline, relevant decisions and constraints. Use fix-bug for a documented bug, implement-feature for features and refactors. For other types request only the agreed output and applicable checks. Keep direct pairing local if explicitly requested. Return changed paths, evidence per criterion, risks, remaining work and owner questions. No nested delegation.
2. Record substantial progress and verification in the task. For owner questions follow the blocking protocol in the backlog guide immediately. Continue independent work within scope. Save a handoff and block when progress stops.
3. Enter review after verification. Request an independent reviewer per AGENTS.md with fresh context where available. Send requirements, approved decisions, acceptance criteria, baseline and the actual change boundary including new files. Omit the proposed solution and developer verdict. For docs and investigations check the deliverable against sources. A local fallback can identify issues but cannot certify an independent review.
4. Record findings with severity, trigger, evidence and regression check. Return critical, major and unmet criteria via request-changes. Give developer at most two correction rounds after the first review, counting prior rounds across sessions. Rerun checks and review the revised work. Block on unresolved material findings, unavailable mandatory checks or missing independent review. Never expand scope to clear a suggestion.
5. Verify the Definition of Done yourself. Update linked documentation and bug index only after confirmed checks. Record the review boundary and remaining gaps. Recheck changes made after review and repeat review for substantive changes. Mark fulfilled criteria, record the current verdict and run complete then validate. Never turn a failed CLI operation into a manual status edit.

## Continue or stop

Recompute eligibility after each task. Proceed only within the authorized limit if the previous changes can be isolated, including partial work on blocked tasks. Stop on conflicts, invalid state, exhausted limit, owner stop or no eligible work. Complete the iteration only after verifying its overall outcome and any explicit scope revisions. Report results, evidence, unverified areas, owner questions and the next safe step. No background waiting.
