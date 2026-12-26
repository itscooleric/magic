"""Replay the calculator Milestone with simulated decisions. Run python3 -m lab.sqlite_demo."""

from pathlib import Path
from tempfile import TemporaryDirectory

from magic import Board
from magic.markdown import export
from tools.records import as_orders


def rehearse(home):
    """Derive four temporary instructions from the Git example, never import its state."""
    board = Board(home)
    board.init("owner", "mage", slots=2)
    (home / "example").mkdir()
    example = Path(__file__).resolve().parents[1] / "example"
    for source in sorted(example.glob("T-*.md")):
        path = home / "example" / source.name
        text = as_orders(source.stem, source.read_text(encoding="utf-8"))
        path.write_text(text, encoding="utf-8")
        board.add(path.relative_to(home), actor="mage")

    for task in ("T-001", "T-002"):
        board.stage({task: 1}, actor="mage")
        pickup = board.claim(task, 2, actor="builder")
        evidence = f"simulated-{task}-build-1"
        board.review(task, 3, pickup.claim, evidence, actor="mage")
        board.accept(task, 4, evidence, actor="owner")
    board.stage({"T-003": 1, "T-004": 1}, actor="mage")
    board.claim("T-003", 2, actor="stylist")
    return board


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        print(export(rehearse(Path(folder))), end="")
