---
name: claim
description: Claim one staged Magic task or resume it after a verified handoff.
---

# Claim or resume

Read MAGIC.md and verify the current Orders with the recorder or live store. Match the project, ID, revision, objective and approved target. A new claim requires **staged** and **unclaimed**.

## Claim once

**SQLite.** Check the Orders digest. Ask the recorder to run `python3 -m magic claim T-004@2 --actor worker-4` with the actual ID, staged revision and worker. Use the returned claim. See SQLITE.md for project selection.

**Git.** Set working at the next revision. Use a fresh Claim (`C-` and 4–32 uppercase letters or digits) and a unique Worker label for this session. Use 1–64 letters, digits, dots, underscores or dashes starting with a letter or digit. Reserve `none` for unclaimed tasks. Record progress in Update and the first check in Next. The recorder saves unless direct updates are enabled.

Run optional helpers from the **kit root**, using the actual task path in the project home. The first example prints a proposal. The second checks the saved file after confirmation. Use your assigned label and confirmed revision and claim. Never adopt a different label from the file.

```bash
python3 tools/claim.py /path/to/home/tasks/T-004.md 2 --worker writer
python3 tools/claim.py /path/to/home/tasks/T-004.md 3 --worker writer --verify C-7Q2P
```

A direct Git writer commits only the task file against the observed shared head. The recorder refreshes any tracked dashboard separately. Push normally. If rejected, fetch and check for the exact saved result. Replay that commit once only if the task was untouched and the original plan, scope, prerequisites, capacity and access still apply. Stop on any doubt, relevant change or second rejection. Never force or overwrite a competing claim.

**Both stores.** Verify the saved working state, ID, new revision, worker and exact claim. Ask the recorder for confirmation if needed. Wait until confirmed before starting.

## Milestone and handoff

Before edits, Milestones and returns, check the live revision, claim and Worker against your confirmation. Stop and ask the recorder on a missing or different holder, even if the claim still matches. Retain the claim, advance one revision and name the outcome or known wait and next action. Use `milestone` in SQLite. In Git keep Worker intact, fill in Update and Next, and add evidence to the body. If unsaved, send the recorder **UNSAVED** with the expected revision.

Only the recorder can transfer a working claim. Confirm the previous session stopped, inspect the artifact and reconcile pending writes. At the next revision keep the claim. In Git replace Worker with a fresh session label and record both labels in the task history. In SQLite use `handoff ID@REV CLAIM NEW_WORKER` with the recorder's actor label. Supply the verified result to the new Wren. Resume at the first unfinished check.
