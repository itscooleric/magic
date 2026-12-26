"""Immutable Python values for Magic. Task instructions remain in the project."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from .orders import orders


@dataclass(frozen=True)
class Orders:
    """Pin a Markdown assignment by relative path and exact content."""

    id: str
    title: str
    objective: str
    path: str
    digest: str
    needs: tuple[str, ...]
    previous: str | None = None

    @classmethod
    def read(cls, root: Path, path: str, previous=None):
        """Read a set of Orders without live state. Resolve only files inside this project."""
        file = root / path
        relative = file.resolve(strict=True).relative_to(root).as_posix()
        if file.is_symlink() or relative != Path(path).as_posix() or file.suffix != ".md":
            raise ValueError("Use a project-relative Markdown path without aliases.")
        task = file.stem
        raw = file.read_bytes()
        title, objective, needs, _ = orders(task, raw.decode("utf-8"))
        return cls(task, title, objective, relative, sha256(raw).hexdigest(), needs, previous)

    def matches(self, root):
        """Verify the current file against the recorded Orders."""
        try:
            return self == Orders.read(root, self.path, self.previous)
        except (OSError, ValueError):
            return False


@dataclass(frozen=True)
class Event:
    """One saved revision. seq orders events across the project."""

    task: str
    revision: int
    state: str
    actor: str
    worker: str | None
    claim: str | None
    note: str
    next_step: str
    evidence: str | None
    at: str
    seq: int


@dataclass(frozen=True)
class Task:
    """Current logical task object. Read again before acting on this snapshot."""

    packet: Orders
    latest: Event


@dataclass(frozen=True)
class Settings:
    """Local project limits and trusted actor labels."""

    owner: str
    recorder: str
    slots: int
