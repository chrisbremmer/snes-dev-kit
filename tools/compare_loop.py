"""Compare Orbit Drop assembly with a guarded cc65 physics routine."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

if __package__:
    from . import sdk, orbit_check
    from .compare_c import COMPILER, REFERENCE, ROUTE, sha
else:
    import sdk, orbit_check
    from compare_c import COMPILER, REFERENCE, ROUTE, sha

FLAGS = ["-t", "none", "-O", "-o", "loop.s", "loop.c"]
LISTING = "b4500afaa7ef3bcb32f0b575dfdd5cafb218791f40eadff7284f97ea3128b2fc"
CANDIDATE = "4ecc6756d702e5c00433226938a06022d9ad5b9a7d7704e4e5563eb2ecdba052"
CALL = b"""    sep #$10
    jsr _physics
    rep #$10
    cmp #0
    beq @done
    cmp #2
    beq @loss
    lda score
    dec a
    asl
    tay
    ldx chime,y
    stz beat
    bra @sound
@loss:
    ldx #190
@sound:
    stx $2141
    lda #1
    sta $2140
    rts

"""
# A missed VBlank sample latches forced blank, making a failure visible in playback.
GUARD = b"""    jsr draw
    bit $4212
    bmi @on_time
    lda #$80
    sta $2100
@late:
    bra @late
@on_time:
"""


def replace_once(data, old, new):
    if data.count(old) != 1:
        raise ValueError("Unexpected Orbit source structure")
    return data.replace(old, new)


def variant(files, listing):
    if sha(listing) != LISTING:
        raise ValueError("Review generated instructions before changing physics")
    game = replace_once(files["game.s"], b"px = 0\n", b"px = 2\n")
    begin = game.index(b"    lda held\n")
    end = game.index(b"draw:\n", begin)
    game = game[:begin] + CALL + game[end:] + b'\n.include "loop.s"\n'
    runtime = replace_once(files["runtime.inc"], b"    jsr draw\n", GUARD)
    return {**files, "game.s": game, "runtime.inc": runtime, "loop.s": listing}


def compile_pair(files, source):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "loop.c").write_bytes(source)
        sdk.run([COMPILER, *FLAGS], work)
        listing = sdk.read_file(work / "loop.s", 65536)
        pair = {}
        for key, inputs in [("assembly", files), ("hybrid", variant(files, listing))]:
            folder = work / key
            folder.mkdir()
            pair[key] = sdk.compile_rom(folder, inputs)
        return pair, listing


# Exact edges and the next reachable positions outside them, then both walls.
EDGES = [(170, False), (172, True), (196, True), (198, False), (240, False), (0, False)]


def route():
    steps = list(ROUTE)
    for x, _ in EDGES:
        duration = 70 if x in (0, 240) else (x - 120) // 2
        steps.extend([(f"reset{x}", 4, 4), (f"start{x}", 8, 3),
                      (f"move{x}", 128 if x else 64, duration),
                      (f"edge{x}", 0, 94 - duration)])
    return steps


def capture(core, path, folder):
    # Dedicated one-core subprocess. Keep the standard assertions and add
    # labels for this experiment without editing the starter replay.
    check = orbit_check.check

    def check_edges(frames):
        check(frames)
        for x, caught in EDGES:
            frame = frames[f"edge{x}"]
            if orbit_check.ship_x(frame) != x + 5:
                raise ValueError(f"Wrong final position at {x}")
            if caught:
                if frame[:160*512] == frames["loss"][:160*512]:
                    raise ValueError(f"Unexpected loss at {x}")
            else:
                orbit_check.terminal(frame, "loss")

    orbit_check.ROUTE = route()
    orbit_check.check = check_edges
    orbit_check.capture(core, path, folder, retain_pcm=True)


def playback(core, path, folder):
    with tempfile.TemporaryDirectory() as cwd:
        sdk.run([sys.executable, Path(__file__).resolve(), "--capture", core, path, folder], Path(cwd))
    report = json.loads((folder / "trace.json").read_text())
    if (report["passed"] is not True or report["core"] != core
            or report["rom_sha256"] != sha(path.read_bytes())
            or (folder / "orbit.sfc").read_bytes() != path.read_bytes()
            or [(r["scene"], r["pad"], r["frames"]) for r in report["trace"]] != route()):
        raise ValueError("Inconsistent playback evidence")
    for row in report["trace"]:
        if sha((folder / (row["scene"] + ".png")).read_bytes()) != row["png_sha256"]:
            raise ValueError("Checkpoint image changed")
    pcm = sdk.read_file(folder / "audio.pcm", 10 * 1024 * 1024)
    if sha(pcm) != report["pcm_sha256"] or len(pcm) != report["stereo_frames"] * 4:
        raise ValueError("PCM evidence changed")
    return report, pcm


def compare_audio(base, hybrid):
    left, right = [memoryview(pcm).cast("h") for _, pcm in (base, hybrid)]
    first = None
    count = 0
    for index, (a, b) in enumerate(zip(left, right)):
        if a != b:
            count += 1
            if first is None:
                first = index // 2
    result = {"first_changed_stereo_frame": first, "different_overlap_samples": count,
              "unpaired_samples": abs(len(left) - len(right))}
    for name, (report, _) in zip(("assembly", "hybrid"), (base, hybrid)):
        result[name] = {k: report[k] for k in ("rate", "peak", "stereo_frames", "pcm_sha256")}
    return result


def compare(both):
    tools = sdk.doctor()
    tools["tools"]["cc65"] = {"version": sdk.run([COMPILER, "-V"], sdk.CC65),
                              "sha256": sha(sdk.read_file(COMPILER, 32 * 1024 * 1024))}
    files = sdk.project_sources(sdk.TEMPLATES["orbit"])
    source = sdk.read_file(sdk.KIT / "experiments/orbit-c/loop.c", 65536)
    pair, listing = compile_pair(files, source)
    if (pair, listing) != compile_pair(files, source):
        raise ValueError("Independent C probe builds differ")
    history = sdk.KIT / "artifacts" / CANDIDATE / "comparisons"
    if history.resolve() != history:
        raise ValueError("Refusing redirected output")
    history.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=history))
    (out / "loop.s").write_bytes(listing)
    report = {"invocation": sys.argv, "compiler_args": FLAGS, "toolchain": tools,
              "sources": {k: sha(v) for k, v in {**files, "loop.c": source}.items()},
              "drivers": {name: sha((sdk.KIT / "tools" / name).read_bytes())
                          for name in ("compare_loop.py", "compare_c.py", "sdk.py", "orbit_check.py", "emulation.py")},
              "listing": sha(listing), "frames": sum(n for _, _, n in route()), "video": {}, "audio": {}}
    for name, expected in [("assembly", REFERENCE), ("hybrid", CANDIDATE)]:
        data, usage = pair[name]
        if sdk.inspect_rom(data)["sha256"] != expected:
            raise ValueError("Unreviewed cartridge bytes")
        (out / (name + ".sfc")).write_bytes(data)
        report[name] = {"sha256": expected, **usage}
    for core in (["bsnes", "snes9x"] if both else ["bsnes"]):
        base, hybrid = [playback(core, out / (key + ".sfc"), out / (key + "-" + core))
                        for key in ("assembly", "hybrid")]
        if any(base[0][k] != hybrid[0][k] for k in ("video_sha256", "trace", "rate")):
            raise ValueError(f"{core} video or checkpoints differ in {out}")
        report["video"][core] = base[0]["video_sha256"]
        report["audio"][core] = compare_audio(base, hybrid)
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    print(out.relative_to(sdk.KIT), report["frames"], report["video"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--both", action="store_true", help="include personal noncommercial Snes9x")
    parser.add_argument("--capture", nargs=3, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.capture:
        core, rom, destination = args.capture
        capture(core, Path(rom), Path(destination))
    else:
        compare(args.both)
