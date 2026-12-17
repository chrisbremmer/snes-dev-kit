"""Read-only selection by ID within an explicit set of trusted local folders."""
from pathlib import Path
import re
import stat

if __package__:
    from . import project_info, sdk
else:
    import project_info
    import sdk


def _directory(path):
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or path.resolve(strict=True) != path:
        raise ValueError("Expected a stable project directory")
    return info.st_dev, info.st_ino


def _summary(last):
    if last is None:
        return None
    if not isinstance(last, dict):
        raise ValueError("Invalid build summary")
    for key in ("sha256", "script_sha256"):
        if not isinstance(last.get(key), str) or not re.fullmatch("[0-9a-f]{64}", last[key]):
            raise ValueError("Invalid build digest")
    title = last.get("title")
    count = last.get("assertions")
    if (not isinstance(title, str) or not re.fullmatch("[ -~]{1,21}", title)
            or not title.strip() or type(count) is not int or not 1 <= count <= 128):
        raise ValueError("Invalid build details")
    # Never forward SDK provenance, commands, source paths or evidence locations.
    return {key: last[key] for key in ("sha256", "title", "assertions", "script_sha256")}


class Catalog:
    """Pin each configured project at startup. Trusted parents must remain stable."""

    def __init__(self, paths):
        if not 1 <= len(paths) <= 16:
            raise ValueError("Expected 1 to 16 project folders")
        self._entries = {}
        seen = set()
        for raw in paths:
            path = Path(raw)
            if not raw or path.is_symlink():
                raise ValueError("Expected an explicit project directory")
            root = path.resolve(strict=True)
            pin = _directory(root)
            info = project_info.load(root)
            if not info or info["id"] in self._entries or pin in seen:
                raise ValueError("Missing or duplicate project identity")
            self._entries[info["id"]] = (root, pin)
            seen.add(pin)

    def _selected(self, identity):
        if not isinstance(identity, str) or identity not in self._entries:
            raise ValueError("Unknown project")
        root, pin = self._entries[identity]
        if _directory(root) != pin:
            raise ValueError("Project folder changed")
        info = project_info.load(root)
        if not info or info["id"] != identity or _directory(root) != pin:
            raise ValueError("Project identity changed")
        return root, info

    def list_projects(self):
        projects = []
        for identity in self._entries:
            _, info = self._selected(identity)
            projects.append({"id": identity, "title": info["title"]})
        return {"schema": 1, "projects": projects}

    def inspect_project(self, identity):
        root, info = self._selected(identity)
        report = sdk.status(root)
        if report["project"] != info or self._selected(identity)[1] != info:
            raise ValueError("Project changed during inspection")
        last = _summary(report["last_tested"])
        result = {"schema": 1, "project": info, "last_tested": last}
        for key in ("sources_match", "default_script_matches"):
            value = report[key]
            if (last is None and value is not None) or (last is not None and type(value) is not bool):
                raise ValueError("Invalid comparison result")
            result[key] = value
        return result
