---
name: fix-bug
description: Reproduce and fix a documented RPG defect such as BUG-05 using a failing regression test. Also supports a read-only reproduction or dry run when requested.
---

# Fix a documented RPG bug

Find the ID in `docs/bugs/README.md` and follow its link. Read the shared scenario setup, the acceptance criteria and relevant code. Treat the proposed cause as a hypothesis. If a gameplay rule is undecided, isolate the decision for the owner before changing behaviour.

## Reproduce

Identify the observable invariant and the smallest public API sequence that breaks it. Use Python 3.11 from the repository root. For simulation tests use a fresh world, controlled randomness and fixed steps. For engine defects prefer a small engine-only test and verify the gameplay scenario separately.

For a dry run or reproduction-only request, run probes in memory with `python3.11 -B`, report expected and actual outcomes and propose a regression assertion. Stop before writing files.

## Fix and verify

1. Use the existing test runner or Python's `unittest` if none exists. Add a focused regression test and confirm it fails for the reported reason. If the behaviour already passes, investigate the discrepancy before making changes.
2. Implement a focused fix while preserving unrelated behaviour and public contracts. Keep assertions independent of the chosen implementation.
3. Run the focused test, relevant existing tests and the original scenario. Include a control case that should remain unchanged. Review the diff for unintended changes.
4. Update the issue and index only after verifying the acceptance criteria. Leave unresolved parts open. Report the cause, key implementation choice, checks run and any gaps.

For a delegated backlog task, defer the issue and index update in step 4 to the host after independent review. Summarize the failing and passing observations without bulk logs. Return reproduction evidence, changed paths, verification against each criterion, gaps and unresolved owner decisions. Leave backlog writes to the host.
