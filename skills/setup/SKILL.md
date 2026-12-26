---
name: setup
description: Initialize a Magic project or revisit settings at the Wizard's request.
---

# Set up a project

1. Verify the intended records repository, branch and store. Keep the upstream kit and examples unchanged.
2. Show the settings in SETUP.md together with existing MAGIC.md choices. Ask once for missing home, Wizard, recorder, allowed targets and overrides. Follow the [session check](../../SETUP.md#check-the-session).
3. Follow the current kit's SETUP.md in the approved location. On upgrade, review every reported difference. Preserve local edits and project decisions. Record the brief and first objective if supplied. For Git, validate saved headers from the kit root with `python3 tools/dashboard.py /path/to/home/tasks --open`. Resolve reported errors before dispatch.
4. For SQLite, verify the recorder host and existing settings before initialization. Check capacity with `status`. Use the Wizard's `slots` decision when changing that limit. Keep MAGIC.md aligned.
5. Verify saved files and report remaining decisions. If unable to save, return proposed changes as **UNSAVED**. Stop before summoning anyone.
