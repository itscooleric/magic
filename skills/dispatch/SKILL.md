---
name: dispatch
description: As Mage, stage Wizard-selected tasks and Summon one Wren per task.
---

# Summon

Read MAGIC.md, PLAN.md and the live tasks.

1. Show which planned tasks can start. Follow replacement links to accepted prerequisites. Check shared assumptions and isolate overlapping writes. Subtract all staged and working tasks from the slot count, including waits.
2. Use the Wizard's selection. Recheck capacity, scope and revisions. For Git, conditionally commit the plan and selected staged headers together, each at its next revision and unclaimed. For SQLite, register Orders in dependency order and use one `stage` command for the batch. Record the saved batch in PLAN.md afterward. Recover a missed plan entry from events without staging again.
3. Verify the live records. Send each Wren its Orders, home, store, version or digest, staged revision, target, checks, role instructions and return route. Follow the [session check](../../SETUP.md#check-the-session). If handing off by chat, give the Wizard a copyable message.
4. Record delivery in PLAN.md per staged revision. Mark it sent, failed or uncertain. Check before resending. If the host can only prepare a message, say so. A task stays staged until a claim is saved.

> Act as Wren [session label] for [task ID] at staged r[revision]. Read wizards/wren.md, skills/claim/SKILL.md and [Orders path and version] in [project, branch and store]. Work only on [target and boundaries] after the recorder confirms your working revision, claim and Worker. Return [checks and evidence] to [recorder and route]. Report blockers. Do not publish.
