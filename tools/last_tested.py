"""Local reference to a project's last passing development ROM."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import stat

if __package__:
    from . import project_info, replay
    from .sdk import KIT, read_file, inspect_rom
else:
    import project_info, replay
    from sdk import KIT, read_file, inspect_rom


def digest(data):
    return hashlib.sha256(data).hexdigest()


def directory(project):
    root = project.resolve() / "build"
    if root.is_symlink() or (root.exists() and not root.is_dir()):
        raise ValueError("Expected a local build directory")
    return root


def unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate test evidence field")
    return fields


def validate(root, info, record):
    try:
        return _validate(root, info, record)
    except (KeyError, TypeError, RecursionError, AttributeError) as exc:
        raise ValueError("Malformed local test evidence") from exc


def _validate(root, info, record):
    if (not isinstance(record, dict) or set(record) != {"project_id", "sha256", "run", "trace_sha256"}
            or not info or record["project_id"] != info["id"]
            or not isinstance(record["sha256"], str)
            or not re.fullmatch("[a-f0-9]{64}", record["sha256"])
            or not isinstance(record["run"], str)
            or not re.fullmatch("tmp[a-zA-Z0-9_-]{1,64}", record["run"])):
        raise ValueError("Invalid or unrelated last-tested record")
    sha = record["sha256"]
    rom = root / (sha + ".sfc")
    data = read_file(rom, 32768)
    inspection = inspect_rom(data)
    if inspection["sha256"] != sha:
        raise ValueError("Last tested ROM changed")
    evidence = KIT / "artifacts" / sha / "replays" / record["run"]
    if evidence.resolve() != evidence:
        raise ValueError("Redirected test evidence")
    raw = read_file(evidence / "trace.json", 1024 * 1024)
    if digest(raw) != record["trace_sha256"]:
        raise ValueError("Test trace changed")
    trace = json.loads(raw, object_pairs_hook=unique)
    build = trace["build"]
    script = read_file(evidence / "script.json", 65536)
    steps = replay.parse_script(script)
    if (trace["core"] != "bsnes" or build["inspection"] != inspection or trace["passed"] is not True
            or build["project_id"] != info["id"] or build["sha256"] != sha
            or trace["rom_sha256"] != sha or read_file(evidence / "game.sfc", 32768) != data
            or digest(script) != trace["script_sha256"]
            or not isinstance(trace["trace"], list) or len(trace["trace"]) != len(steps)):
        raise ValueError("Inconsistent playtest evidence")
    hashes = {}
    checks = []
    for i, step in enumerate(steps, 1):
        image = digest(read_file(evidence / f"{i:02}.png", 262144))
        row = replay.checkpoint(i, step, image, hashes)
        if row != trace["trace"][i - 1]:
            raise ValueError("Playtest checkpoint changed")
        checks.extend(row["checks"].values())
    if not checks or not all(checks):
        raise ValueError("Missing or failed frame assertions")
    return {"sha256": sha, "artifact": str(rom), "evidence": str(evidence),
            "assertions": len(checks), "sources": build["sources"],
            "trace_sha256": record["trace_sha256"],
            "script_sha256": trace["script_sha256"], "title": inspection["title"]}


def load(project, info):
    root = directory(project)
    path = root / "last-tested.json"
    if not os.path.lexists(path):
        return None
    try:
        return validate(root, info, json.loads(read_file(path, 2048), object_pairs_hook=unique))
    except (KeyError, TypeError, RecursionError, AttributeError) as exc:
        raise ValueError("Malformed local test evidence") from exc


def remember(project, info, built, result):
    root = directory(project)
    evidence = Path(result["evidence"])
    record = {"project_id": info["id"], "sha256": built["sha256"], "run": evidence.name,
              "trace_sha256": digest(read_file(evidence / "trace.json", 1024 * 1024))}
    # Serialize just the commit. Last successful completion wins.
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        if project_info.load(project) != info:
            raise ValueError("Project metadata changed during testing")
        validate(root, info, record)
        target = root / "last-tested.json"
        if os.path.lexists(target) and not stat.S_ISREG(target.lstat().st_mode):
            raise ValueError("Refusing redirected last-tested record")
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            draft = Path(tmp) / "record"
            draft.write_text(json.dumps(record) + "\n")
            os.replace(draft, target)
    finally:
        os.close(fd)
