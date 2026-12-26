"""Check the optional dashboard without writing any project tasks.

Run from the repository root with python3 -B -m unittest discover -s tests -v.
"""

from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.dashboard import refresh, render

EXAMPLE = Path(__file__).resolve().parents[1] / "example"


class DashboardTests(unittest.TestCase):
    """A board is a disposable index. A missing or stale one never owns state."""

    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.folder = Path(self.scratch.name)
        self.task = self.folder / "T-003.md"
        self.board = self.folder / "DASHBOARD.md"
        self.original = (EXAMPLE / self.task.name).read_text(encoding="utf-8")
        self.task.write_text(self.original, encoding="utf-8")

    def test_example_matches_and_is_ordered(self):
        self.assertTrue(refresh(EXAMPLE, check=True))
        board = render(EXAMPLE)
        self.assertLess(board.index("T-003"), board.index("T-004"))
        self.assertLess(board.index("T-004"), board.index("T-001"))
        self.assertIn("staged | r2 | unclaimed | none | 10:30 · Orders sent", board)
        self.assertIn("**1** working · **1** staged · **2** done", board)

    def test_check_never_writes_or_replays_work(self):
        self.assertFalse(refresh(self.folder, check=True))
        self.assertFalse(self.board.exists())
        refresh(self.folder)
        first = self.board.read_bytes()
        self.assertTrue(refresh(self.folder))
        self.assertEqual(self.task.read_text(encoding="utf-8"), self.original)
        self.task.write_text(self.original.replace("started", "waiting for approval"), encoding="utf-8")
        self.assertFalse(refresh(self.folder, check=True))
        self.assertEqual(self.board.read_bytes(), first)
        refresh(self.folder)
        board = self.board.read_text(encoding="utf-8")
        self.assertIn("**1** working", board)
        self.assertIn("waiting for approval", board)

    def test_payload_and_unrelated_notes_stay_off_the_board(self):
        content = self.original.replace("Wren to check", "A | B [link](url) <tag> @person")
        self.task.write_text(content + "\n- Next — private input\n", encoding="utf-8")
        (self.folder / "MEMO.md").write_text("raw speech", encoding="utf-8")
        board = render(self.folder)
        for fragment in ("private input", "raw speech", "app/themes.css", "[link](url)", "<tag>", "@person"):
            self.assertNotIn(fragment, board)
        self.assertIn("A &#124; B", board)

    def test_sqlite_orders_direct_to_export_without_touching_a_git_board(self):
        refresh(self.folder)
        original = self.board.read_bytes()
        source = (EXAMPLE.parent / "templates/task-sqlite.md").read_text()
        self.task.write_text(source.replace("T-001", "T-003"))
        with self.assertRaisesRegex(ValueError, "python3 -m magic export"):
            refresh(self.folder)
        self.assertEqual(original, self.board.read_bytes())

    def test_bad_header_is_visible_without_losing_the_task(self):
        self.task.write_text("# T-099 · unknown\n", encoding="utf-8")
        with redirect_stderr(StringIO()) as errors:
            self.assertIn("[T-003](T-003.md) | — | check header", render(self.folder))
        self.assertIn("# T-003 · Title", errors.getvalue())
        self.task.unlink()
        self.assertIn("No tasks yet", render(self.folder))

    def test_diagnose_separators_and_cleared_claims_only_on_stderr(self):
        done = self.original.replace("State — working", "State — done")
        for old, new, hint in (
            (" · ", " - ", "# T-003 · Title"),
            ("- Objective —", "- Objective -", "- Objective — O-01"),
            ("C-7K9Q", "unclaimed", "'done' requires the confirmed Claim"),
            ("- Claim — C-7K9Q\n", "", "Keep the confirmed Claim"),
        ):
            with self.subTest(hint=hint), redirect_stderr(StringIO()) as errors:
                self.task.write_text(done.replace(old, new, 1), encoding="utf-8")
                board = render(self.folder)
                self.assertIn("T-003.md", errors.getvalue())
                self.assertIn(hint, errors.getvalue())
                self.assertIn("check header", board)
                self.assertNotIn(hint, board)
                self.assertNotIn("stylist", board + errors.getvalue())

    def test_invalid_matching_snapshot_fails_all_cli_modes(self):
        self.task.write_text(self.original.replace("O-03", "O-03 · words"))
        with redirect_stderr(StringIO()):
            flagged = render(self.folder)
        self.board.write_text(flagged)
        for args in (["--check"], [], ["--open"]):
            result = subprocess.run([sys.executable, "-B", EXAMPLE.parent / "tools/dashboard.py",
                                     self.folder, *args], text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("T-003.md", result.stderr)
            self.assertIn("O-01", result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertEqual(self.board.read_text(), flagged)

    def test_open_prints_without_replacing_the_full_snapshot(self):
        refresh(self.folder)
        original = self.board.read_bytes()
        for state in ("working", "planned", "staged", "review", "done", "cancelled",
                      "changes requested", "superseded"):
            text = self.original.replace("State — working", "State — " + state)
            if state in ("planned", "staged"):
                text = text.replace("C-7K9Q", "unclaimed").replace("Worker — stylist", "Worker — none")
            self.task.write_text(text)
            view = render(self.folder, open_only=True, strict=True)
            self.assertEqual("T-003" in view, state in ("working", "planned", "staged", "review"))
        cmd = [sys.executable, "-B", EXAMPLE.parent / "tools/dashboard.py", self.folder, "--open"]
        self.assertIn("No open tasks.", subprocess.check_output(cmd, text=True))
        self.assertNotEqual(subprocess.run(cmd + ["--check"], capture_output=True).returncode, 0)
        self.assertEqual(self.board.read_bytes(), original)

    def test_body_cannot_replace_public_fields(self):
        expected = render(self.folder)
        for heading in ("### Assignment", "  ## Assignment", "Assignment\n---", "", "Body"):
            with self.subTest(heading=heading):
                body = heading + "\n- Next — PRIVATE BODY NOTE\n- State — done"
                self.task.write_text(self.original.replace("## Assignment", body), encoding="utf-8")
                self.assertEqual(render(self.folder), expected)
        # Even if a blank line is accidentally removed, the heading ends the header.
        self.task.write_text(self.original.replace(
            "\n\n## Assignment", "\n### Assignment\n- Next — PRIVATE BODY NOTE"
        ), encoding="utf-8")
        self.assertEqual(render(self.folder), expected)

    def test_duplicate_field_is_flagged_without_exporting_either_value(self):
        self.task.write_text(self.original.replace(
            "- Next —", "- Next — conflicting note\n- Next —"
        ), encoding="utf-8")
        with redirect_stderr(StringIO()) as errors:
            board = render(self.folder)
        self.assertIn("[T-003](T-003.md) | — | check header", board)
        self.assertNotIn("conflicting note", board + errors.getvalue())
        self.assertNotIn("C-7K9Q", board)

    def test_successor_and_closed_record_are_distinct(self):
        self.task.write_text(self.original.replace("State — working", "State — changes requested"))
        version = (EXAMPLE / "T-004.md").read_text().replace("T-004", "T-003-v2")
        version = version.replace("staged", "planned").replace("Revision — 2", "Revision — 1")
        (self.folder / "T-003-v2.md").write_text(version)
        board = render(self.folder)
        self.assertIn("changes requested | r3 | C-7K9Q", board)
        self.assertIn("[T-003-v2](T-003-v2.md)", board)
        self.assertIn("planned | r1 | unclaimed", board)

    def test_never_clobber_an_unrelated_file_or_follow_a_link(self):
        self.board.write_text("my notes", encoding="utf-8")
        with self.assertRaises(ValueError):
            refresh(self.folder)
        self.assertEqual(self.board.read_text(encoding="utf-8"), "my notes")
        self.board.unlink()
        self.board.symlink_to(self.task)
        with self.assertRaises(ValueError):
            refresh(self.folder)
        self.assertEqual(self.task.read_text(encoding="utf-8"), self.original)
