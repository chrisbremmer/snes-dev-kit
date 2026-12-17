"""Small, data-only identity for an editable SNES project."""
import json
import os
from pathlib import Path
import stat
import uuid

MAX_BYTES = 4096
LIMITS = {"title": 80, "controls": 256, "objective": 256}
STARTERS = {
    "reef": ("Reef Run", "Arrow keys to swim", "Collect three stars."),
    "orbit": ("Orbit Drop", "Left and Right to steer", "Catch three capsules without a miss."),
}


def create(template):
    """Generate an ID once when creating the project, independent of title or location."""
    if template not in STARTERS:
        raise ValueError("Unknown starter")
    title, movement, objective = STARTERS[template]
    return {"schema": 1, "id": str(uuid.uuid4()), "title": title,
            "controls": f"{movement}. Enter starts, pauses or resumes. R returns to the title.",
            "objective": objective}


def _unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in snes.json")
    return fields


def _read(project):
    directory = os.open(project, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            mode = os.stat("snes.json", dir_fd=directory, follow_symlinks=False).st_mode
        except FileNotFoundError:
            return None
        if not stat.S_ISREG(mode):
            raise ValueError("Expected a regular snes.json file")
        fd = os.open("snes.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as f:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("Expected a regular snes.json file")
            return f.read(MAX_BYTES + 1)
    finally:
        os.close(directory)


def load(project: Path):
    """Read a project under a trusted parent. A missing file denotes a legacy project."""
    if project.is_symlink() or not project.is_dir():
        raise ValueError("Expected a regular project directory")
    raw = _read(project)
    if raw is None:
        return None
    if len(raw) > MAX_BYTES:
        raise ValueError("snes.json exceeds 4096 bytes")
    try:
        info = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Invalid UTF-8 JSON in snes.json") from exc
    if not isinstance(info, dict) or set(info) != {"schema", "id", *LIMITS}:
        raise ValueError("Expected schema, id, title, controls and objective in snes.json")
    if type(info["schema"]) is not int or info["schema"] != 1:
        raise ValueError("Expected snes.json schema 1")
    identity = info["id"]
    try:
        parsed = uuid.UUID(identity) if isinstance(identity, str) else None
    except ValueError:
        parsed = None
    if parsed is None or parsed.version != 4 or str(parsed) != identity:
        raise ValueError("Expected a lowercase UUIDv4 id in snes.json")
    for field, limit in LIMITS.items():
        text = info[field]
        if (not isinstance(text, str) or not text.strip() or len(text) > limit
                or not text.isprintable()):
            raise ValueError(f"Expected 1 to {limit} printable characters for {field} in snes.json")
    return info
