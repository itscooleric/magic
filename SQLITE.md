# SQLite mode

Keep the brief, plan and [Orders](templates/task-sqlite.md) in Markdown. One trusted recorder host saves state in `.magic/queue.sqlite3` on persistent local disk. Remote chats request verified updates. Choose [Git mode](PROTOCOL.md#4-save-once-and-recover) if the team only shares a remote branch.

Use Python 3.10+ with `sqlite3`. From the kit, `python3 -m lab.sqlite_demo` replays the [calculator](example/DASHBOARD.md) in a temporary home. Expect 15 events, two tasks done, one working and one staged.

## One task in a disposable project

Run the Bash blocks in order from the kit in one shell. Evidence and decisions are simulated. For live work, follow [setup](SETUP.md), match MAGIC.md and run `init` once on the recorder host.

```bash
TRIAL=$(python3 -c 'import tempfile; print(tempfile.mkdtemp(prefix="magic-"))')
printf 'Practice files in %s\n' "${TRIAL:?}"
python3 tools/init.py --home "$TRIAL/live"
magic_trial() {
  python3 -m magic --home "$TRIAL/live" "$@"
}
magic_trial init --owner wizard --recorder mage --slots 1
magic_trial slots 2 --expected 1 --actor wizard
python3 - "$TRIAL/live" <<'PY'
from pathlib import Path
import shutil, sys

home = Path(sys.argv[1])
shutil.copyfile(home / "templates/task-sqlite.md", home / "tasks/T-001.md")
PY
magic_trial add tasks/T-001.md --actor mage
printf '\n4. Test the Enter key after a mouse click.\n' >> "$TRIAL/live/tasks/T-001.md"
magic_trial amend T-001@1 --actor mage
```

`T-001@2` requires the amended revision 2. After Wizard selection, the Mage stages the task and can **Summon** a Wren. Record delivery in PLAN.md. Before starting, verify working r4, worker label, claim and an empty `changed` list.

```bash
magic_trial stage T-001@2 --actor mage
PICKUP=$(magic_trial claim T-001@3 --actor worker-1)
CLAIM=$(printf '%s' "$PICKUP" | python3 -c 'import json, sys; print(json.load(sys.stdin)["claim"])')
magic_trial status T-001
```

After a Milestone, simulate a chat closing. Before `handoff` the recorder confirms it stopped and reconciles pending changes. Handoff advances the revision and preserves the claim and slot. The Mage verifies the final evidence for the Wizard's decision.

```bash
magic_trial milestone T-001@4 "$CLAIM" "Keypad tested" "Check Enter" --actor worker-1
magic_trial handoff T-001@5 "$CLAIM" worker-2 --actor mage
magic_trial milestone T-001@6 "$CLAIM" "Enter passed" "Verify" --actor worker-2
magic_trial review T-001@7 "$CLAIM" "report/build-17" --actor mage
magic_trial accept T-001@8 "report/build-17" --actor wizard
magic_trial events T-001
magic_trial export --write
magic_trial export --check
```

Expect **done at r9**. Use `status --open` for planned, staged, working and review tasks. It filters both `tasks` and `changed`. Use full `status` for recovery or `status ID` for one task. Plain `export` prints Markdown. `--write` updates a generated STATUS.md without editing Orders. Titles and paths are visible. Worker labels, claims, notes and evidence stay in the store. A matching export can still flag **check source** for changed Orders.

## When the plan changes

Keep the ID and relative path stable. Register prerequisites first. Use `Needs — none` or a list such as `Needs — T-001, T-002`. For parallel work, stage all selected revisions together. Staged and working tasks occupy slots, even while waiting. The Wizard can change capacity using `slots N --expected OLD --actor wizard` down to the occupied count, with a minimum of one. Reconcile MAGIC.md afterward.

| Situation | Action in place of the next step above |
| --- | --- |
| Planned | Edit the Orders and have the recorder `amend` the last saved revision. Recheck scope before staging. |
| Planned, staged or working | To replace r7, use `supersede T-001@7 "New scope" tasks/T-001-v2.md --actor wizard`. |
| Formal review | Instead of accepting r8, use `revise T-001@8 "report/build-17" "Add coverage" tasks/T-001-v2.md --actor wizard`. |
| Work no longer needed | `cancel T-001@7 "No longer needed" --actor wizard` closes the task. Dependents stay blocked until replanned. |

For replacements, pause affected Wrens first. Prepare the successor Orders with the same objective, a reason, previous evidence and revised checks. Dependencies may change. The board rejects cycles, including successors depending on downstream tasks. Closure and successor registration commit together. The new task starts planned at r1. Dependents follow the chain to acceptance. Have the Mage revisit shared assumptions, including tasks outside that chain. A Cabal can advise.

For an optional private audit copy, `python3 -m magic export --events` prints one JSON object per event in project order. This includes claims, labels, notes and evidence references. Keep it out of public releases. The event stream omits settings and Orders metadata. Use the database backup for recovery.

## Restore on a new host

Pause updates. Git and exported Markdown alone cannot recover live state. Back up settings, Orders references and events to a new file outside the project. Use an existing directory. Paths for `backup` and `restore` resolve from the shell. Restore matching Markdown files and artifacts separately to a fresh home with **no existing board**.

```bash
magic_trial backup "$TRIAL/board.sqlite3"
python3 - "$TRIAL" <<'PY'
from pathlib import Path
import shutil, sys

root = Path(sys.argv[1])
shutil.copytree(root / "live", root / "restored",
                ignore=shutil.ignore_patterns(".magic", "STATUS.md"))
PY
python3 -m magic --home "$TRIAL/restored" restore "$TRIAL/board.sqlite3"
python3 -m magic --home "$TRIAL/restored" events T-001
```

In this exercise, expect an empty `changed` list. For a real restore, compare it with the source board along with settings, claims, revisions and history. It includes missing or edited Orders even for closed tasks. Investigate any new differences and restore matching Orders, including line endings, before resuming affected work. Resume on only one host. Keep backups private. Discard the practice directory after verification.

## Operational limits

- **Labels** identify roles on a trusted host. They provide no login or access control. A solo operator can share a Wizard and recorder label. Claims need a separate Wren label. The recorder verifies permissions and decisions.
- **Recovery** starts with `status` and `events ID`. Run these on the recorder host with write access to the live database and its directory. After a crash SQLite may need to roll back an interrupted transaction before the first read or backup. Leave the journal in place. Read commands cannot change task records.
- **Uncertain saves.** After a conflict, busy writer or uncertain save, wait for pending writes and read back. Stop if unresolved. Never repeat external work to repair the record. Preserve a damaged board and restore to a fresh home.
- **CLI** exits 1 for a missing or stale `export --check` and 2 for invalid actions or storage errors. Put `--home PATH` before the command. To run from elsewhere, optionally install the package from the kit with `python3 -m pip install .` in a virtual environment. Then run `python3 -m magic --home /path/to/project status`. Project templates remain in the kit.
- **Python** callers can use `from magic import Board` and `Board("/path/to/project").status()`. [Board](magic/board.py) raises `ValueError` for workflow conflicts, including a busy board during normal actions. Filesystem errors can raise `OSError`, database errors `sqlite3.Error` and out-of-range integer inputs `OverflowError`.

Tested with Python 3.12.16 and SQLite 3.55.0. Run `python3 -B -m unittest discover -s tests` from the kit.
