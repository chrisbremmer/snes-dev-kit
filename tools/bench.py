"""Prepare two fresh local demo projects and rehearse their tested builds offline."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp

from sdk import KIT, new_project, read_file
from mister_mock import BASELINE as REEF
from compare_c import REFERENCE as ORBIT
from replay import sha


def validate(test, report, route, digest, both):
    replay = test["replay"]
    evidence = Path(replay["evidence"])
    root = KIT / "artifacts" / digest
    path = Path(report["report"])
    if (report["simulation"] is not True or report["hardware"] != "untested"
            or report["project_id"] != test["project_id"]
            or replay["ok"] is not True or replay["rom_sha256"] != digest
            or evidence.parent != root / "replays" or evidence.resolve() != evidence
            or report["selected_run"] != evidence.name
            or report["selected_trace_sha256"] != sha(read_file(evidence / "trace.json", 1024*1024))
            or report["assertions"] != replay["assertions"] or not replay["assertions"]
            or report["sources_match"] is not True or report["default_script_matches"] is not True
            or report["script_sha256"] != sha(route)
            or [r["core"] for r in report["runs"]] != (["bsnes", "snes9x"] if both else ["bsnes"])
            or path.name != "index.html" or path.parent.parent != root / "rehearsals"
            or path.resolve() != path or sha(read_file(path, 32*1024*1024)) != report["html_sha256"]):
        raise ValueError("Inconsistent rehearsal")
    manifest = json.loads(read_file(path.with_name("verification.json"), 1024*1024))
    if manifest != {k: v for k, v in report.items() if k not in ("ok", "report")}:
        raise ValueError("Rehearsal manifest changed")


def prepare(both):
    parent = KIT / "build"
    if parent.resolve() != parent:
        raise ValueError("Redirected workspace")
    parent.mkdir(exist_ok=True)
    root = Path(mkdtemp(prefix="bench-", dir=parent))
    reports = {}
    for name, digest in (("reef", REEF), ("orbit", ORBIT)):
        project = root / name
        new_project(project, name)
        route = read_file(KIT / "examples" / (name + "-route.json"), 65536)
        (project / "playtest.json").write_bytes(route)
        for command in ("test", "rehearse"):
            args = [sys.executable, KIT / "tools/sdk.py", command, project]
            if both and command == "rehearse":
                args.append("--both")
            result = subprocess.run(args, cwd=root, stdout=subprocess.PIPE, timeout=300)
            if result.returncode:
                raise ValueError(f"{name} {command} failed in {root}: {result.stdout[-500:]!r}")
            report = json.loads(result.stdout)
            if report["ok"] is not True or report["sha256"] != digest:
                raise ValueError(f"Unexpected {name} build in {root}")
            if command == "test":
                test = report
        validate(test, report, route, digest, both)
        reports[name] = dict(project=str(project), sha256=digest, report=report["report"],
                             report_sha256=report["html_sha256"], assertions=report["assertions"],
                             replay=report["runs"])
    return dict(simulation=True, hardware="untested", games=reports)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--both", action="store_true", help="also run personal noncommercial Snes9x")
    print(json.dumps(prepare(parser.parse_args().both), indent=2))
