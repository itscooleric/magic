"""Offline pilot. Run from the kit root with python3 -B -m unittest discover -s tests -v."""

from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from tools.claim import propose
from tools.dashboard import refresh
from tools.init import initialize
from tools.records import as_orders, header, working
from magic.orders import orders

ROOT = Path(__file__).resolve().parents[1]


def git(folder, *args):
    """Use temporary local repositories with no signing or external origin."""
    return subprocess.run(
        ["git", "-c", "user.name=Pilot", "-c", "user.email=pilot@example.invalid",
         "-c", "commit.gpgSign=false", "-c", "protocol.allow=never",
         "-c", "protocol.file.allow=always", *args],
        cwd=folder, text=True, capture_output=True, check=True,
    ).stdout.strip()


class PilotTests(unittest.TestCase):
    """Demonstrate the handoff boundary, including a fresh Git reader."""

    def test_crow_review_in_a_fresh_home(self):
        """A pasted prompt and the local instructions both route peer review to a Crow."""
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            initialize(home)
            chat = (home / "CHAT.md").read_text(encoding="utf-8")
            prompt = chat.partition("```text\n")[2].partition("```")[0]
            self.assertIn("Next — Wizard to select work.", prompt)
            self.assertIn("Crow (independent reviewer)", prompt)
            for phrase in ("A Wren executes", "A Cabal is", "I am the recorder", "deployment"):
                self.assertIn(phrase, prompt)
            instructions = (home / "AGENTS.md").read_text(encoding="utf-8")
            self.assertRegex(instructions, r"(?m)^\| [^|]*Crow[^|]*\| skills/review/SKILL\.md \|$")
            review = (home / "skills/review/SKILL.md").read_text(encoding="utf-8")
            self.assertIn("Crow (independent reviewer)", review)

    def test_common_orders_and_legacy_git_proposals(self):
        source = (ROOT / "example/T-004.md").read_text()
        with self.assertRaises(ValueError):
            orders("T-004", source)
        title, objective, needs, body = orders("T-004", as_orders("T-004", source))
        self.assertEqual((objective, needs), ("O-03", ("T-002",)))
        self.assertIn("operator manual", title)
        self.assertIn("- Target —", body)
        self.assertIn("- Allowed —", body)
        self.assertNotIn("## Evidence and decision", body)
        for text in (source, source.replace("- Needs — T-002\n", "")):
            proposed = propose("T-004", text, 2, "C-1234", "writer")
            self.assertTrue(working("T-004", proposed, 3, "C-1234", "writer"))
            self.assertEqual("Needs" in text, "Needs" in proposed)
        for invalid in ("T-002, T-002", "T-004", "T-003,"):
            with self.assertRaises(ValueError):
                header("T-004", source.replace("Needs — T-002", "Needs — " + invalid))

    def test_two_independent_tasks_after_history(self):
        records = {}
        for path in (ROOT / "example").glob("T-*.md"):
            records[path.stem] = header(path.stem, path.read_text())[1]
        self.assertEqual({k for k, t in records.items() if t["State"] == "done"},
                         {"T-001", "T-002"})
        self.assertEqual(records["T-003"]["State"], "working")
        self.assertEqual(records["T-004"]["State"], "staged")
        plan = (ROOT / "example/PLAN.md").read_text()
        for key, target in [("T-003", "app/themes.css"), ("T-004", "MANUAL.md")]:
            row, = [line for line in plan.splitlines() if line.startswith(f"| 3 | [{key} ")]
            self.assertIn(f"| O-03 | T-002 | `{target}`", row)
            self.assertTrue((ROOT / "example" / target).is_file())
            self.assertEqual(records[key]["Needs"], "T-002")

    def test_stale_body_cannot_authorize_pickup_or_return(self):
        packet = (ROOT / "example/T-003.md").read_text(encoding="utf-8")
        self.assertTrue(working("T-003", packet, 3, "C-7K9Q", "stylist"))
        for old, new in [("State — working", "State — review"),
                         ("Revision — 3", "Revision — 4"), ("C-7K9Q", "C-9XYZ")]:
            with self.subTest(field=new):
                changed = packet.replace(old, new, 1) + "\nT-003 C-7K9Q r3 · working\n"
                self.assertFalse(working("T-003", changed, 3, "C-7K9Q", "stylist"))
        with self.assertRaises(ValueError):
            working("T-003-v2", packet, 3, "C-7K9Q", "stylist")

    def test_worker_survives_milestones_and_rejects_original_session(self):
        task = (ROOT / "example/T-003.md").read_text()
        moved = task.replace("Worker — stylist", "Worker — second").replace("Revision — 3", "Revision — 4")
        later = moved.replace("Revision — 4", "Revision — 5").replace("10:31 · started", "Tests pass")
        for text, rev in [(moved, 4), (later, 5)]:
            self.assertFalse(working("T-003", text, rev, "C-7K9Q", "stylist"))
            self.assertTrue(working("T-003", text, rev, "C-7K9Q", "second"))
        with self.assertRaisesRegex(ValueError, "recorder"):
            header("T-003", later.replace("- Worker — second\n", ""))
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            initialize(home)
            path = home / "tasks/T-003.md"
            path.write_text(later)
            cmd = [sys.executable, "-B", ROOT / "tools/claim.py", path, "5", "--verify", "C-7K9Q", "--worker"]
            for worker, code in [("stylist", 2), ("second", 0)]:
                result = subprocess.run(cmd + [worker], cwd=home, capture_output=True)
                self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(path.read_text(), later)

    def test_proposals_validate_worker_and_upgrade_unclaimed_legacy(self):
        task = (ROOT / "example/T-004.md").read_text().replace("- Worker — none\n", "")
        for label in ("none", "NONE", "", "two\n- Next — oops", "a" * 65):
            with self.assertRaises(ValueError):
                propose("T-004", task, 2, "C-1234", label)
        selected = propose("T-004", task, 2, "C-1234", "writer")
        self.assertTrue(working("T-004", selected, 3, "C-1234", "writer"))
        self.assertNotIn("- Worker", as_orders("T-004", selected))

    def test_two_windows_and_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            git(home, "init", "--bare", "--initial-branch=main", "origin.git")
            git(home, "clone", "origin.git", "planner")
            planner, worker = home / "planner", home / "worker"
            task = "tasks/T-003.md"
            (planner / "tasks").mkdir()
            packet = (ROOT / "example/T-003.md").read_text(encoding="utf-8")
            (planner / task).write_text(packet, encoding="utf-8")
            shutil.copyfile(ROOT / "example/app/themes.css", planner / "themes.css")
            git(planner, "add", task, "themes.css")
            git(planner, "commit", "-m", "Save verified pickup T-003")
            refresh(planner / "tasks")
            git(planner, "add", "tasks/DASHBOARD.md")
            git(planner, "commit", "-m", "Publish initial dashboard")
            git(planner, "push", "origin", "main")
            git(home, "clone", "origin.git", "worker")
            dispatch = (3, "C-7K9Q", "stylist")
            self.assertTrue(working("T-003", (worker / task).read_text(encoding="utf-8"), *dispatch))
            git(worker, "switch", "-c", "return/003")
            styles = (worker / "themes.css").read_text()
            self.assertIn('[data-theme="tokyo"]', styles)
            self.assertIn('[data-theme="winter"]', styles)
            result = "T-003 C-7K9Q r3 · simulated evidence · three palettes"
            (worker / "return.md").write_text(result, encoding="utf-8")
            git(worker, "add", "return.md")
            git(worker, "commit", "-m", "Return example evidence")
            git(worker, "push", "origin", "return/003")
            git(planner, "fetch", "origin")
            ref = git(planner, "rev-parse", "origin/return/003")
            self.assertEqual(git(planner, "diff", "--name-only", "HEAD", ref), "return.md")
            self.assertEqual(git(planner, "show", ref + ":return.md"), result)
            packet = git(planner, "show", "origin/main:" + task) + "\n"
            self.assertTrue(working("T-003", packet, *dispatch))
            reviewed = packet.replace("State — working", "State — review")
            reviewed = reviewed.replace("Revision — 3", "Revision — 4")
            reviewed = reviewed.replace("Wren to check the three palettes",
                                        "Wizard to review the evidence")
            reviewed = reviewed.replace(
                "Pending. Return evidence to the Mage. This snapshot stops at pickup.", result
            )
            reviewed = reviewed.replace("10:31 · started", "10:46 · evidence verified")
            reviewed += f"- r4 · review · {ref} · Wizard checks the evidence\n"
            (planner / task).write_text(reviewed, encoding="utf-8")
            git(planner, "commit", "-m", "Record return for human review", "--", task)
            self.assertFalse(refresh(planner / "tasks", check=True))
            refresh(planner / "tasks")
            git(planner, "commit", "-m", "Refresh dashboard", "--", "tasks/DASHBOARD.md")
            git(planner, "push", "origin", "main")
            git(home, "clone", "origin.git", "restart")
            recovered = (home / "restart" / task).read_text(encoding="utf-8")
            self.assertFalse(working("T-003", recovered, *dispatch))
            self.assertTrue(refresh(home / "restart/tasks", check=True))
            board = (home / "restart/tasks/DASHBOARD.md").read_text(encoding="utf-8")
            self.assertIn("review | r4", board)
            self.assertIn("Wizard to review", board)
            self.assertNotIn(result, board)
            self.assertIn("State — review", recovered)
            self.assertIn("Revision — 4", recovered)
            self.assertIn(f"r4 · review · {ref}", recovered)
            self.assertIn("Wizard checks the evidence", recovered)
            self.assertIn("three palettes", recovered)

    def test_initialize_copy_preserves_project_edits(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            (home / "LICENSE").write_text("project license")
            created = initialize(home)
            self.assertEqual((home / "LICENSE").read_text(), "project license")
            self.assertEqual((home / "LICENSE.magic").read_text(), (ROOT / "LICENSE").read_text())
            self.assertEqual(set(created.values()), {"created"})
            for name in ("MAGIC.md", "AGENTS.md", "PROJECT.md", "PLAN.md", "PROTOCOL.md",
                         "templates/task.md", "wizards/wren.md", "skills/claim/SKILL.md"):
                self.assertIn(name, created)
            self.assertIn("Cabal", (home / "MAGIC.md").read_text())
            self.assertIn("skills/claim/SKILL.md", (home / "AGENTS.md").read_text())
            self.assertEqual(set(initialize(home).values()), {"kept"})
            (home / "MAGIC.md").write_text("custom settings")
            (home / "AGENTS.md").write_text("project instructions")
            (home / "tasks/T-004.md").write_text("active")
            report = initialize(home)
            for name in ("MAGIC.md", "AGENTS.md"):
                self.assertEqual(report[name], "kept (differs from kit)")
            self.assertEqual((home / "AGENTS.md").read_text(), "project instructions")
            self.assertEqual((home / "MAGIC.md").read_text(), "custom settings")
            self.assertEqual((home / "tasks/T-004.md").read_text(), "active")

    def test_upgrade_reports_stale_guidance_and_adds_missing_roles(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            initialize(home)
            (home / "wizards/wren.md").unlink()
            stale = ("PROTOCOL.md", "SETUP.md", "SQLITE.md", "CHAT.md",
                     "templates/agents-template.md", "skills/claim/SKILL.md")
            for name in stale:
                (home / name).write_text("older guidance")
            report = subprocess.check_output(
                [sys.executable, "-B", ROOT / "tools/init.py", "--home", home], text=True
            ).splitlines()
            self.assertIn("created wizards/wren.md", report)
            self.assertIn("kept PLAN.md", report)
            self.assertTrue(any("Upgrade an existing home" in line for line in report))
            for name in stale:
                self.assertIn(f"kept (differs from kit) {name}", report)
                self.assertEqual((home / name).read_text(), "older guidance")

    def test_kit_can_initialize_a_separate_home_from_another_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "new home"
            subprocess.run([sys.executable, "-B", ROOT / "tools/init.py", "--home", home],
                           check=True, cwd=folder, capture_output=True)
            self.assertTrue((home / "templates/task.md").is_file())
            self.assertIn("wizards/wren.md", (home / "AGENTS.md").read_text())
            self.assertEqual((home / "wizards/wren.md").read_text().splitlines()[0], "# Wren")
            self.assertTrue((home / "tasks").is_dir())
            self.assertFalse((home / "example").exists())
            self.assertTrue((home / "CHAT.md").is_file())
            self.assertFalse((home / ".magic").exists())
            self.assertEqual({p.name for p in home.iterdir() if p.is_dir()},
                             {"feedback", "skills", "tasks", "templates", "wizards"})
            for name in ("claim", "dispatch", "reflect", "review", "setup", "status", "vote"):
                self.assertTrue((home / "skills" / name / "SKILL.md").is_file())
            self.assertFalse((Path(folder) / "MAGIC.md").exists())
            for path in home.rglob("*.md"):
                for link in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                    if "://" not in link:
                        self.assertTrue((path.parent / link.partition("#")[0]).exists(), link)

    def test_proposal_only_cli(self):
        path = ROOT / "example/T-004.md"
        original = path.read_bytes()
        proposals = [subprocess.check_output(
            [sys.executable, "-B", ROOT / "tools/claim.py", path, "2", "--worker", "writer"], text=True
        ) for _ in range(2)]
        self.assertEqual(path.read_bytes(), original)
        self.assertNotEqual(*proposals)
        for packet in proposals:
            _, fields, end = header("T-004", packet)
            self.assertTrue(working("T-004", packet, 3, fields["Claim"], "writer"))
            self.assertEqual(packet[end:], original.decode()[header("T-004", original.decode())[2]:])
            with self.assertRaises(ValueError):
                propose("T-004", packet, 3, "C-5555", "writer")

    def test_only_staged_exact_revision_can_be_claimed(self):
        packet = (ROOT / "example/T-004.md").read_text()
        for task, text, rev in [
            ("T-004", packet, 1),
            ("T-004", packet.replace("State — staged", "State — planned"), 2),
            ("T-004", packet.replace("unclaimed", "C-5555"), 2),
            ("T-004-v2", packet, 2),
            ("T-004", packet.replace("- Next —", "- Claim — C-9999\n- Next —"), 2),
        ]:
            with self.subTest(task=task, rev=rev), self.assertRaises(ValueError):
                propose(task, text, rev, "C-4444", "writer")
        successor = packet.replace("T-004", "T-004-v2")
        proposed = propose("T-004-v2", successor, 2, "C-4444", "writer")
        self.assertTrue(working("T-004-v2", proposed, 3, "C-4444", "writer"))
        self.assertFalse(working("T-004-v2", proposed, 3, "C-5555", "writer"))

    def test_formal_review_and_closed_outcomes_cannot_be_reclaimed(self):
        original = (ROOT / "example/T-003.md").read_text()
        for state in ("review", "done", "changes requested", "cancelled", "superseded"):
            closed = original.replace("State — working", "State — " + state)
            with self.subTest(state=state):
                self.assertFalse(working("T-003", closed, 3, "C-7K9Q", "stylist"))
                with self.assertRaises(ValueError):
                    propose("T-003", closed, 3, "C-2222", "stylist")

    def test_two_competing_git_claims_one_winner(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            git(home, "init", "--bare", "--initial-branch=main", "origin.git")
            git(home, "clone", "origin.git", "first")
            first, second = home / "first", home / "second"
            name = "T-004.md"
            shutil.copyfile(ROOT / "example" / name, first / name)
            git(first, "add", name)
            git(first, "commit", "-m", "Stage T-004 at r2")
            git(first, "push", "origin", "main")
            git(home, "clone", "origin.git", "second")
            for clone, claim in [(first, "C-1111"), (second, "C-2222")]:
                packet = (clone / name).read_text()
                (clone / name).write_text(propose("T-004", packet, 2, claim, clone.name))
                git(clone, "commit", "-am", f"Claim T-004 with {claim}")
            git(first, "push", "origin", "main")
            with self.assertRaises(subprocess.CalledProcessError):
                git(second, "push", "origin", "main")
            git(second, "fetch", "origin")
            winner = git(second, "show", "origin/main:" + name)
            self.assertTrue(working("T-004", winner, 3, "C-1111", "first"))
            self.assertFalse(working("T-004", winner, 3, "C-2222", "first"))
            with self.assertRaises(ValueError):
                propose("T-004", winner, 3, "C-2222", "writer")

    def test_replay_unrelated_push_once_with_original_claim(self):
        """A Milestone on T-003 must not discard a pending T-004 claim."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            git(root, "init", "--bare", "--initial-branch=main", "origin.git")
            git(root, "clone", "origin.git", "theme")
            theme, manual = root / "theme", root / "manual"
            for name in ("T-003.md", "T-004.md"):
                shutil.copyfile(ROOT / "example" / name, theme / name)
            git(theme, "add", ".")
            git(theme, "commit", "-m", "Record parallel tasks")
            refresh(theme)
            git(theme, "add", "DASHBOARD.md")
            git(theme, "commit", "-m", "Publish initial dashboard")
            git(theme, "push", "origin", "main")
            git(root, "clone", "origin.git", "manual")
            before = git(manual, "rev-parse", "HEAD")
            task = manual / "T-004.md"
            proposal = propose("T-004", task.read_text(), 2, "C-1234", "writer")
            task.write_text(proposal)
            git(manual, "commit", "-m", "Claim T-004", "--", task.name)
            first = theme / "T-003.md"
            first.write_text(first.read_text().replace("Revision — 3", "Revision — 4")
                             .replace("10:31 · started", "10:33 · two palettes tested"))
            git(theme, "commit", "-m", "T-003 Milestone", "--", first.name)
            git(theme, "push", "origin", "main")
            with self.assertRaises(subprocess.CalledProcessError):
                git(manual, "push", "origin", "main")
            git(manual, "fetch", "origin")
            self.assertEqual(git(manual, "diff", "--name-only", before, "origin/main"), "T-003.md")
            self.assertEqual(git(manual, "diff", "--name-only", before, "HEAD"), task.name)
            self.assertEqual(git(manual, "show", before + ":" + task.name),
                             git(manual, "show", "origin/main:" + task.name))
            git(manual, "rebase", "origin/main")
            git(manual, "push", "origin", "main")
            git(theme, "fetch", "origin")
            observed = git(theme, "show", "origin/main:T-004.md")
            self.assertEqual(observed, proposal.strip())
            self.assertTrue(working("T-004", observed, 3, "C-1234", "writer"))
            self.assertTrue(working("T-003", git(theme, "show", "origin/main:T-003.md"), 4, "C-7K9Q", "stylist"))
            git(theme, "merge", "--ff-only", "origin/main")
            self.assertFalse(refresh(theme, check=True))
            refresh(theme)
            git(theme, "commit", "-m", "Refresh after both updates", "--", "DASHBOARD.md")
            self.assertEqual(git(theme, "diff", "--name-only", "HEAD^", "HEAD"), "DASHBOARD.md")
            git(theme, "push", "origin", "main")
            git(manual, "pull", "--ff-only")
            self.assertTrue(refresh(manual, check=True))
            dashboard = (manual / "DASHBOARD.md").read_text()
            self.assertIn("two palettes tested", dashboard)
            self.assertIn("C-1234", dashboard)
