"""Optional Python recorder. Usage: from magic import Board, then Board(".").status()."""

from .model import Event, Orders, Settings, Task

__all__ = ["Board", "Event", "Orders", "Settings", "Task", "SQLite"]


def __getattr__(name):
    """Keep Markdown tools usable without the optional sqlite3 module."""
    if name == "Board":
        from .board import Board
        return Board
    if name == "SQLite":
        from .sqlite import SQLite
        return SQLite
    raise AttributeError(name)
