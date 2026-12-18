"""Prepare two fresh local demo projects and rehearse their tested builds offline."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from dataclasses import asdict
import sys
from tempfile import mkdtemp

if __package__:
    from . import readiness, rehearsal, restart_mock, sdk
    from .compare_c import REFERENCE as ORBIT
    from .mister_mock import BASELINE as REEF, Review, Receipt
    from .replay import sha
else:
    import readiness, rehearsal, restart_mock, sdk
    from compare_c import REFERENCE as ORBIT
    from mister_mock import BASELINE as REEF, Review, Receipt
    from replay import sha

KIT, read_file = sdk.KIT, sdk.read_file
GAMES = {"reef": REEF, "orbit": ORBIT}


def simulations(rows, digest):
    if [r["fault"] for r in rows] != list(restart_mock.EXPECTED):
        raise ValueError("Missing or reordered simulations")
    operations, targets = set(), set()
    for row in rows:
        review = row["inspection"]["review"]
        op, target = review["operation"], review["target"]
        fault = row["fault"]
        state, readback, writes = restart_mock.EXPECTED[fault]
        expected = Review(op, target, digest, f"games/SNES/{digest}.sfc")
        receipt = Receipt(expected, transfer=state, readback=readback)
        if (not re.fullmatch("[a-f0-9]{32}", op) or op in operations
                or not re.fullmatch("mock-[a-f0-9]{32}", target) or target in targets
                or row["simulation"] is not True or row["inspection"]["received"] is not True
                or row["inspection"] != asdict(receipt)
                or type(row["simulated_writes"]) is not int or type(row["writer_exit"]) is not int
                or row["simulated_writes"] != writes
                or row["writer_exit"] != (0 if fault == "none" else restart_mock.CRASH)):
            raise ValueError("Inconsistent simulated outcome")
        operations.add(op)
        targets.add(target)


def sound(trace):
    data = trace.get("audio")
    if (not data or any(type(data[k]) is not int or data[k] <= 0
                        for k in ("peak", "rate", "stereo_frames"))
            or not re.fullmatch("[0-9a-f]{64}", data["sha256"])):
        raise ValueError("Missing or silent reference audio")
    return data


def local_run(parent, name):
    if not re.fullmatch("tmp[a-zA-Z0-9_-]{1,64}", name):
        raise ValueError("Invalid run name")
    path = parent / name
    if path.resolve() != path:
        raise ValueError("Redirected run")
    return path


def bind_runtime(trace, core, binaries):
    """Require one host and one binary per pinned core across the entire pair."""
    hashes = trace["binary_sha256"]
    if (trace["core"] != core or trace["core_revision"] != readiness.PINS[core]
            or set(hashes) != {"core.dylib", Path(readiness.cores[core]).name}):
        raise ValueError("Unexpected replay runtime")
    for name, digest in hashes.items():
        if (not re.fullmatch("[0-9a-f]{64}", digest)
                or binaries.setdefault(name, digest) != digest):
            raise ValueError("Inconsistent replay binary")


def inspect_game(project, name, record, both, binaries):
    digest = GAMES[name]
    root = KIT / "artifacts" / digest
    folder = local_run(root / "rehearsals", record["run"])
    raw = read_file(folder / "verification.json", 1024*1024)
    if sha(raw) != record["manifest_sha256"]:
        raise ValueError("Changed rehearsal manifest")
    report = json.loads(raw)
    current = sdk.status(project)
    last = current["last_tested"]
    if (not last or last["sha256"] != digest or not current["sources_match"]
            or not current["default_script_matches"] or report["sha256"] != digest
            or report["project_id"] != current["project"]["id"]
            or report["selected_run"] != Path(last["evidence"]).name
            or report["selected_trace_sha256"] != last["trace_sha256"]
            or report["assertions"] != last["assertions"]
            or report["script_sha256"] != last["script_sha256"]
            or report["simulation"] is not True or report["hardware"] != "untested"
            or [r["core"] for r in report["runs"]] != (["bsnes", "snes9x"] if both else ["bsnes"])
            or sha(read_file(folder / "index.html", 32*1024*1024)) != report["html_sha256"]):
        raise ValueError(f"Changed {name} project, selection or report")
    simulations(report["simulations"], digest)
    rom = sdk.preview_bytes(last)
    route = read_file(KIT / "examples" / (name + "-route.json"), 65536)
    selected = read_file(Path(last["evidence"]) / "trace.json", 1024*1024)
    if sha(selected) != last["trace_sha256"] or sha(route) != last["script_sha256"]:
        raise ValueError("Changed selection or reference script")
    reference = json.loads(selected)
    bind_runtime(reference, "bsnes", binaries)
    runs = [r["run"] for r in report["runs"]] + [report["selected_run"]]
    if len(set(runs)) != len(runs):
        raise ValueError("Reused replay evidence")
    audio = {}
    for run in report["runs"]:
        core = run["core"]
        evidence = local_run(root / "replays", run["run"])
        result = dict(ok=True, rom_sha256=digest, evidence=str(evidence))
        actual, _ = rehearsal.validate_run(core, rom, route, reference["trace"], result)
        data = read_file(evidence / "trace.json", 1024*1024)
        if actual != run or sha(data) != run["trace_sha256"]:
            raise ValueError("Changed replay")
        trace = json.loads(data)
        bind_runtime(trace, core, binaries)
        audio[core] = sound(trace)
    if sound(reference) != audio["bsnes"]:
        raise ValueError("Primary replay sound changed")
    return dict(project=str(project), project_id=report["project_id"], artifact=last["artifact"],
                sha256=digest, report=str(folder / "index.html"), audio=audio,
                report_sha256=report["html_sha256"], assertions=report["assertions"],
                replay=report["runs"])


def recheck(token):
    if not re.fullmatch(r"bench-[a-zA-Z0-9_-]{1,64}\.[0-9a-f]{64}", token):
        raise ValueError("Expected the original bench token")
    name, digest = token.split(".")
    root = KIT / "build" / name
    if root.resolve() != root:
        raise ValueError("Redirected bench")
    raw = read_file(root / "bench.json", 4096)
    if sha(raw) != digest:
        raise ValueError("Bench record changed")
    record = json.loads(raw)
    if (type(record["schema"]) is not int or record["schema"] != 1
            or type(record["both"]) is not bool or set(record["games"]) != set(GAMES)):
        raise ValueError("Unexpected bench record")
    binaries = {}
    games = {key: inspect_game(root / key, key, record["games"][key], record["both"], binaries)
             for key in GAMES}
    return dict(simulation=True, hardware="untested", token=token, games=games)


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
    manifest = read_file(path.with_name("verification.json"), 1024*1024)
    if json.loads(manifest) != {k: v for k, v in report.items() if k not in ("ok", "report")}:
        raise ValueError("Rehearsal manifest changed")
    return dict(run=path.parent.name, manifest_sha256=sha(manifest))


def prepare(both):
    parent = KIT / "build"
    if parent.resolve() != parent:
        raise ValueError("Redirected workspace")
    parent.mkdir(exist_ok=True)
    root = Path(mkdtemp(prefix="bench-", dir=parent))
    reports = {}
    for name, digest in GAMES.items():
        project = root / name
        sdk.new_project(project, name)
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
        reports[name] = validate(test, report, route, digest, both)
    raw = json.dumps(dict(schema=1, both=both, games=reports), indent=2).encode()
    with (root / "bench.json").open("xb") as output:
        output.write(raw)
    return recheck(root.name + "." + sha(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--both", action="store_true", help="also run personal noncommercial Snes9x")
    options.add_argument("--check", metavar="TOKEN", help="read back a previous local rehearsal")
    args = parser.parse_args()
    try:
        print(json.dumps(recheck(args.check) if args.check is not None else prepare(args.both), indent=2))
    except (ValueError, OSError, KeyError, TypeError, RecursionError, RuntimeError,
            subprocess.SubprocessError) as exc:
        parser.error(str(exc))
