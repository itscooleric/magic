"""Validate Git task headers. See tools/claim.py and magic/orders.py."""

from pathlib import Path
import re
import sys

if not __package__:  # Support python3 tools/claim.py from any directory.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from magic.orders import CLAIM, OPEN, ORDER, STATIC, TASK_ID, cell, dependencies, metadata, orders

WORKER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
LIVE = ("State", "Revision", "Claim", "Worker", "Update", "Next")
FIELDS = STATIC + LIVE


class OrdersOnly(ValueError):
    """A SQLite assignment contains no live Git state."""


def header(task, text):
    """Read current Git state, including older 0.2 headers with no Needs field."""
    title, fields, end = metadata(task, text)
    if tuple(fields) == STATIC:
        orders(task, text)
        raise OrdersOnly("These Orders use SQLite. Run python3 -m magic export on the recorder host.")
    if "Claim" not in fields:
        raise ValueError("Include '- Claim — unclaimed' before work. Keep the confirmed Claim through closure.")
    required = set(FIELDS) - {"Needs", "Worker"}
    if not required <= fields.keys() <= set(FIELDS):
        raise ValueError("Missing or unexpected field in Git task header.")
    if "Needs" in fields:
        dependencies(task, fields["Needs"])
    state, claim = fields["State"], fields["Claim"]
    if state not in ORDER[1:] or not re.fullmatch(r"[1-9][0-9]*", fields["Revision"]):
        raise ValueError("Unknown state or invalid revision.")
    if state in {"planned", "staged"} and claim != "unclaimed":
        raise ValueError(f"Use '- Claim — unclaimed' while {state}.")
    if state in {"working", "review", "done", "changes requested"} and claim == "unclaimed":
        raise ValueError(f"State '{state}' requires the confirmed Claim.")
    if claim != "unclaimed" and not CLAIM.fullmatch(claim):
        raise ValueError("Use C- followed by 4 to 32 uppercase letters or digits for a claim.")
    # Legacy headers can be read, but a live Wren must have a verified label.
    worker = fields.get("Worker")
    if state == "working" and worker is None:
        raise ValueError("Ask the recorder to confirm and add the current Worker before resuming.")
    if worker is not None:
        if claim == "unclaimed" and worker != "none":
            raise ValueError("Use '- Worker — none' until claimed.")
        if claim != "unclaimed":
            check_worker(worker)
    return title, fields, end


def check_worker(worker):
    """Require an unambiguous session label, independent of the current update."""
    if not WORKER.fullmatch(worker) or worker.lower() == "none":
        raise ValueError("Use a Worker label like wren-1. Start with a letter or digit. "
                         "Use up to 64 ASCII letters, digits, dots, dashes or underscores.")


def as_orders(task, text):
    """Extract only the assignment and checks, leaving Git state and decisions behind."""
    title, fields, end = header(task, text)
    if "Needs" not in fields:
        raise ValueError("Add an explicit Needs field before extracting 0.2 Orders.")
    body = text[end:].split("## Evidence and decision", 1)[0].strip()
    result = (f"# {task} · {title}\n\n- Objective — {fields['Objective']}\n"
              f"- Needs — {fields['Needs']}\n\n{body}\n")
    orders(task, result)
    return result


def working(task, text, revision, claim, worker):
    """Check a pickup or return against the current task snapshot."""
    _, fields, _ = header(task, text)
    return (fields["State"] == "working" and fields["Revision"] == str(revision)
            and fields["Claim"] == claim and fields.get("Worker") == worker)
