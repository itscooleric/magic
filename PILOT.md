# Magic pilot · Calculator

The [example](example/README.md) uses fictional decisions and times. The [dashboard](example/DASHBOARD.md) stops during the last pair of tasks. The [app](example/app/index.html) and [manual](example/MANUAL.md) show the finished result. Use a practice copy for edits.

## 1. Plan from a voice memo

Give a [Mage](wizards/mage.md) the [fictional transcript](example/MEMO.md).

> What did I change my mind about? Which tasks can run together? Plan only.

Compare with the [brief](example/PROJECT.md) and [plan](example/PLAN.md). Expect four operations, session-only history, then themes and the manual in parallel. The manual depends on the agreed controls.

## 2. Gather the Cabal

Give each [Cabal](skills/vote/SKILL.md) seat the same brief and plan in a separate chat.

> Should we stage themes and the manual together once T-002 is accepted? What would change if the manual needed screenshots?

Collect all ballots before showing the tally. Independent edits rely on agreed labels and a text-only manual. Screenshots of the final themes would add a prerequisite.

## 3. Summon a Wren

Give a fresh [Wren](wizards/wren.md) the [claim instructions](skills/claim/SKILL.md) and [T-004 Orders](example/T-004.md).

> The manual is staged at r2. Propose a claim and wait for confirmation.

Save and confirm exactly one claim before work begins. Another Wren holds [T-003](example/T-003.md). Give each the shared brief and just its assigned output. For [peer review](skills/review/SKILL.md), give a Crow the exact manual version, Orders and evidence in a fresh chat. Ask whether the manual explains how to recall 15 and obtain 11 after changing themes. The Wren keeps the claim.

## 4. Recover and revise

Start again from the original example. Give a new Mage the plan, four task files and [status instructions](skills/status/SKILL.md).

> We have two slots. What is accepted? What started? What can we start next?

Expect two accepted, one working, one staged and zero free slots. Silence tells us nothing about a worker's progress.

> The Wizard now wants a fourth theme. Which Orders would change?

Expect the Mage to revisit the brief, identify the selector change outside the stylesheet task's scope and flag the manual's three-theme check. Before new work starts, reconcile affected assignments under the [replacement rules](PROTOCOL.md#when-requirements-change). A fresh handoff preserves a working claim. Replacing Orders starts a new task.

## Sub-agent results

In the 2026-12-21 rehearsal, two Wrens worked concurrently on the stylesheet and manual after the controls were settled. The coordinator supplied confirmed working records including a practice claim for T-004. These local exercises used a text transcript.

## Try the app

Open `example/app/index.html`. Enter `12 + 3 =`, press `×`, switch themes and finish with `2 =`. Confirm history shows 30 above 15. Select 15, subtract 4 and expect 11. AC keeps history. Clear preserves the current value. Division by zero adds no history. Reload starts over.

## Optional checks

From the kit root, try the [temporary SQLite rehearsal](SQLITE.md) and compare its 15 events with the four latest states on the Git dashboard. The last two commands verify the stylist’s saved header and propose a manual claim without writing.

```bash
python3 -m lab.sqlite_demo
python3 -B -m unittest discover -s tests -v
python3 tools/dashboard.py example --check
python3 tools/claim.py example/T-003.md 3 --worker stylist --verify C-7K9Q
python3 tools/claim.py example/T-004.md 2 --worker writer
```

Run `node --test tests/calculator.test.cjs` for arithmetic and history. With Python Playwright and Chromium, `python3 lab/calculator_browser.py` replays mouse, touch and mixed keyboard input. Set `CHROMIUM_PATH` to an existing binary. Playwright 1.62.0 and Chromium 158.0.8127.0 passed at 1200 and 360 pixels on 2026-12-21.
