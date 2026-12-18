"""Replay bounded JSON controller steps against one trusted starter ROM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import zlib

if __package__:
    from .emulation import Emulator, ROOT, VIDEO_SIZE, cores, png
    from .sdk import inspect_rom, read_file
else:
    from emulation import Emulator, ROOT, VIDEO_SIZE, cores, png
    from sdk import inspect_rom, read_file

BUTTONS = ("b", "y", "select", "start", "up", "down", "left", "right", "a", "x", "l", "r")
CHECKS = {"same_as", "different_from", "png_sha256"}
FIELDS = {"label", "frames", "buttons"} | CHECKS
MAX_SCRIPT = 65536


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def parse_script(data):
    if len(data) > MAX_SCRIPT:
        raise ValueError("Script exceeds 64 KiB")
    try:
        document = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    except RecursionError as error:
        raise ValueError("Excessive JSON nesting") from error
    if (not isinstance(document, dict) or set(document) != {"schema", "steps"}
            or type(document["schema"]) is not int or document["schema"] != 1):
        raise ValueError("Expected schema 1 and steps")
    steps = document["steps"]
    if not isinstance(steps, list) or not 1 <= len(steps) <= 64:
        raise ValueError("Expected 1 to 64 steps")
    seen = set()
    total = 0
    for index, step in enumerate(steps, 1):
        if not isinstance(step, dict) or set(step) - FIELDS:
            raise ValueError(f"Invalid step or unknown field at {index}")
        label = step.get("label")
        if (not isinstance(label, str) or not re.fullmatch("[a-z][a-z0-9_-]{0,31}", label)
                or label in seen):
            raise ValueError(f"Invalid or repeated label at step {index}")
        frames = step.get("frames")
        if type(frames) is not int or not 1 <= frames <= 600:
            raise ValueError(f"Expected 1 to 600 frames at {label}")
        total += frames
        if total > 3600:
            raise ValueError("Exceeded 3600 frames")
        buttons = step.get("buttons", [])
        if (not isinstance(buttons, list) or any(b not in BUTTONS for b in buttons)
                or len(buttons) != len(set(buttons))
                or {"up", "down"} <= set(buttons) or {"left", "right"} <= set(buttons)):
            raise ValueError(f"Invalid buttons at {label}")
        refs = step.keys() & {"same_as", "different_from"}
        if len(refs) > 1 or any(not isinstance(step[k], str) or step[k] not in seen for k in refs):
            raise ValueError(f"Expected one earlier frame reference at {label}")
        if "png_sha256" in step and (not isinstance(step["png_sha256"], str)
                                    or not re.fullmatch("[a-f0-9]{64}", step["png_sha256"])):
            raise ValueError(f"Invalid PNG digest at {label}")
        seen.add(label)
    return steps


def mask(step):
    return sum(1 << BUTTONS.index(button) for button in step.get("buttons", []))


def checkpoint(index, step, digest, hashes):
    checks = {}
    if "same_as" in step:
        checks["same_as"] = digest == hashes[step["same_as"]]
    if "different_from" in step:
        checks["different_from"] = digest != hashes[step["different_from"]]
    if "png_sha256" in step:
        checks["png_sha256"] = digest == step["png_sha256"]
    hashes[step["label"]] = digest
    return dict(label=step["label"], frames=step["frames"], pad=mask(step),
                file=f"{index:02}.png", png_sha256=digest, checks=checks)


def capture(machine, steps, folder, trace):
    hashes = {}
    pcm = hashlib.sha256()
    frames = peak = 0
    for index, step in enumerate(steps, 1):
        pad = mask(step)
        for _ in range(step["frames"]):
            raw = machine.step(pad)
            if len(raw) < VIDEO_SIZE:
                raise ValueError(f"Missing video frame at step {index}")
            audio = raw[VIDEO_SIZE:]
            if len(audio) % 4:
                raise ValueError("Incomplete stereo frame")
            if audio:
                pcm.update(audio)
                frames += len(audio) // 4
                peak = max(peak, max(map(abs, memoryview(audio).cast("h"))))
        image, _ = png(raw)
        filename = f"{index:02}.png"
        (folder / filename).write_bytes(image)
        digest = sha(image)
        row = checkpoint(index, step, digest, hashes)
        trace.append(row)
        if not all(row["checks"].values()):
            raise ValueError(f"Frame assertion failed at {row['label']}")
    if frames:
        return dict(rate=machine.rate, stereo_frames=frames, peak=peak, sha256=pcm.hexdigest())
    return None


def replay(path, script, *, expected_sha256=None, require_checks=False, build_report=None, core_name="bsnes"):
    data = read_file(script, MAX_SCRIPT)
    steps = parse_script(data)
    if require_checks and not any(step.keys() & CHECKS for step in steps):
        raise ValueError("Playtest requires at least one frame assertion")
    rom = read_file(path, 32768)
    digest = inspect_rom(rom)["sha256"]
    if expected_sha256 is not None and expected_sha256 != digest:
        raise ValueError("ROM SHA-256 differs from expected build")
    if build_report is not None and build_report.get("sha256") != digest:
        raise ValueError("Build report does not match replay ROM")
    core = ROOT / "toolchains" / cores[core_name]
    binaries = [core, ROOT / "build/core.dylib"]
    report = {
        "schema": 1, "command": sys.argv, "platform": platform.platform(),
        "python": platform.python_version(), "zlib": zlib.ZLIB_RUNTIME_VERSION,
        "core": core_name, "core_revision": subprocess.check_output(
            ["git", "-C", str(core.parent), "rev-parse", "HEAD"], text=True, timeout=5).strip(),
        "binary_sha256": {p.name: sha(p.read_bytes()) for p in binaries},
        "source_sha256": {name: sha((ROOT / "tools" / name).read_bytes())
                          for name in ("replay.py", "emulation.py", "cartridge.py", "sdk.py")},
        "rom_sha256": digest, "script_sha256": sha(data), "trace": [], "passed": False,
    }
    if build_report is not None:
        report["build"] = dict(build_report, artifact="game.sfc")
    parent = ROOT / "artifacts" / digest / "replays"
    if parent.resolve() != parent:
        raise ValueError("Refusing redirected replay directory")
    parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=parent))
    (folder / "script.json").write_bytes(data)
    (folder / "game.sfc").write_bytes(rom)
    try:
        report["audio"] = capture(Emulator(core_name, rom), steps, folder, report["trace"])
        for row in report["trace"]:
            if sha(read_file(folder / row["file"], 256 * 1024)) != row["png_sha256"]:
                raise ValueError("Archived frame differs from capture")
        if (read_file(folder / "game.sfc", 32768) != rom
                or read_file(folder / "script.json", MAX_SCRIPT) != data):
            raise ValueError("Archived replay inputs changed")
        report["passed"] = True
    except (RuntimeError, ValueError, OSError) as error:
        report["error"] = str(error)
    finally:
        (folder / "trace.json").write_text(json.dumps(report, indent=2) + "\n")
    result = {"ok": report["passed"], "rom_sha256": digest, "evidence": str(folder),
              "assertions": sum(len(row["checks"]) for row in report["trace"])}
    if "error" in report:
        result["error"] = report["error"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("script", type=Path)
    parser.add_argument("--core", choices=cores, default="bsnes",
                        help="Snes9x is for personal noncommercial use")
    args = parser.parse_args()
    try:
        result = replay(args.rom, args.script, core_name=args.core)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        result = {"ok": False, "error": str(error)}
    print(json.dumps({"schema": 1, **result}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    # Some native cores print diagnostics to stdout. Keep CLI JSON separate.
    with os.fdopen(os.dup(1), "w") as output:
        os.dup2(2, 1)
        sys.stdout = output
        sys.exit(main())
