"""Magic SQLite recorder. Run python3 -m magic --help from the kit root."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3

from .board import Board
from .markdown import export
from .orders import TASK_ID


def reference(value):
    """Parse an explicit expected revision, for example T-004@2."""
    task, _, rev = value.partition("@")
    if not TASK_ID.fullmatch(task) or not rev.isdecimal() or int(rev) < 1:
        raise argparse.ArgumentTypeError("Expected a reference such as T-004@2.")
    return task, int(rev)


def main():
    """Use the same public Board actions as a Python caller."""
    parser = argparse.ArgumentParser(prog="python3 -m magic", description=__doc__)
    parser.add_argument("--home", type=Path, default=Path("."), help="Project root (default cwd)")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help=Board.init.__doc__)
    init.add_argument("--owner", required=True)
    init.add_argument("--recorder", required=True)
    init.add_argument("--slots", type=int, default=1)
    for name in ("backup", "restore"):
        commands.add_parser(name, help=getattr(Board, name).__doc__).add_argument("path", type=Path)
    slots = commands.add_parser("slots", help=Board.slots.__doc__)
    slots.add_argument("count", type=int)
    slots.add_argument("--actor", required=True)
    slots.add_argument("--expected", type=int, help="Require this current capacity")
    status = commands.add_parser("status", help=Board.status.__doc__).add_mutually_exclusive_group()
    status.add_argument("task", nargs="?")
    status.add_argument("--open", dest="open_only", action="store_true",
                        help="Show only planned, staged, working and review tasks")
    events = commands.add_parser("events", help="Show one task's history. Use export --events for all tasks.")
    events.add_argument("task")
    output = commands.add_parser("export", help=export.__doc__).add_mutually_exclusive_group()
    output.add_argument("--write", action="store_true")
    output.add_argument("--check", action="store_true")
    output.add_argument("--events", action="store_true", help="Print private event history as JSONL")
    for name, fields in {
        "amend": [], "supersede": ["reason", "path"], "handoff": ["claim", "new_worker"],
        "milestone": ["claim", "note", "next_step"],
        "add": ["path"], "stage": [], "claim": [],
        "review": ["claim", "evidence"], "accept": ["evidence"],
        "revise": ["evidence", "reason", "path"], "cancel": ["reason"],
    }.items():
        command = commands.add_parser(name, help=getattr(Board, name).__doc__)
        command.add_argument("--actor", required=True, help="Trusted local actor label")
        if name == "stage":
            command.add_argument("batch", type=reference, nargs="+", metavar="ID@REV")
        elif name != "add":
            command.add_argument("ref", type=reference, metavar="ID@REV")
        for field in fields:
            command.add_argument(field)
        if name == "milestone":
            command.add_argument("--evidence")

    args = vars(parser.parse_args())
    try:
        board = Board(args.pop("home"))
        name = args.pop("command")
        if name == "export":
            if args.pop("events"):
                for event in board.events():
                    print(json.dumps(event, default=asdict, ensure_ascii=False))
                return
            result = export(board, **args)
            if result is False:
                parser.exit(1, "STATUS.md missing or stale.\n")
            print("STATUS.md matches the store.\n" if result is True else result, end="")
            return
        if "batch" in args:
            batch = args.pop("batch")
            args["selected"] = dict(batch)
            if len(batch) != len(args["selected"]):
                raise ValueError("Duplicate task in batch.")
        if "ref" in args:
            args["task"], args["revision"] = args.pop("ref")
        print(json.dumps(getattr(board, name)(**args), default=asdict, ensure_ascii=False, indent=2))
    except (OSError, OverflowError, ValueError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
