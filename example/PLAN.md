# Plan · Build a browser calculator

**Goal** — Calculate, reuse an answer and change the look of the calculator without saving anything. See the [project brief](PROJECT.md).

## Objectives

| ID | Success looks like |
| --- | --- |
| O-01 | A first-time user can perform the four basic operations and recover from a mistake. |
| O-02 | The user can read several completed calculations and reuse any result in this session. |
| O-03 | The user can switch themes without losing work and learn the controls from one page. |

## Summon order

| Batch | Task | Objective | Requires acceptance of | Files the Wren can change |
| --- | --- | --- | --- | --- |
| 1 | [T-001 · Keypad](T-001.md) | O-01 | None | App controls, arithmetic and tests |
| 2 | [T-002 · History](T-002.md) | O-02 | T-001 | App controls, history and tests |
| 3 | [T-003 · Themes](T-003.md) | O-03 | T-002 | `app/themes.css` |
| 3 | [T-004 · Manual](T-004.md) | O-03 | T-002 | `MANUAL.md` |

The first two tasks share the display and keypad behavior. The final two can run together because the selector, names and history controls are already fixed. The manual uses text so it can be written before the colors are ready.

## Decisions and summons

- **Batch 1** — The fictional Wizard chose all four operations. The Mage staged T-001 first.
- **Batch 2** — After arithmetic passed, the Wizard selected history with no persistence. The Mage staged T-002.
- **Batch 3** — After accepting history, the Wizard selected both remaining tasks. At 10:30 the Mage staged T-003 and T-004 for two Wrens.

The [dashboard](DASHBOARD.md) captures the first pickup in batch 3. The [walkthrough](README.md) shows what comes next.
