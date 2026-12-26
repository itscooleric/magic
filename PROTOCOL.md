# Magic · coordination protocol 0.3

The **Wizard** is the human owner. A **Mage** plans the work. A **Wren** executes one task. A **Crow** independently reviews a specific version when requested or required. Assign one recorder per task, usually the Mage. Recording is a duty that can stay with the same person across chats.

## 1. Talk through the plan

Start with [setup](SETUP.md). Give the [Mage](wizards/mage.md) a brief, voice transcript or conversation. Preserve explicit corrections and unresolved questions. Keep approved summaries in the project and raw recordings at the source.

| Record | What belongs here |
| --- | --- |
| [PROJECT.md](templates/project.md) | Goal, vocabulary, sources, scope and shared decisions |
| [PLAN.md](templates/plan.md) | Objectives, task order, shared assumptions, selections and delivery results |
| [Git Orders](templates/task.md) or [SQLite Orders](templates/task-sqlite.md) | Objective and Needs in the header, then assignment, Target, Allowed and numbered checks |
| Git status fields or latest [SQLite event](SQLITE.md) | Current state, revision, claim, progress and next step |

Use one measurable objective per task. Name each target and version even when work lives in a separate repository. A [Cabal](skills/vote/SKILL.md) can advise on a fixed proposal. Preserve dissent. The Wizard decides.

## 2. Pick what starts

The Mage shows prerequisites, conflicting edits and free slots. Count staged and working tasks, including waits. The Wizard selects a batch of independent work. Stage it together, then [Summon](skills/dispatch/SKILL.md) a Wren for each task. Record delivery separately. An invitation alone leaves the task staged.

## 3. Follow one task forward

| State | Next action |
| --- | --- |
| planned | Amend the Orders if needed. Each save advances the revision. |
| staged | Freeze the selected Orders. An unclaimed task holds a slot. |
| working | One Wren has a [confirmed claim](skills/claim/SKILL.md). Save Milestones, waits, tests and [Crow findings](skills/review/SKILL.md). A Crow takes no claim or extra task slot. |
| review | The Mage has verified every check and frozen the exact evidence for the Wizard. Release the slot. |
| done | The Wizard accepted that result. Later enhancements get fresh tasks. |

A new task starts at r1. Every saved change advances its own revision once. Once claimed, keep the same claim through review and closure. A Wren corrects work within scope during execution. If a session ends, the recorder verifies it stopped, reconciles the artifact and pending writes, then records a handoff to the new worker with the same claim and a higher revision. Silence cannot release a claim.

### When requirements change

Check the plan, dependencies, shared assumptions and work already underway. A fourth calculator theme affects the selector, the stylesheet and the manual, even if the last two can run in parallel. Tell affected Wrens to pause and reconcile what they already changed.

- **Planned correction.** Edit the Orders and save a revision. In SQLite the recorder uses `amend`.
- **Replacement.** Before formal review, the Wizard can close obsolete work as **superseded**. In review, the Wizard uses `revise` to close it as **changes requested** against the reviewed evidence.
- **Cancellation.** The Wizard may close an open task as **cancelled** with a reason. Dependents wait until replanned. A closed task stays closed.

For a replacement, save the closure and a linked successor together. Carry forward the objective, decision, evidence reference and revised checks. The successor starts planned, r1, unclaimed, using the next version such as `T-003-v2`. Revisit related Orders. Dependents follow replacements through to acceptance.

## 4. Save once and recover

Use one store per project. The recorder verifies authorization and decisions. Allow direct writes only for the Wren's own claim and Milestones when conditional saves are available.

**Git.** Read the current shared head and task. Check ID, state, revision, Claim and Worker. Use `Worker — none` until pickup. Keep the assigned Worker through Milestones, review and closure. Only a confirmed recorder handoff changes the holder. A missing or mismatched holder stops a Wren even with a matching claim. Labels are not authentication. Commit against that head, push normally and verify the shared result. Keep `DASHBOARD.md` out of task commits. If tracked, the recorder regenerates it from the latest shared tasks and commits it separately.

On a rejected push, fetch first. If the intended result already landed, confirm it. Replay the original commit **once** only if it changed just one task file, that file was untouched upstream and the plan, scope, prerequisites, capacity and permissions still allow the same action. Keep the original claim label. If anything relevant changed or the retry fails, stop and reconcile. Never force a competing claim.

**SQLite.** Verify the Orders against the current event. Use [actions](SQLITE.md) on the designated recorder host. A committed event confirms the save. A new chat can ask that recorder for a verified snapshot. A new host needs a verified restore with matching Orders.

If a save is impossible, label it **UNSAVED** and provide the proposed update and expected revision. For an uncertain result, read back once. If unresolved, stop. Never repeat external work to repair its record.

## 5. Ask where things stand

[Status](skills/status/SKILL.md) reads the store. For each result distinguish the implementation, tested version, merge destination and deployment. Give evidence for each or mark unknown or inapplicable. A done task records acceptance only. Git dashboards and SQLite exports are summaries. Check the live record before working. Collect approved [feedback](templates/feedback.md) and [reflect](skills/reflect/SKILL.md) on request. The Wizard decides which improvements to adopt.
