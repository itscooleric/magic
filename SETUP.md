# Set up Magic

Choose a records repository for the project. It can point to code or data elsewhere. Keep live work out of the upstream kit. Ask a Mage to [set up Magic](skills/setup/SKILL.md) or follow the steps below.

## Magic settings

| Choice | Start with | Alternatives |
| --- | --- | --- |
| Home | Unset | Project repository, shared branch and recorder location |
| Authority | Unset | Wizard, recorder, approved targets and allowed changes |
| Task store | Git | [SQLite](SQLITE.md) on one trusted recorder host |
| Task updates | Recorder | Direct for approved clients with conditional writes |
| Summon | Paste Orders into a fresh chat | Use an available sub-agent when authorized |
| Parallel tasks | 1 | Higher for independent work. Count staged and working tasks. |
| Cabal | 3 seats on request | Any positive count, or 0 to disable voting |
| Peer review | 1 Crow (independent reviewer) on request | Before formal review, on request or off. Choose a count. |
| Review question | Does the evidence satisfy the objective and every check? | Add criteria such as accessibility or data quality. |
| Models | Host default | Set preferences by role or seat. Mark required choices explicitly. |
| Review delivery | Mage arranges it | Wren may delegate one level if supported, or use separate chats. |
| Activity | Milestones only | Flag quiet work after a chosen interval with reliable timestamps. |

## Initialize the copy

1. Run `python3 tools/init.py` from a project copy of Magic. For a separate records repository, run `python3 tools/init.py --home /path/to/project` from the kit. This creates missing project files and copies portable instructions for a separate home. Existing files win. Compare AGENTS.md with [the template](templates/agents-template.md).
2. Fill in **Home** and **Authority**, then edit the middle column of MAGIC.md. Record the brief in PROJECT.md and objectives in PLAN.md. Use the session check below.
3. For Git, confirm a second session can read the shared branch or get verified updates through the recorder. For SQLite, [initialize once](SQLITE.md) on the recorder host. Match the Wizard, recorder and slot count to MAGIC.md. To change capacity, the Wizard updates the store with `slots N`. Verify `status` and reconcile MAGIC.md before staging more tasks.

**Markdown only.** Copy the settings table into MAGIC.md. Copy the [agent](templates/agents-template.md), [project](templates/project.md) and [plan](templates/plan.md) templates into AGENTS.md, PROJECT.md and PLAN.md. Keep the [protocol](PROTOCOL.md), roles, skills and templates accessible. Create `tasks/` and `feedback/` as needed. When chats lack shared tools, the human relays Orders and recorder confirmations.

**Separate home.** The initializer saves Magic's MIT notice as `LICENSE.magic` and leaves your project's license alone. Keep running Git helpers from the kit with paths to the project files. For SQLite, run `python3 -m magic --home /path/to/project status` from the kit. To use that command elsewhere, install `magic-coordination` from this checkout with `python3 -m pip install .` inside your chosen Python environment.

## Check the session

Ask the Mage or Wren before delegating, including after a restart.

> Can you start a separate worker here and receive its result? Check the tools and permissions exposed in this session. Report **available**, **unavailable** or **unknown** with one reason. Do not launch anything to find out.

Use a sub-agent only when available and authorized. Otherwise give the Wizard copyable Orders for a Wren or a read-only [Crow review prompt](skills/review/SKILL.md) for a fresh chat. A self-check never fills a Crow or Cabal seat. If delivery is uncertain, check the record before trying another route.

Read the relevant instructions under `skills/` directly or paste them into the session. [Start with the Mage prompt](CHAT.md) if you have only chat. Check other required tools and model choices the same way.

## Upgrade an existing home

1. From a fresh kit, run `python3 tools/init.py --home /path/to/project`, even for a 0.2 project. This adds missing files without replacing existing ones. Use the new kit's tools when working with older homes.
2. Review every `kept (differs from kit)` file against a fresh home. Differences can be local edits or outdated instructions. Keep project decisions and merge current guidance into AGENTS.md, MAGIC.md, PROTOCOL.md, SETUP.md, SQLITE.md, CHAT.md, roles, skills and templates, including templates/agents-template.md.
3. Update old links to the new `skills/` directory, [chat prompt](CHAT.md) and [Wren](wizards/wren.md). Compare any older copies before retiring them. The initializer leaves them in place. Preserve active Orders, claims and worker identities.
4. For a working Git task missing `Worker`, pause edits. The recorder must verify the holder from the last confirmed handoff and add `- Worker — session-label` at the next revision. If uncertain, reconcile first. Earlier unclaimed files can acquire Worker at pickup. Closed records need no rewrite. Run helpers from the kit root, using the home’s task paths.
