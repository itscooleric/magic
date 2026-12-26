---
name: status
description: Report Magic progress by plan, objective, batch or task without changing records.
---

# Status or report

Read the plan and the live store. For Git, read task headers at one shared revision. For SQLite, use `python3 -m magic status` on the recorder host and `events ID` for history. Flag changed Orders. Request verified records if necessary. State the source revision, any missing files and unsaved updates.

- **Status** — Lead with decisions or waits. Group by objective. Show state, claim, last Milestone and next actor. Separate sending Orders from confirmed pickup. Follow successors and count a result once.
- **Report** — Add outcomes, changes since the requested revision, versioned evidence, peer findings, risks, unmet dependencies and the next eligible batch. Name any missing history.

For open work, run `python3 tools/dashboard.py /path/to/home/tasks --open` from the kit or `python3 -m magic --home /path/to/home status --open` on the recorder host. Check the full record for closed prerequisites.

Report delivery separately from task state. Name the implementation branch and version, what passed there, the verified merge target and deployed environment/version. Label each unknown or inapplicable step. For example, “Built and tested B on dev. Main still shows A. Deployment unverified.” Link the evidence for each claim.

Use saved event or task commit times if available. Otherwise use revisions. Quiet work may warrant a check-in. Silence, elapsed time or token counts never establish a wait, failure or abandonment. No polling, clock commands, heartbeat commits or resending Orders.
