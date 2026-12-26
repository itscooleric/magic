"""Public action contract. Supply another Board factory to run this on another store."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from magic import Board


class Lifecycle:
    """Exercise only public actions and portable Markdown Orders."""

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.b = self.factory(self.home)
        self.b.init("wizard", "mage", 2)

    def orders(self, task, needs="none", title="Check the labels"):
        path = self.home / f"{task}.md"
        path.write_text(f"# {task} · {title}\n\n- Objective — O-01\n- Needs — {needs}\n\n"
                        "## Assignment\n\nCount the theme names in the manual.\n\n"
                        "## Checks\n\n1. Compare all names with the selector.\n", encoding="utf-8")
        return path.name

    def plan(self, task="T-001", needs="none"):
        return self.b.add(self.orders(task, needs), actor="mage")

    def start(self, task="T-001"):
        self.b.stage({task: 1}, actor="mage")
        return self.b.claim(task, 2, actor="first")

    def test_edit_planned_then_pin_at_summon(self):
        self.plan()
        self.orders("T-001", title="Check four themes")
        with self.assertRaises(ValueError):
            self.b.amend("T-001", 1, actor="first")
        revised = self.b.amend("T-001", 1, actor="mage")
        self.assertEqual((revised.state, revised.revision), ("planned", 2))
        with self.assertRaises(ValueError):
            self.b.stage({"T-001": 1}, actor="mage")
        self.b.stage({"T-001": 2}, actor="mage")
        self.assertEqual(self.b.status()["changed"], [])
        self.orders("T-001", title="New scope")
        with self.assertRaises(ValueError):
            self.b.amend("T-001", 3, actor="mage")
        with self.assertRaises(ValueError):
            self.b.claim("T-001", 3, actor="first")

    def test_mid_task_change_and_abandoned_replacement(self):
        self.plan()
        self.plan("T-002", "T-001")
        working = self.start()
        closed, new = self.b.supersede("T-001", 3, "Add fourth theme",
                                       self.orders("T-001-v2"), actor="wizard")
        self.assertEqual((closed.state, closed.next_step, new.revision), ("superseded", "T-001-v2", 1))
        with self.assertRaises(ValueError):
            self.b.review("T-001", 3, working.claim, "old-result", actor="mage")
        self.b.stage({"T-001-v2": 1}, actor="mage")
        self.b.supersede("T-001-v2", 2, "Unclaimed, change scope", self.orders("T-001-v3"), actor="wizard")
        with self.assertRaisesRegex(ValueError, "T-001-v3"):
            self.b.stage({"T-002": 1}, actor="mage")
        worker = self.start("T-001-v3")
        self.b.review("T-001-v3", 3, worker.claim, "build-3", actor="mage")
        self.b.accept("T-001-v3", 4, "build-3", actor="wizard")
        self.assertEqual(self.b.stage({"T-002": 1}, actor="mage")[0].state, "staged")

    def test_plain_cancellation_requires_explicit_replan(self):
        self.plan()
        self.plan("T-002", "T-001")
        self.b.cancel("T-001", 1, "Removed", actor="wizard")
        with self.assertRaises(ValueError):
            self.b.stage({"T-002": 1}, actor="mage")
        self.orders("T-002", needs="none")
        self.b.amend("T-002", 1, actor="mage")
        self.assertEqual(self.b.stage({"T-002": 2}, actor="mage")[0].state, "staged")

    def test_dependency_cycles_rejected_even_through_replacements(self):
        self.plan()
        self.plan("T-002", "T-001")
        self.orders("T-001", "T-002")
        with self.assertRaisesRegex(ValueError, "cycle"):
            self.b.amend("T-001", 1, actor="mage")
        self.orders("T-001")
        with self.assertRaisesRegex(ValueError, "cycle"):
            self.b.supersede("T-001", 1, "Change", self.orders("T-001-v2", "T-002"), actor="wizard")
        self.assertEqual(len(self.b.events("T-001")), 1)

    def test_review_can_require_new_prerequisite(self):
        self.plan()
        self.plan("T-002")
        claim = self.start()
        self.b.review("T-001", 3, claim.claim, "manual", actor="mage")
        self.b.revise("T-001", 4, "manual", "Require screenshot",
                      self.orders("T-001-v2", "T-002"), actor="wizard")
        with self.assertRaisesRegex(ValueError, "T-002"):
            self.b.stage({"T-001-v2": 1}, actor="mage")

    def test_handoff_survives_restart(self):
        self.plan()
        pickup = self.start()
        self.b.milestone("T-001", 3, pickup.claim, "Two checks done", "Third check",
                         actor="first", evidence="build-1")
        fresh = self.factory(self.home)
        for actor, label in [("first", pickup.claim), ("mage", "C-NOPE")]:
            with self.assertRaises(ValueError):
                fresh.handoff("T-001", 4, label, "second", actor=actor)
        saved = fresh.handoff("T-001", 4, pickup.claim, "second", actor="mage")
        self.assertEqual((saved.actor, saved.worker, saved.revision, saved.claim,
                          saved.evidence, saved.next_step),
                         ("mage", "second", 5, pickup.claim, "build-1", "Third check"))
        with self.assertRaises(ValueError):
            fresh.milestone("T-001", 5, pickup.claim, "Late", "Old chat", actor="first")
        fresh.milestone("T-001", 5, pickup.claim, "Ready", "Verify", actor="second")

    def test_change_capacity_without_evicting_work(self):
        self.plan()
        self.plan("T-002")
        for actor, expected in [("mage", 2), ("wizard", 1)]:
            with self.assertRaises(ValueError):
                self.b.slots(1, actor=actor, expected=expected)
        self.b.slots(1, actor="wizard", expected=2)
        self.start()
        with self.assertRaises(ValueError):
            self.b.stage({"T-002": 1}, actor="mage")
        self.b.slots(2, actor="wizard", expected=1)
        self.b.stage({"T-002": 1}, actor="mage")
        with self.assertRaises(ValueError):
            self.b.slots(1, actor="wizard")
        self.assertEqual(self.b.status()["settings"].slots, 2)


class SQLiteLifecycle(Lifecycle, unittest.TestCase):
    """Use a fresh recorder for each public contract case."""

    factory = Board
