"""Propose a pickup or verify a saved working header. Never write, push or start work.

Usage: python3 tools/claim.py example/T-004.md 2 --worker writer
The recorder must save conditionally and confirm the shared record before work.
"""

import argparse
from pathlib import Path
from uuid import uuid4

if __package__:
    from .records import CLAIM, FIELDS, check_worker, header, working
else:
    from records import CLAIM, FIELDS, check_worker, header, working


def propose(task, text, revision, claim, worker):
    """Build a working header for one staged revision. Preserve the task body."""
    title, fields, end = header(task, text)
    if fields["State"] != "staged" or fields["Revision"] != str(revision):
        raise ValueError("Expected the indicated staged revision. Check the shared task.")
    if not CLAIM.fullmatch(claim):
        raise ValueError("Use C- followed by 4 to 32 uppercase letters or digits.")
    check_worker(worker)
    fields.update(Worker=worker, State="working", Revision=str(revision + 1), Claim=claim,
                  Update="started", Next="Wren to run the assigned checks")
    rows = "".join(f"- {key} — {fields[key]}\n" for key in FIELDS if key in fields)
    return f"# {task} · {title}\n\n{rows}" + text[end:]


def main():
    """Return the proposed Markdown on stdout, or fail without printing a proposal."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("revision", type=int)
    parser.add_argument("--worker", required=True, help="Your assigned session label")
    parser.add_argument("--verify", metavar="CLAIM", help="Check saved working revision and holder instead of proposing")
    args = parser.parse_args()
    path = args.path
    if path.is_symlink() or path.suffix != ".md" or not path.is_file():
        parser.error("Use a regular Markdown task file.")
    try:
        text = path.read_text(encoding="utf-8")
        if args.verify is not None:
            if not working(path.stem, text, args.revision, args.verify, args.worker):
                raise ValueError("Stop. Working state, revision, claim or worker differs. Ask the recorder.")
            print("Working header matches this file. Confirm the shared revision before work.")
        else:
            print(propose(path.stem, text, args.revision, "C-" + uuid4().hex[:12].upper(),
                          args.worker), end="")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
