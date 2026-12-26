"""Create project records and the portable instructions without replacing existing files.

Usage: python3 tools/init.py [--home PATH]
"""

import argparse
from pathlib import Path
import re

KIT = Path(__file__).resolve().parents[1]


def portable_files():
    """Read only the kit's project guidance, never active settings or work records."""
    paths = ["PROTOCOL.md", "SETUP.md", "SQLITE.md", "CHAT.md",
             "wizards/mage.md", "wizards/wren.md"]
    paths += [f"templates/{name}.md" for name in
              ("agents-template", "project", "plan", "task", "task-sqlite", "feedback")]
    paths += [f"skills/{name}/SKILL.md" for name in
              ("setup", "dispatch", "claim", "review", "vote", "reflect", "status")]
    return {name: (KIT / name).read_text(encoding="utf-8") for name in paths}


def portable_links(text, name, files):
    """Render links to files omitted from a portable copy as plain kit references."""
    def replace(match):
        label, path = match.groups()
        if "://" in path or path.startswith("#"):
            return match.group()
        target = (KIT / name).parent / path.partition("#")[0]
        if target.resolve().relative_to(KIT).as_posix() in files:
            return match.group()
        return label + " (in the Magic kit)"

    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", replace, text)


def initialize(root):
    """Create missing files and flag differences from a fresh home without overwriting."""
    form = (KIT / "SETUP.md").read_text(encoding="utf-8")
    _, start, section = form.partition("## Magic settings\n")
    table, end, _ = section.partition("## Initialize the copy\n")
    if not start or not end or "| Home |" not in table:
        raise ValueError("Expected the Magic settings table in SETUP.md.")
    files = {"MAGIC.md": "# Magic settings\n\n" + table.strip() + "\n"}
    for src, dest in (("agents-template", "AGENTS"), ("project", "PROJECT"), ("plan", "PLAN")):
        files[dest + ".md"] = (KIT / "templates" / (src + ".md")).read_text(encoding="utf-8")
    root = Path(root).resolve()
    if root != KIT:
        files.update(portable_files())
        files = {path: portable_links(text, path, files) for path, text in files.items()}
        files["LICENSE.magic"] = (KIT / "LICENSE").read_text(encoding="utf-8")
    result = {}
    folders = {"tasks", "feedback"}
    folders.update(str(p) for name in files for p in Path(name).parents if p != Path("."))
    for folder in sorted(folders):
        path = root / folder
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f"Expected an ordinary directory at {folder}.")
    for folder in folders:
        (root / folder).mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        path = root / name
        try:
            with path.open("x", encoding="utf-8") as stream:
                stream.write(content)
        except FileExistsError:
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Expected an ordinary file at {name}.")
            current = path.read_text(encoding="utf-8", errors="replace")
            result[name] = "kept" if current == content else "kept (differs from kit)"
        else:
            result[name] = "created"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, default=Path.cwd(), help="Project records directory")
    args = parser.parse_args()
    try:
        files = initialize(args.home)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for filename, outcome in files.items():
        print(f"{outcome} {filename}")
    if "kept (differs from kit)" in files.values():
        print("Review each difference using 'Upgrade an existing home' in the current kit's SETUP.md.")
    print("Confirm Home and Authority in MAGIC.md before summoning Wrens.")
