# Magic

```

  ███    ███  █████   ██████  ██  ██████
  ████  ████ ██   ██ ██       ██ ██
  ██ ████ ██ ███████ ██   ███ ██ ██
  ██  ██  ██ ██   ██ ██    ██ ██ ██
  ██      ██ ██   ██  ██████  ██  ██████

  you decide, agents do the work     0.3.0
  ────────────────────────────────────────

  plan ──► pick ──► one task each ──► proof
```

Magic helps you run a project with AI agents. It is a set of plain-text instructions you give to any chat or coding agent, plus small Python helpers that keep track of the work.

Talk through a project with a Mage. Pick what starts. A Wren executes one task and returns proof. For an independent check, ask a Crow to review that version. You decide whether to accept it. A fresh chat can recover the work from the project records.

[Set up a project](SETUP.md) · [Read the protocol](PROTOCOL.md) · [Try the calculator](PILOT.md) · [Copy a Mage prompt](CHAT.md)

> **Early release.** Expect commands, file formats and names to change between versions. Start with a practice copy. The workflow has been rehearsed on small projects. The rules are instructions, and an agent can ignore them, so check its work before you accept it. [Security notes](SECURITY.md)

## Try it in two minutes

**In any chat.** Paste [the Mage prompt](CHAT.md#copy-this) into a new chat and describe something you want built. You get a plan, open questions and tasks to choose from. Nothing to install.

**On your computer.** You need Git and Python 3.10 or newer. There are no Python packages to install. Clone this repository, open a terminal in its folder and run:

```bash
python3 tools/dashboard.py example --open
python3 -m lab.sqlite_demo
```

The first command shows the open tasks in the [calculator example](example/README.md). The second replays that project in a temporary folder. The records stop partway on purpose, with two tasks still open. To see the result, open `example/app/index.html` in a browser and use the finished calculator.

Sub-agents are optional. The Mage [checks the current session](SETUP.md#check-the-session) and can give you Wren Orders or a Crow review prompt to paste into a fresh chat. A solo walkthrough counts as a self-check.

## Your first Git task

Make a practice copy beside this folder and set it up:

```bash
git clone . ../magic-practice
cd ../magic-practice
python3 tools/init.py
```

This creates `PLAN.md`, `tasks/` and the other project files. In `MAGIC.md`, set **Home** to this checkout and branch. Under **Authority**, name yourself Wizard and recorder and allow the Wren to create only `NOTE.md`.

Take each role in turn. The [terms](#roles-and-terms) are listed below. A revision (r1, r2) counts the saved versions of a task. At each one, update **State**, **Revision**, **Update** and **Next**, then commit the changed files. Keep the long dashes in the task header.

1. **Plan · r1.** Copy [the Git template](templates/task.md) to `tasks/T-001.md`. Replace every part in [brackets] and remove the Follows line. Put the goal in `PLAN.md`. Keep only its ID in the task header (`- Objective — O-01`). Your Orders are to create only `NOTE.md` containing one line, `Ready`. Set Needs to `none`. The check is an exact match.
2. **Stage · r2.** As Wizard, select T-001 with a line under **Decisions and delivery** in `PLAN.md`. As recorder, set State to `staged` and Revision to `2`. Leave Claim as `unclaimed` and Worker as `none`. Summon one Wren. For solo practice, switch roles.
3. **Claim · r3.** The Wren proposes `working`, revision `3` and a fresh Claim like `C-7Q2P`. The recorder sets `Worker` to this Wren’s session label, such as `wren-1`, and commits the claim. `python3 tools/claim.py tasks/T-001.md 2 --worker wren-1` prints the whole updated file to save. Verify both with `git show HEAD:tasks/T-001.md` before starting. Keep Claim and Worker through `review` and `done`.
4. **Review · r4.** As Wren, create and commit `NOTE.md`. As Mage, read it, record the file commit and check result in the task, then save `review` at revision `4`.
5. **Decide · r5.** As Wizard, accept that version. Record the decision, set `done` at revision `5` and commit. Read the history with `git log -- tasks/T-001.md`.

For open tasks only, run `python3 tools/dashboard.py tasks --open`. A [SQLite](SQLITE.md) project uses `python3 -m magic status --open`. Each shows planned, staged, working and review tasks without writing files.

Run `python3 tools/dashboard.py tasks` to regenerate the full Git summary. Add `--check` to validate it without writing. Invalid headers fail either command, even if the summary matches. If you track `tasks/DASHBOARD.md`, commit it separately so parallel task updates can land independently.

In separate windows without shared tools, a human relays the Orders, proposed updates and recorder confirmations. A chat that cannot edit files can report findings or propose changes.

## Roles and terms

| Term | Meaning |
| --- | --- |
| Wizard | Human who chooses scope and accepts results |
| [Mage](wizards/mage.md) | Planner and coordinator |
| [Wren](wizards/wren.md) | Executor who claims one task and returns evidence |
| [Crow](skills/review/SKILL.md) | Independent peer reviewer who checks one version without claiming the task or approving it |
| [Cabal](skills/vote/SKILL.md) | Optional group of Mages giving independent advice |
| Recorder | Duty to save and verify updates, usually held by the Mage |
| Orders | Objective, prerequisites, assignment, boundaries and checks |
| [Summon](skills/dispatch/SKILL.md) | Send staged Orders to a Wren |
| [Milestone](skills/claim/SKILL.md) | Saved progress, finding or known wait |

## Choose one store per project

- **[Git](PROTOCOL.md#4-save-once-and-recover)** is the default. Humans and agents apply the workflow rules. Optional helpers validate headers and [propose or verify claims](skills/claim/SKILL.md). Direct edits can bypass them. The shared branch holds history.
- **[SQLite](SQLITE.md)** checks revisions, prerequisites, slots, labels and decisions in transactions. State stays on one trusted recorder host. Other sessions request verified updates from the recorder. Back up the database alongside the matching project files.

Both use Markdown Orders. Only Git keeps live status in the task file. Clients can change between sessions.

## License

Magic is available under the [MIT License](LICENSE). Copyright (c) 2026 ericiscool.net.
