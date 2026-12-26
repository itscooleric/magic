"""Shared Markdown Orders, task identifiers and table-cell rendering."""

from html import escape
import re

TASK_ID = re.compile(r"T-[0-9]{1,12}(?:-v(?:[2-9]|[1-9][0-9]+))?")
CLAIM = re.compile(r"C-[A-Z0-9]{4,32}")
ORDER = ("check header", "review", "working", "staged", "planned",
         "changes requested", "superseded", "done", "cancelled")
OPEN = frozenset({"planned", "staged", "working", "review"})
STATIC = ("Objective", "Needs")


def cell(value):
    """Keep single-line fields inside their Markdown table cell."""
    text = escape(value, quote=False).replace("|", "&#124;").replace("@", "&#64;")
    return re.sub(r"([\\\[\]*_\x60~])", r"\\\1", text)


def metadata(task, text):
    """Read the first list only. Keep the body offset for lossless Git updates."""
    lines = text.splitlines(keepends=True)
    prefix = f"# {task} · "
    if not TASK_ID.fullmatch(task):
        raise ValueError("Use a task filename such as T-004.md.")
    if not lines or not lines[0].startswith(prefix):
        raise ValueError(f"Start with '# {task} · Title' using the filename's task ID and a middle dot.")
    title = lines[0][len(prefix):].strip()
    fields = {}
    end = len(lines[0])
    for number, line in enumerate(lines[1:], start=2):
        if not fields and not line.strip():
            end += len(line)
            continue
        if not line.startswith("- "):
            break
        key, sep, value = line[2:].strip().partition(" — ")
        if not sep or not key or key in fields or not value.strip():
            raise ValueError(f"Line {number}. Use each field once with an em dash and a value, "
                             "as in '- Objective — O-01'.")
        fields[key] = value.strip()
        end += len(line)
    if not title or not re.fullmatch(r"O-[0-9]+", fields.get("Objective", "")):
        raise ValueError("Supply a title and only the ID in '- Objective — O-01'. Put descriptive text in Assignment.")
    return title, fields, end


def dependencies(task, value):
    """Read an explicit list of prerequisites or the literal 'none'."""
    needs = () if value == "none" else tuple(x.strip() for x in value.split(","))
    if task in needs or len(needs) != len(set(needs)) or any(not TASK_ID.fullmatch(x) for x in needs):
        raise ValueError("Use none or distinct prerequisite IDs excluding this task.")
    return needs


def orders(task, text):
    """Validate state-free Markdown and return title, objective, needs and assignment body."""
    title, fields, end = metadata(task, text)
    if tuple(fields) != STATIC:
        raise ValueError("SQLite Orders need only Objective and Needs. Remove Git state fields.")
    needs = dependencies(task, fields["Needs"])
    body = "\n".join(text[end:].splitlines()).strip()
    heading, _, content = body.partition("\n")
    assignment, marker, checks = content.partition("\n## Checks\n")
    if heading != "## Assignment" or not assignment.strip() or not marker or not checks.strip():
        raise ValueError("Include an assignment and checks.")
    return title, fields["Objective"], needs, body
