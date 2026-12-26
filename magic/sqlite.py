"""One local file per project. Use Board for lifecycle rules and authorization checks."""

from contextlib import closing, contextmanager
import json
import os
from tempfile import TemporaryDirectory
from pathlib import Path
import sqlite3

from .model import Event, Orders, Settings, Task

SCHEMA = """
CREATE TABLE settings (
    singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
    owner TEXT NOT NULL, recorder TEXT NOT NULL, slots INTEGER NOT NULL CHECK(slots > 0)
);
CREATE TABLE packets (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, objective TEXT NOT NULL,
    path TEXT UNIQUE NOT NULL, digest TEXT NOT NULL, needs TEXT NOT NULL,
    previous TEXT UNIQUE REFERENCES packets(id)
);
CREATE TABLE events (
    task TEXT NOT NULL REFERENCES packets(id), revision INTEGER NOT NULL,
    state TEXT NOT NULL, actor TEXT NOT NULL, worker TEXT, claim TEXT,
    note TEXT NOT NULL, next_step TEXT NOT NULL, evidence TEXT,
    at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    seq INTEGER PRIMARY KEY, UNIQUE(task, revision)
);
"""


class Session:
    """Storage operations used inside one transaction. No workflow logic."""

    def __init__(self, db):
        self.db = db
        self.settings = Settings(*db.execute("SELECT owner, recorder, slots FROM settings").fetchone())

    def tasks(self):
        """Read the most recent event per packet in one snapshot."""
        rows = self.db.execute("""
            SELECT p.*, e.* FROM packets p JOIN events e ON e.task = p.id
            WHERE e.revision = (SELECT max(revision) FROM events WHERE task = p.id)
            ORDER BY p.id
        """)
        result = {}
        for row in rows:
            packet = Orders(*row[:5], tuple(json.loads(row[5])), row[6])
            result[packet.id] = Task(packet, Event(*row[7:]))
        return result

    def history(self, task):
        """Read the complete project or a single task's history."""
        if task is None:
            return [Event(*row) for row in self.db.execute("SELECT * FROM events ORDER BY seq")]
        rows = self.db.execute("SELECT * FROM events WHERE task = ? ORDER BY revision", (task,))
        events = [Event(*row) for row in rows]
        if not events:
            raise ValueError(f"Unknown task {task}.")
        return events

    def insert(self, packet):
        """Create a reference once. The first event belongs in the same transaction."""
        p = packet
        self.db.execute("INSERT INTO packets VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (p.id, p.title, p.objective, p.path, p.digest, json.dumps(p.needs), p.previous))

    def amend(self, p):
        """Update the registered draft in the same transaction as its revision."""
        self.db.execute("UPDATE packets SET title=?, objective=?, digest=?, needs=? WHERE id=?",
                        (p.title, p.objective, p.digest, json.dumps(p.needs), p.id))

    def slots(self, count):
        """Update project capacity inside the same reservation as the occupancy check."""
        self.db.execute("UPDATE settings SET slots=? WHERE singleton=1", (count,))
        return Settings(self.settings.owner, self.settings.recorder, count)

    def append(self, task, revision, state, actor, worker, claim, note, next_step, evidence):
        """Return the saved revision, including its timestamp and global sequence."""
        cursor = self.db.execute("""
            INSERT INTO events (task, revision, state, actor, worker, claim, note, next_step, evidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (task, revision, state, actor, worker, claim, note, next_step, evidence))
        return Event(*self.db.execute("SELECT * FROM events WHERE seq = ?", (cursor.lastrowid,)).fetchone())


class SQLite:
    """Use a new connection per action. Never create an empty DB on a read."""

    def __init__(self, root):
        self.path = Path(root).resolve() / ".magic" / "queue.sqlite3"

    @contextmanager
    def _connect(self, source, *, write=False):
        """Let SQLite roll back an interrupted write before the first live read."""
        # Neither mode creates a file. Restore inputs stay strictly read-only.
        mode = "rw" if source == self.path else "ro"
        with closing(sqlite3.connect(source.as_uri() + "?mode=" + mode, uri=True)) as db:
            if not write:
                db.execute("PRAGMA query_only = ON")
            yield db

    @contextmanager
    def _publish(self, target):
        """Publish a finished file in one step, even if another initializer raced us."""
        if target.is_symlink() or target.exists():
            raise FileExistsError(f"{target} already exists. Choose a fresh destination.")
        if target == self.path:
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            try:
                with (target.parent / ".gitignore").open("x", encoding="utf-8") as ignore:
                    ignore.write("*\n")
            except FileExistsError:
                pass
        with TemporaryDirectory(dir=target.parent) as temp:
            draft = Path(temp) / "board.sqlite3"
            draft.touch(mode=0o600, exist_ok=False)
            with closing(sqlite3.connect(draft)) as db:
                yield db
                if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                    raise ValueError("Database did not pass integrity check.")
                if db.execute("PRAGMA foreign_key_check").fetchone():
                    raise ValueError("Inconsistent board references.")
                if db.execute("SELECT count(*) FROM settings WHERE singleton=1").fetchone() != (1,):
                    raise ValueError("Missing board settings.")
                check = Session(db)
                if len(check.tasks()) != db.execute("SELECT count(*) FROM packets").fetchone()[0]:
                    raise ValueError("Missing task history.")
            # A hard link never replaces an existing file, unlike rename on POSIX.
            os.link(draft, target)

    def initialize(self, settings):
        """Never expose a partial board if creation fails."""
        with self._publish(self.path) as db, db:
            db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
            db.execute("INSERT INTO settings VALUES (1, ?, ?, ?)",
                       (settings.owner, settings.recorder, settings.slots))

    def _copy(self, source, target):
        """Use the SQLite backup API, then check and publish to an unused path."""
        if not source.is_file():
            raise ValueError("Source database missing.")
        with self._connect(source) as src:
            with self._publish(target) as dest:
                src.backup(dest)
        return str(target)

    def backup(self, path):
        """Back up settings, Orders references and complete history."""
        return self._copy(self.path, Path(path).absolute())

    def restore(self, path):
        """Restore a trusted backup into an unused home and report changed Orders."""
        return self._copy(Path(path).absolute(), self.path)

    @contextmanager
    def transaction(self, *, write=False):
        """Reserve the writer before reading state or checking capacity."""
        if not self.path.is_file():
            raise ValueError("Board missing. Verify the project home before running init.")
        if self.path.stat().st_size == 0:
            raise ValueError("Empty board file. Preserve it and restore into a fresh home.")
        try:
            with self._connect(self.path, write=write) as db, db:
                db.execute("PRAGMA foreign_keys = ON")
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield Session(db)
        except sqlite3.OperationalError as error:
            if "locked" in str(error).lower() or "busy" in str(error).lower():
                raise ValueError("Board busy. Read status after the writer finishes before retrying.") from error
            raise
