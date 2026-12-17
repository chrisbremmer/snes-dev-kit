"""Rebuild the reviewed Orbit Drop C probe and compare video within each core."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

if __package__:
    from . import sdk
    from .orbit_check import sha, ROUTE
else:
    import sdk
    from orbit_check import sha, ROUTE

REFERENCE = "7c22da2de8d5104afdbf193f88c229332d407e1892d858de7e330cb767fba0fe"
CANDIDATE = "91f24ef1534d6df43f4f1b6f4caca27bcc745fa39e836bddeb39def8bdbb3066"
# Only this audited output is safe to call with A8 / X16 and no C runtime.
LISTING = "db05d459faab41f320e36da9313b0b50340b69fad2312b7f8f734026fa2ffb40"
COMPILER = sdk.CC65 / "bin/cc65"
FLAGS = ["-t", "none", "-O", "-o", "move.s", "move.c"]


def variant(files, listing):
    if sha(listing) != LISTING:
        raise ValueError("Review generated instructions before changing the C probe")
    before, marker, rest = files["game.s"].partition(b"    lda held\n")
    _, end, after = rest.partition(b"@fall:\n")
    if not marker or not end:
        raise ValueError("Missing Orbit movement block")
    # Compiler directives switch to 6502. Keep the include after all 65816 source.
    game = before + b"    jsr _move\n" + end + after + b'\n.include "move.s"\n'
    return {**files, "game.s": game, "move.s": listing}


def compile_pair(files, source):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "move.c").write_bytes(source)
        sdk.run([COMPILER, *FLAGS], work)
        listing = sdk.read_file(work / "move.s", 65536)
        result = {}
        for key, inputs in [("assembly", files), ("hybrid", variant(files, listing))]:
            folder = work / key
            folder.mkdir()
            rom, usage = sdk.compile_rom(folder, inputs)
            result[key] = (rom, usage)
        return result, listing


def playback(core, path, folder):
    sdk.run([sys.executable, sdk.KIT / "tools/orbit_check.py", core, path, folder], sdk.KIT)
    report = json.loads((folder / "trace.json").read_text())
    if (report["passed"] is not True or report["core"] != core
            or report["rom_sha256"] != sha(path.read_bytes())
            or (folder / "orbit.sfc").read_bytes() != path.read_bytes()
            or [(r["scene"], r["pad"], r["frames"]) for r in report["trace"]] != ROUTE):
        raise ValueError("Inconsistent playback evidence")
    for row in report["trace"]:
        if sha((folder / (row["scene"] + ".png")).read_bytes()) != row["png_sha256"]:
            raise ValueError("Checkpoint image changed")
    return report["video_sha256"], report["trace"]


def compare(both):
    tools = sdk.doctor()
    tools["tools"]["cc65"] = {"version": sdk.run([COMPILER, "-V"], sdk.CC65),
                              "sha256": sha(sdk.read_file(COMPILER, 32 * 1024 * 1024))}
    files = sdk.project_sources(sdk.TEMPLATES["orbit"])
    source = sdk.read_file(sdk.KIT / "experiments/orbit-c/move.c", 65536)
    pair, listing = compile_pair(files, source)
    if (pair, listing) != compile_pair(files, source):
        raise ValueError("Independent C probe builds differ")
    history = sdk.KIT / "artifacts" / CANDIDATE / "comparisons"
    if history.resolve() != history:
        raise ValueError("Refusing redirected output")
    history.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=history))
    (out / "move.s").write_bytes(listing)
    report = {"invocation": sys.argv, "compiler_args": FLAGS, "toolchain": tools,
              "sources": {k: sha(v) for k, v in {**files, "move.c": source}.items()},
              "drivers": {name: sha((sdk.KIT / "tools" / name).read_bytes())
                          for name in ("compare_c.py", "sdk.py", "orbit_check.py", "emulation.py")},
              "listing": sha(listing), "frames": sum(n for _, _, n in ROUTE), "video": {}}
    for name, expected in [("assembly", REFERENCE), ("hybrid", CANDIDATE)]:
        data, usage = pair[name]
        if sdk.inspect_rom(data)["sha256"] != expected:
            raise ValueError("Unreviewed cartridge bytes")
        (out / (name + ".sfc")).write_bytes(data)
        report[name] = {"sha256": expected, **usage}
    for core in (["bsnes", "snes9x"] if both else ["bsnes"]):
        base, hybrid = [playback(core, out / (key + ".sfc"), out / (key + "-" + core))
                        for key in ("assembly", "hybrid")]
        if base != hybrid:
            raise ValueError(f"{core} video or checkpoints differ in {out}")
        report["video"][core] = base[0]
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(out.relative_to(sdk.KIT), report["frames"], report["video"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--both", action="store_true", help="include personal noncommercial Snes9x")
    compare(parser.parse_args().both)
