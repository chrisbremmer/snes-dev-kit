"""Local command line for trusted, source-built ca65 starter games."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import stat
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

if __package__:
    from . import project_info
    from .cartridge import MAX_ROM_SIZE, inspect_rom
else:
    import project_info
    from cartridge import MAX_ROM_SIZE, inspect_rom

KIT = Path(__file__).resolve().parents[1]
CC65 = KIT / "toolchains/cc65"
REVISION = "02647328e9d19ca765c3b209f619b0320335f2f0"
TEMPLATES = {'reef': KIT / 'examples', 'orbit': KIT / 'examples/orbit'}
SOURCES = ("game.s", "sound.inc", "art.py", "lorom.cfg")
SHARED = ("graphics.py", "runtime.inc")


def read_file(path, limit):
    """Read a regular leaf under trusted parent directories."""
    expected = path.lstat()
    if not stat.S_ISREG(expected.st_mode):
        raise ValueError(f"Expected a regular file: {path}")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        opened = os.fstat(fd)
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(expected, opened):
            raise ValueError(f"File changed while opening: {path}")
        data = source.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path.name} exceeds {limit} bytes")
    return data


def run(args, directory):
    result = subprocess.run(args, cwd=directory, timeout=30, stdin=subprocess.DEVNULL,
                            capture_output=True,
                            env={"PATH": os.defpath, "LC_ALL": "C"})
    message = (result.stdout or result.stderr).decode("utf-8", "replace").strip()
    if result.returncode:
        detail = message[-2048:] or f"exit {result.returncode}"
        raise ValueError(f"{Path(args[0]).name} {' '.join(args[1:])} failed: {detail}")
    return message


def doctor():
    if not (CC65 / ".git").is_dir() or run(["git", "rev-parse", "HEAD"], CC65) != REVISION:
        raise ValueError("Missing or unexpected cc65 checkout. See tools/setup.sh")
    run(["git", "diff", "--quiet", "HEAD", "--"], CC65)
    versions = {}
    for name in ("ca65", "ld65"):
        binary = CC65 / "bin" / name
        data = read_file(binary, 32 * 1024 * 1024)
        version = run([binary, "-V"], CC65)
        if not version.startswith(name + " ") or ("Git " + REVISION[:7]) not in version:
            raise ValueError(f"Unexpected {name} version. Rebuild in a clean toolchain")
        versions[name] = {"version": version, "sha256": hashlib.sha256(data).hexdigest()}
    return {"cc65": REVISION, "tools": versions, "python": platform.python_version(),
            "system": platform.system(), "machine": platform.machine()}


def project_sources(project):
    if project.is_symlink() or not project.is_dir():
        raise ValueError("Choose a regular project directory")
    files = {name: read_file(project / name, 1024 * 1024) for name in SOURCES}
    # Only the in-tree Orbit template shares its parent's sources. Independent
    # games carry a complete snapshot, or neither file for legacy projects.
    root = project.resolve()
    shared = KIT / "examples" if root == TEMPLATES["orbit"] else project
    if root in TEMPLATES.values() or any(os.path.lexists(project / name) for name in SHARED):
        files.update({name: read_file(shared / name, 1024 * 1024) for name in SHARED})
    return files


def new_project(project, template="reef"):
    files = project_sources(TEMPLATES[template])
    script = read_file(KIT / "examples/pause.json", 65536)
    info = project_info.create(template)
    project.mkdir()
    (project / "snes.json").write_text(json.dumps(info, indent=2) + "\n")
    (project / "playtest.json").write_bytes(script)
    for name, data in files.items():
        (project / name).write_bytes(data)
    (project / ".gitignore").write_text("/build/\n*.sfc\n*.srm\n*.sav\n__pycache__/\n")
    return {"template": template, "project": str(project.resolve()), "sources": list(files),
            "script": "playtest.json", "metadata": info}


def publish(directory, name, data):
    # Link a completed file on the same filesystem. Concurrent builders cannot
    # replace each other's output, even if they finish at the same instant.
    with TemporaryDirectory(dir=directory) as staging:
        draft = Path(staging) / "draft"
        draft.write_bytes(data)
        draft.chmod(0o444)
        target = directory / name
        try:
            os.link(draft, target)
        except FileExistsError:
            if read_file(target, len(data)) != data:
                raise ValueError(f"Existing artifact differs: {target}")
        return target


def linker_usage(map_text):
    """Account for actual occupied bytes, including trailing $ff asset data."""
    _, marker, segments = map_text.partition("Segment list:\n")
    rows = segments.split("\n\n", 1)[0].splitlines()[3:]
    if not marker or len(rows) != 2:
        raise ValueError("Expected exactly two linked segments")
    code = rows[0].split()
    header = rows[1].split()
    if (len(code) != 5 or code[:2] != ["CODE", "008000"] or
            header[:4] != ["HEADER", "00FFC0", "00FFFF", "000040"]):
        raise ValueError("Expected CODE at $8000 and HEADER at $FFC0")
    used = int(code[3], 16)
    capacity = 0xFFC0 - 0x8000
    if not 0 < used <= capacity or 0x8000 + used - 1 != int(code[2], 16):
        raise ValueError("Unexpected CODE size or address range")
    return {"code_bytes": used, "remaining_bytes": capacity - used, "header_bytes": 64}


def compile_rom(work, files):
    for name, data in files.items():
        (work / name).write_bytes(data)
    run([sys.executable, "-I", "-B", "-c",
         "import runpy, sys; sys.path.insert(0, '.'); runpy.run_path('art.py', run_name='__main__')",
         "."], work)
    run([CC65 / "bin/ca65", "-o", "game.o", "game.s"], work)
    run([CC65 / "bin/ld65", "-C", "lorom.cfg", "-m", "game.map", "-o", "game.bin", "game.o"], work)
    image = bytearray(read_file(work / "game.bin", 32768))
    if len(image) != 32768 or image[0x7fdc:0x7fe0] != b"\xff\xff\0\0":
        raise ValueError("Expected a 32 KiB image with checksum placeholders")
    checksum = sum(image) & 65535
    struct.pack_into("<HH", image, 0x7fdc, checksum ^ 65535, checksum)
    return bytes(image), linker_usage(read_file(work / "game.map", 1024 * 1024).decode())


def build(project):
    files = project_sources(project)
    toolchain = doctor()
    out = project.resolve() / "build"
    out.mkdir(exist_ok=True)
    if out.is_symlink():
        raise ValueError("Refusing symlinked build directory")
    with TemporaryDirectory() as a, TemporaryDirectory() as b:
        data, usage = compile_rom(Path(a), files)
        if (data, usage) != compile_rom(Path(b), files):
            raise ValueError("Independent builds differ")
    report = inspect_rom(data)
    digest = report["sha256"]
    sources = {name: hashlib.sha256(src).hexdigest() for name, src in files.items()}
    artifact = publish(out, digest + ".sfc", data)
    return {"sha256": digest, "artifact": str(artifact), "inspection": report, "linker": usage,
            "toolchain": toolchain, "sources": sources}


def test_project(project, script):
    if __package__:
        from .replay import replay
    else:
        from replay import replay
    info = project_info.load(project)
    built = build(project)
    if info:
        built["project_id"] = info["id"]
    result = replay(Path(built["artifact"]), script or project / "playtest.json",
                    expected_sha256=built["sha256"], require_checks=True, build_report=built)
    if info and result["ok"]:
        if __package__:
            from .last_tested import remember
        else:
            from last_tested import remember
        remember(project, info, built, result)
    return {**built, "replay": result}


def status(project, compare=True):
    if __package__:
        from .last_tested import load, digest
    else:
        from last_tested import load, digest
    info = project_info.load(project)
    last = load(project, info)
    report = {"project": info, "last_tested": last, "sources_match": None,
              "default_script_matches": None}
    if compare and last:
        try:
            current = {k: digest(v) for k, v in project_sources(project).items()}
            report["sources_match"] = current == last["sources"]
        except (ValueError, OSError):
            report["sources_match"] = False
        try:
            script = read_file(project / "playtest.json", 65536)
            report["default_script_matches"] = digest(script) == last["script_sha256"]
        except (ValueError, OSError):
            report["default_script_matches"] = False
    return report


def checked_build(project, script):
    # Each process can boot only one core. Run the test in a fresh interpreter
    # and keep the preview process free to boot the same bytes at the title.
    cmd = [sys.executable, str(KIT / "tools/sdk.py"), "test", str(project.absolute())]
    if script:
        cmd.extend(["--script", str(script.absolute())])
    child = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if child.returncode not in (0, 1) or not child.stdout.strip():
        raise ValueError("Playtest process failed before returning a report")
    report = json.loads(child.stdout)
    if child.returncode or not report["ok"]:
        raise ValueError(report.get("error", "Playtest failed") +
                         " " + report.get("replay", {}).get("evidence", ""))
    replay = report["replay"]
    if not replay["ok"] or not replay["assertions"] or replay["rom_sha256"] != report["sha256"]:
        raise ValueError("Playtest did not verify this build")
    return report


def preview_bytes(built):
    rom = read_file(Path(built["artifact"]), 32768)
    if hashlib.sha256(rom).hexdigest() != built["sha256"]:
        raise ValueError("Artifact changed before preview")
    return rom


def play(project, check, script, reopen=False):
    if __package__:
        from .preview import Emulator, serve
    else:
        from preview import Emulator, serve
    info = project_info.load(project)
    if reopen:
        record = status(project, compare=False)
        if not record["last_tested"]:
            raise ValueError("No tested build. Run sdk.py test on a generated project first.")
        built = {**record["last_tested"], "reopened": True}
    else:
        built = checked_build(project, script) if check or script else build(project)
    game = Emulator("bsnes", preview_bytes(built))
    if info:
        game.info["project"] = info
    game.info["reopened"] = reopen

    def ready(url):
        print(json.dumps({"schema": 1, "ok": True, **built, "url": url}), flush=True)

    serve(game, ready=ready)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    diag = commands.add_parser("doctor", help="check the local assembly toolchain")
    diag.add_argument("--play", action="store_true", help="also check preview dependencies")
    commands.add_parser("status", help="show project and last tested build").add_argument("directory", type=Path)
    commands.add_parser("reopen", help="play the last passing ROM without rebuilding").add_argument("directory", type=Path)
    rehearsal = commands.add_parser("rehearse", help="replay the last pass and simulate SD recovery")
    rehearsal.add_argument("directory", type=Path)
    rehearsal.add_argument("--both", action="store_true", help="also run personal noncommercial Snes9x")
    projects = commands.add_parser("projects", help="list or inspect explicitly selected games")
    projects.add_argument("directories", nargs="+")
    projects.add_argument("--id", help="inspect one listed project ID")
    new = commands.add_parser("new", help="create an editable starter game")
    new.add_argument("directory", type=Path)
    new.add_argument("--template", choices=TEMPLATES, default="reef")
    commands.add_parser("build", help="execute trusted project source twice").add_argument("directory", type=Path)
    commands.add_parser("inspect", help="validate a headerless ROM").add_argument("file", type=Path)
    for name, help_text in [("test", "build and run a controller script"),
                            ("play", "build and start a private browser preview")]:
        action = commands.add_parser(name, help=help_text)
        action.add_argument("directory", type=Path)
        action.add_argument("--script", type=Path, help="override playtest.json and require checks")
        if name == "play":
            action.add_argument("--check", action="store_true", help="require playtest before preview")
    args = parser.parse_args()
    try:
        if args.command == "doctor":
            result = doctor()
            if args.play:
                if __package__:
                    from . import readiness
                else:
                    import readiness
                result.update(readiness.check())
                if not result["ready"]:
                    print(json.dumps({"schema": 1, "ok": False, **result,
                                      "error": "Check preview dependencies"}))
                    return 1
        elif args.command == "projects":
            if __package__:
                from .catalog import Catalog
            else:
                from catalog import Catalog
            try:
                catalog = Catalog(args.directories)
                result = catalog.list_projects() if args.id is None else catalog.inspect_project(args.id)
            except (OSError, ValueError, RuntimeError) as exc:
                raise ValueError("Check project folders, IDs and local evidence") from exc
        elif args.command == "rehearse":
            if __package__:
                from .rehearsal import rehearse
            else:
                from rehearsal import rehearse
            result = rehearse(args.directory, args.both)
        elif args.command == "status":
            result = status(args.directory)
        elif args.command == "reopen":
            play(args.directory, False, None, reopen=True)
            return 0
        elif args.command == "new":
            result = new_project(args.directory, args.template)
        elif args.command == "build":
            result = build(args.directory)
        elif args.command == "test":
            result = test_project(args.directory, args.script)
            if not result["replay"]["ok"]:
                print(json.dumps({"schema": 1, "ok": False, **result,
                                  "error": result["replay"]["error"]}))
                return 1
        elif args.command == "play":
            play(args.directory, args.check, args.script)
            return 0
        else:
            result = inspect_rom(read_file(args.file, MAX_ROM_SIZE))
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"schema": 1, "ok": False, "error": str(exc)}))
        return 1
    print(json.dumps({"schema": 1, "ok": True, **result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
