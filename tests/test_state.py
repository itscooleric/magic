"""Integration checks against actual SQLite files. Run python3 -m unittest discover -s tests."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from lab.sqlite_demo import rehearse
from magic import Board
from magic.markdown import export
from tools.records import CLAIM

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = (ROOT / "templates/task-sqlite.md").read_text(encoding="utf-8")


class BoardTests(unittest.TestCase):
    """One trusted project with independent connections for every action."""

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.board = Board(self.home)

    def packet(self, task, needs="none"):
        name = task + ".md"
        text = TEMPLATE.replace("T-001", task).replace("Needs — none", "Needs — " + needs)
        (self.home / name).write_text(text, encoding="utf-8")
        return name

    def start(self, slots=1):
        self.board.init("owner", "mage", slots)
        self.board.add(self.packet("T-001"), actor="mage")

    def working(self, task="T-001"):
        self.board.stage({task: 1}, actor="mage")
        return self.board.claim(task, 2, actor="worker")

    def reviewed(self, task="T-001"):
        pickup = self.working(task)
        return self.board.review(task, 3, pickup.claim, "build-5", actor="mage")

    def race(self, action, contenders):
        """Start two separate clients at a barrier. Only one may succeed."""
        gate = Barrier(2, timeout=10)

        def attempt(item):
            client = Board(self.home)
            gate.wait()
            try:
                return action(client, item)
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, contenders))
        winners = [result for result in results if result is not None]
        self.assertEqual(len(winners), 1)
        return winners[0]

    def test_two_workers_one_claim_survives_restart(self):
        self.start()
        self.board.stage({"T-001": 1}, actor="mage")
        winner = self.race(lambda b, name: b.claim("T-001", 2, actor=name), ["one", "two"])
        self.assertRegex(winner.claim, CLAIM)
        fresh = Board(self.home)
        self.assertEqual(fresh.status()["tasks"]["T-001"].latest, winner)
        self.assertEqual([e.revision for e in fresh.events("T-001")], [1, 2, 3])

    def test_two_batches_one_free_slot(self):
        self.start()
        self.board.add(self.packet("T-002"), actor="mage")
        self.race(lambda b, key: b.stage({key: 1}, actor="mage"), ["T-001", "T-002"])
        states = [t.latest.state for t in self.board.status()["tasks"].values()]
        self.assertCountEqual(states, ["planned", "staged"])

    def test_atomic_stage_and_capacity(self):
        self.start(slots=2)
        self.board.add(self.packet("T-002", "T-001"), actor="mage")
        with self.assertRaisesRegex(ValueError, "needs acceptance"):
            self.board.stage({"T-001": 1, "T-002": 1}, actor="mage")
        self.assertEqual(len(self.board.events("T-001")), 1)
        self.working()
        with self.assertRaisesRegex(ValueError, "slots"):
            self.board.stage({"T-002": 1, "T-003": 1}, actor="mage")

    def test_stale_claim_role_revision_and_evidence(self):
        self.start()
        with self.assertRaises(ValueError):
            self.board.claim("T-001", 1, actor="worker")
        with self.assertRaises(ValueError):
            self.board.stage({"T-001": 1}, actor="worker")
        pickup = self.working()
        for worker, rev, claim in [("other", 3, pickup.claim), ("worker", 2, pickup.claim),
                                   ("worker", 3, "C-OTHER")]:
            with self.assertRaises(ValueError):
                self.board.milestone("T-001", rev, claim, "wait", "ask", actor=worker)
        note = self.board.milestone("T-001", 3, pickup.claim, "Known wait", "Ask owner",
                                     actor="worker", evidence="build-4")
        self.assertEqual((note.state, note.revision), ("working", 4))
        with self.assertRaises(ValueError):
            self.board.accept("T-001", 4, "build-4", actor="owner")
        for actor, claim, ref in [("worker", note.claim, "ok"), ("mage", "C-OTHER", "ok"),
                                  ("mage", note.claim, " ")]:
            with self.assertRaises(ValueError):
                self.board.review("T-001", 4, claim, ref, actor=actor)
        self.board.review("T-001", 4, note.claim, "build-5", actor="mage")
        for actor, ref in [("worker", "build-5"), ("owner", "build-4")]:
            with self.assertRaises(ValueError):
                self.board.accept("T-001", 5, ref, actor=actor)
        self.board.accept("T-001", 5, "build-5", actor="owner")
        with self.assertRaises(ValueError):
            self.board.cancel("T-001", 6, "reopen", actor="owner")
        self.assertEqual(self.board.events("T-001")[-1].state, "done")

    def test_changes_require_accepted_successor(self):
        self.start()
        self.board.add(self.packet("T-002", "T-001"), actor="mage")
        previous = "T-001"
        for successor in ("T-001-v2", "T-001-v3"):
            self.reviewed(previous)
            closed, new = self.board.revise(previous, 4, "build-5", "Update checks",
                                            self.packet(successor), actor="owner")
            self.assertEqual((closed.state, closed.next_step), ("changes requested", successor))
            self.assertEqual((new.revision, new.claim, new.state), (1, None, "planned"))
            self.assertEqual(self.board.status(successor)["tasks"][successor].packet.previous,
                             previous)
            with self.assertRaises(ValueError):
                self.board.stage({"T-002": 1}, actor="mage")
            previous = successor
        self.reviewed(previous)
        self.board.accept(previous, 4, "build-5", actor="owner")
        self.assertEqual(self.board.stage({"T-002": 1}, actor="mage")[0].state, "staged")

    def test_failed_successor_rolls_back_decision_and_packet(self):
        self.start()
        self.reviewed()
        with closing(sqlite3.connect(self.board.store.path)) as db:
            db.execute("""CREATE TRIGGER fail BEFORE INSERT ON events WHEN NEW.task='T-001-v2'
                          BEGIN SELECT RAISE(ABORT, 'injected failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "injected failure"):
            self.board.revise("T-001", 4, "build-5", "New checks",
                              self.packet("T-001-v2"), actor="owner")
        self.assertEqual(self.board.events("T-001")[-1].state, "review")
        with closing(sqlite3.connect(self.board.store.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM packets").fetchone()[0], 1)

    def test_drift_and_cancellation(self):
        self.start()
        pickup = self.working()
        path = self.home / "T-001.md"
        path.write_text(TEMPLATE + "Changed\n")
        self.assertEqual(self.board.status()["changed"], ["T-001"])
        self.assertIn("check source", export(self.board))
        with self.assertRaises(ValueError):
            self.board.review("T-001", 3, pickup.claim, "build-5", actor="mage")
        path.unlink()
        with self.assertRaises(ValueError):
            self.board.cancel("T-001", 3, " ", actor="owner")
        self.board.cancel("T-001", 3, "Source removed", actor="owner")
        with self.assertRaises(ValueError):
            self.board.claim("T-001", 4, actor="another")

    def test_invalid_packet_dependencies_paths_and_headers(self):
        self.start()
        with TemporaryDirectory() as outside:
            external = Path(outside) / "T-002.md"
            external.write_text(TEMPLATE.replace("T-001", "T-002"))
            (self.home / "T-002.md").symlink_to(external)
            for path in [str(external), "T-002.md", self.packet("T-003", "T-999"),
                         self.packet("T-004", "T-001, T-001"), self.packet("T-005-v2")]:
                with self.assertRaises(ValueError):
                    self.board.add(path, actor="mage")
        name = self.packet("T-006")
        (self.home / name).write_text((ROOT / "example/T-001.md").read_text().replace("T-001", "T-006"))
        with self.assertRaises(ValueError):
            self.board.add(name, actor="mage")
        self.assertEqual(list(self.board.status()["tasks"]), ["T-001"])

    def test_read_never_creates_database_and_reinit_preserves_data(self):
        with self.assertRaises(ValueError):
            self.board.status()
        self.assertFalse(self.board.store.path.exists())
        self.start()
        with self.assertRaises(FileExistsError):
            self.board.init("other", "other")
        self.assertEqual(self.board.status()["settings"].owner, "owner")
        self.assertEqual(len(self.board.events("T-001")), 1)

    def test_first_read_recovers_an_interrupted_write(self):
        """Force dirty pages to disk and exit without closing the child connection."""
        self.start()
        expected = self.board.status()
        export(self.board, write=True)
        crash = """
import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute("PRAGMA journal_mode=DELETE")
db.execute("PRAGMA cache_size=5")
db.execute("PRAGMA cache_spill=ON")
db.execute("BEGIN IMMEDIATE")
db.execute("UPDATE settings SET slots=999")
db.execute("UPDATE events SET note=zeroblob(1048576)")
os._exit(0)
"""
        path = self.board.store.path
        backup = self.home / "copy.sqlite3"
        for args in [("status",), ("events", "T-001"), ("export", "--check"), ("backup", backup)]:
            with self.subTest(command=args[0]):
                subprocess.run([sys.executable, "-c", crash, path], check=True)
                # A truly read-only connection cannot roll back this hot journal.
                with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
                    with self.assertRaises(sqlite3.OperationalError):
                        db.execute("SELECT * FROM settings").fetchone()
                subprocess.check_output([sys.executable, "-B", "-m", "magic", "--home",
                                         self.home, *args], cwd=ROOT)
                self.assertEqual(self.board.status(), expected)
        with closing(sqlite3.connect(backup)) as db:
            self.assertEqual(db.execute("SELECT slots FROM settings").fetchone(), (1,))

    def test_read_transaction_blocks_application_writes(self):
        self.start()
        with self.board.store.transaction() as tx:
            with self.assertRaises(sqlite3.OperationalError):
                tx.slots(9)
        self.assertEqual(self.board.status()["settings"].slots, 1)

    def test_safe_deterministic_projection(self):
        self.start()
        target = self.home / "STATUS.md"
        self.assertFalse(export(self.board, check=True))
        self.assertFalse(target.exists())
        export(self.board, write=True)
        before = target.read_bytes()
        pickup = self.working()
        self.board.milestone("T-001", 3, pickup.claim, "private", "secret", actor="worker",
                              evidence="sensitive-report")
        self.assertFalse(export(self.board, check=True))
        self.assertEqual(target.read_bytes(), before)
        export(self.board, write=True)
        self.assertEqual(export(self.board), target.read_text())
        self.assertTrue(export(self.board, check=True))
        for hidden in [pickup.claim, "worker", "private", "secret", "sensitive-report", "keyboard"]:
            self.assertNotIn(hidden, target.read_text())
        self.assertEqual((self.home / "T-001.md").read_text(), TEMPLATE)
        target.write_text("My own notes")
        with self.assertRaises(ValueError):
            export(self.board, write=True)
        self.assertEqual(target.read_text(), "My own notes")
        target.unlink()
        target.symlink_to(self.home / "T-001.md")
        with self.assertRaises(ValueError):
            export(self.board, write=True)

    def test_calculator_teaching_milestone(self):
        board = rehearse(self.home)
        states = [(t.latest.state, t.latest.revision) for t in board.status()["tasks"].values()]
        self.assertEqual(states, [("done", 5), ("done", 5), ("working", 3), ("staged", 2)])
        self.assertIn("event 15", export(board))
        self.assertEqual([e.seq for e in board.events()], list(range(1, 16)))
        self.assertIn("](example/T-004.md)", export(board))

    def test_open_status_preserves_full_history_and_scopes_changed(self):
        board = rehearse(self.home)
        (self.home / "example/T-001.md").unlink()
        (self.home / "example/T-004.md").unlink()
        before = board.events()
        partial = board.status(open_only=True)
        self.assertEqual(set(partial["tasks"]), {"T-003", "T-004"})
        self.assertEqual(partial["changed"], ["T-004"])
        self.assertEqual(board.status()["changed"], ["T-001", "T-004"])
        self.assertEqual(board.events(), before)
        with self.assertRaises(ValueError):
            board.status("T-003", open_only=True)

    def test_real_cli_fresh_processes(self):
        def cli(*args, code=0):
            process = subprocess.run([sys.executable, "-B", "-m", "magic", "--home", str(self.home),
                                      *args], cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(process.returncode, code, process.stderr)
            return process.stdout

        cli("init", "--owner", "owner", "--recorder", "mage")
        cli("add", self.packet("T-001"), "--actor", "mage")
        self.assertIn("T-001", json.loads(cli("status", "--open"))["tasks"])
        cli("status", "--open", "T-001", code=2)
        cli("stage", "T-001@1", "T-001@1", "--actor", "mage", code=2)
        cli("stage", "T-001@1", "--actor", "mage")
        claim = json.loads(cli("claim", "T-001@2", "--actor", "one"))["claim"]
        cli("claim", "T-001@2", "--actor", "two", code=2)
        cli("milestone", "T-001@3", claim, "Ready", "Review", "--actor", "one")
        cli("review", "T-001@4", claim, "result-1", "--actor", "mage")
        self.assertIn("T-001", json.loads(cli("status", "--open"))["tasks"])
        cli("accept", "T-001@5", "result-1", "--actor", "owner")
        self.assertEqual(json.loads(cli("status", "--open"))["tasks"], {})
        self.assertEqual(json.loads(cli("events", "T-001"))[-1]["state"], "done")
        cli("export", "--check", code=1)
        cli("export", "--write")
        cli("export", "--check")
        self.assertEqual(json.loads(cli("status"))["changed"], [])
        log = [json.loads(line) for line in cli("export", "--events").splitlines()]
        self.assertEqual(log, json.loads(cli("events", "T-001")))

    def test_backup_restore_all_events_without_overwrite(self):
        board = rehearse(self.home)
        with TemporaryDirectory() as other:
            dest = Path(other)
            backup = dest / "copy.sqlite3"
            board.backup(backup)
            if os.name == "posix":
                for path in (backup, board.store.path):
                    self.assertEqual(path.stat().st_mode & 0o077, 0)
            with self.assertRaises(FileExistsError):
                board.backup(backup)
            import shutil
            shutil.copytree(self.home / "example", dest / "example")
            restored = Board(dest)
            self.assertEqual(restored.restore(backup), board.status())
            for task in board.status()["tasks"]:
                self.assertEqual(restored.events(task), board.events(task))
            with self.assertRaises(FileExistsError):
                restored.restore(backup)
            self.assertEqual(restored.status(), board.status())

    def test_failed_init_does_not_leave_empty_board(self):
        from unittest.mock import patch
        with patch("magic.sqlite.SCHEMA", "CREATE TABLE broken("):
            with self.assertRaises(sqlite3.OperationalError):
                self.board.init("owner", "mage")
        self.assertFalse(self.board.store.path.exists())
        self.start()
        self.assertEqual(self.board.status()["settings"].slots, 1)

    def test_invalid_restore_keeps_destination_free(self):
        backup = self.home / "empty.sqlite3"
        backup.touch()
        with self.assertRaises(sqlite3.Error):
            self.board.restore(backup)
        self.assertFalse(self.board.store.path.exists())
        self.start()

    def test_cli_solo_replacement_and_review(self):
        def cli(*args):
            result = subprocess.check_output([sys.executable, "-B", "-m", "magic", "--home",
                                              str(self.home), *args], text=True, cwd=ROOT)
            return json.loads(result)

        cli("init", "--owner", "solo", "--recorder", "solo")
        cli("slots", "2", "--expected", "1", "--actor", "solo")
        cli("add", self.packet("T-001"), "--actor", "solo")
        cli("stage", "T-001@1", "--actor", "solo")
        with self.assertRaises(ValueError):
            self.board.claim("T-001", 2, actor="solo")
        claim = cli("claim", "T-001@2", "--actor", "worker")["claim"]
        cli("milestone", "T-001@3", claim, "Working", "Verify", "--actor", "worker")
        cli("handoff", "T-001@4", claim, "worker2", "--actor", "solo")
        cli("review", "T-001@5", claim, "build", "--actor", "solo")
        cli("revise", "T-001@6", "build", "Need focus", self.packet("T-001-v2"), "--actor", "solo")
        cli("supersede", "T-001-v2@1", "New scope", self.packet("T-001-v3"), "--actor", "solo")
        self.assertEqual(cli("cancel", "T-001-v3@1", "Retire", "--actor", "solo")["state"], "cancelled")
