"""Actions for one project. See SQLITE.md for the trust model and executable examples."""

from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from .model import Orders, Settings
from .orders import OPEN
from .sqlite import SQLite


def required(*values):
    """Keep user-entered labels and summaries unambiguous."""
    if any(not isinstance(v, str) or not v.strip() or v != v.strip() or not v.isprintable()
           for v in values):
        raise ValueError("Provide nonempty single-line values without surrounding whitespace.")


def expect(actual, wanted, field):
    """Reject stale input without advancing the record."""
    if actual != wanted:
        raise ValueError(f"Check {field}. Read current status before proceeding.")


def successor(task):
    """Increment just the version suffix, starting with v2."""
    base, _, version = task.partition("-v")
    return f"{base}-v{int(version or '1') + 1}"


def occupied(tasks):
    """Both staged and working tasks reserve a slot, including known waits."""
    return sum(t.latest.state in {"staged", "working"} for t in tasks.values())


def validate_dependencies(tasks, packet):
    """Reject cycles, including a successor depending on its own downstream work."""
    links = {v.packet.previous: k for k, v in tasks.items() if v.packet.previous}
    if packet.previous:
        links[packet.previous] = packet.id
    pending, seen = list(packet.needs), set()
    while pending:
        key = pending.pop()
        if key == packet.id:
            raise ValueError("Dependency cycle. Recheck replacements and prerequisites.")
        if key in seen:
            continue
        seen.add(key)
        if key not in tasks:
            raise ValueError(f"Register prerequisite {key} first.")
        if key in links:
            pending.append(links[key])
        else:
            pending.extend(tasks[key].packet.needs)


class Board:
    """Apply one action per transaction. A custom store supplies the SQLite interface."""

    def __init__(self, root=".", store=None):
        self.root = Path(root).resolve(strict=True)
        self.store = store if store is not None else SQLite(self.root)

    def init(self, owner, recorder, slots=1):
        """Initialize a trusted local board. Labels identify roles, never authenticate."""
        required(owner, recorder)
        if type(slots) is not int or slots < 1:
            raise ValueError("Choose at least one parallel slot.")
        settings = Settings(owner, recorder, slots)
        self.store.initialize(settings)
        return settings

    def backup(self, path):
        """Write a complete SQLite snapshot to a new file. Back up the Markdown separately."""
        return self.store.backup(path)

    def restore(self, path):
        """Restore a snapshot to a fresh home and report missing or changed Orders."""
        self.store.restore(path)
        return self.status()

    def slots(self, count, *, actor, expected=None):
        """Wizard sets the project limit without evicting existing assignments."""
        if type(count) is not int or count < 1:
            raise ValueError("Choose at least one parallel slot.")
        with self._action(actor, "owner") as (tx, tasks):
            if expected is not None:
                expect(tx.settings.slots, expected, "current capacity")
            if count < occupied(tasks):
                raise ValueError("Active work exceeds the requested number of slots.")
            return tx.slots(count)

    def status(self, task=None, *, open_only=False):
        """Return current task objects and flag missing or modified instructions."""
        with self.store.transaction() as tx:
            tasks = tx.tasks()
            if open_only:
                if task is not None:
                    raise ValueError("Choose either one task or all open tasks.")
                tasks = {k: t for k, t in tasks.items() if t.latest.state in OPEN}
            if task is not None:
                if task not in tasks:
                    raise ValueError(f"Unknown task {task}.")
                tasks = {task: tasks[task]}
            return {"settings": tx.settings, "tasks": tasks,
                    "changed": [key for key, t in tasks.items() if not t.packet.matches(self.root)]}

    def events(self, task=None):
        """Return one task's history, or a consistent project log in event order."""
        with self.store.transaction() as tx:
            return tx.history(task)

    @contextmanager
    def _action(self, actor, role=None):
        required(actor)
        with self.store.transaction(write=True) as tx:
            if role:
                expect(actor, getattr(tx.settings, role), role)
            yield tx, tx.tasks()

    def _check(self, tasks, task, revision, states, *, check_file=True):
        if task not in tasks:
            raise ValueError(f"Unknown task {task}.")
        current = tasks[task]
        if type(revision) is not int:
            raise ValueError("Use the integer revision shown by status.")
        expect(current.latest.revision, revision, "revision")
        if current.latest.state not in states:
            raise ValueError(f"{task} is {current.latest.state}.")
        if check_file and not current.packet.matches(self.root):
            raise ValueError(f"{task} Orders changed or missing. Reconcile before continuing.")
        return current.latest

    @staticmethod
    def _plan(tx, tasks, packet, actor):
        if packet.id in tasks:
            raise ValueError("Use a fresh ID.")
        validate_dependencies(tasks, packet)
        tx.insert(packet)
        return tx.append(packet.id, 1, "planned", actor, None, None, "Registered",
                         "Select for staging", None)

    def add(self, path, *, actor):
        """Register new Orders. Reserve version suffixes for review decisions."""
        with self._action(actor, "recorder") as (tx, tasks):
            packet = Orders.read(self.root, path)
            if "-v" in packet.id:
                raise ValueError("Use supersede or revise to create a successor.")
            return self._plan(tx, tasks, packet, actor)

    def amend(self, task, revision, *, actor):
        """Re-read edited Orders while planned. A stale request cannot select the new draft."""
        with self._action(actor, "recorder") as (tx, tasks):
            self._check(tasks, task, revision, {"planned"}, check_file=False)
            old = tasks[task].packet
            packet = Orders.read(self.root, old.path, old.previous)
            if old == packet:
                raise ValueError("No changes to Orders.")
            if old.previous:
                expect(packet.objective, old.objective, "successor objective")
            validate_dependencies(tasks, packet)
            tx.amend(packet)
            return tx.append(task, revision + 1, "planned", actor, None, None,
                             f"Orders amended {old.digest} to {packet.digest}",
                             "Review the new draft before selection", None)

    def stage(self, selected: dict[str, int], *, actor):
        """Reserve a whole batch of task IDs and expected revisions or none of it."""
        with self._action(actor, "recorder") as (tx, tasks):
            used = occupied(tasks)
            if not selected or used + len(selected) > tx.settings.slots:
                raise ValueError("Empty batch or insufficient parallel slots.")
            result = []
            for task, revision in selected.items():
                self._check(tasks, task, revision, {"planned"})
                for need in tasks[task].packet.needs:
                    while tasks[need].latest.state in {"changes requested", "superseded"}:
                        need = successor(need)
                    if tasks[need].latest.state != "done":
                        raise ValueError(f"{task} needs acceptance of {need}.")
                result.append(tx.append(task, revision + 1, "staged", actor, None, None,
                                        "Selected", "Await pickup", None))
            return result

    def claim(self, task, revision, *, actor):
        """Claim an exact staged revision once."""
        with self._action(actor) as (tx, tasks):
            if actor in {tx.settings.recorder, tx.settings.owner}:
                raise ValueError("Use a separate worker label.")
            self._check(tasks, task, revision, {"staged"})
            label = "C-" + uuid4().hex.upper()
            return tx.append(task, revision + 1, "working", actor, actor, label, "Started",
                             "Check the assignment", None)

    def milestone(self, task, revision, claim, note, next_step, *, actor, evidence=None):
        """Report progress, peer findings or a known wait under the same pickup."""
        required(note, next_step)
        if evidence is not None:
            required(evidence)
        with self._action(actor) as (tx, tasks):
            old = self._check(tasks, task, revision, {"working"})
            expect(old.worker, actor, "worker")
            expect(old.claim, claim, "claim")
            return tx.append(task, revision + 1, "working", actor, actor, claim,
                             note, next_step, evidence)

    def handoff(self, task, revision, claim, new_worker, *, actor):
        """Recorder transfers a stopped session's work without freeing its slot."""
        required(new_worker)
        with self._action(actor, "recorder") as (tx, tasks):
            old = self._check(tasks, task, revision, {"working"})
            expect(old.claim, claim, "claim")
            if new_worker in {tx.settings.owner, tx.settings.recorder, old.worker}:
                raise ValueError("Choose a different Wren label.")
            return tx.append(task, revision + 1, "working", actor, new_worker, claim,
                             f"Handoff from {old.worker} to {new_worker}", old.next_step, old.evidence)

    def review(self, task, revision, claim, evidence, *, actor):
        """Recorder freezes an exact evidence reference after checking the return."""
        required(evidence)
        with self._action(actor, "recorder") as (tx, tasks):
            old = self._check(tasks, task, revision, {"working"})
            expect(old.claim, claim, "claim")
            return tx.append(task, revision + 1, "review", actor, old.worker, claim,
                             "Evidence verified", "Wizard decision", evidence)

    def accept(self, task, revision, evidence, *, actor):
        """Record the Wizard's explicit decision for this reviewed version."""
        with self._action(actor, "owner") as (tx, tasks):
            old = self._check(tasks, task, revision, {"review"})
            expect(old.evidence, evidence, "reviewed evidence")
            return tx.append(task, revision + 1, "done", actor, old.worker, old.claim,
                             "Accepted", "Closed", old.evidence)

    def revise(self, task, revision, evidence, reason, path, *, actor):
        """Close the review and create its unclaimed successor atomically."""
        required(evidence)
        return self._replace(task, revision, reason, path, actor, evidence)

    def supersede(self, task, revision, reason, path, *, actor):
        """Wizard replaces an outdated plan, unclaimed offer or active assignment."""
        return self._replace(task, revision, reason, path, actor, None)

    def _replace(self, task, revision, reason, path, actor, evidence):
        required(reason)
        reviewing = evidence is not None
        states = {"review"} if reviewing else {"planned", "staged", "working"}
        with self._action(actor, "owner") as (tx, tasks):
            old = self._check(tasks, task, revision, states, check_file=reviewing)
            if reviewing:
                expect(old.evidence, evidence, "reviewed evidence")
            packet = Orders.read(self.root, path, previous=task)
            expect(packet.id, successor(task), "successor ID")
            expect(packet.objective, tasks[task].packet.objective, "objective")
            state = "changes requested" if reviewing else "superseded"
            closed = tx.append(task, revision + 1, state, actor,
                               old.worker, old.claim, reason, packet.id, old.evidence)
            return closed, self._plan(tx, tasks, packet, actor)

    def cancel(self, task, revision, reason, *, actor):
        """Close an open record without a replacement."""
        required(reason)
        with self._action(actor, "owner") as (tx, tasks):
            old = self._check(tasks, task, revision, OPEN, check_file=False)
            return tx.append(task, revision + 1, "cancelled", actor, old.worker, old.claim,
                             reason, "Closed", old.evidence)
