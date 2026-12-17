"""Exercise both outcomes of Orbit Drop on one native emulator core per process."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import stat
import subprocess
import sys

if __package__:
    from .cartridge import inspect_rom
else:
    from cartridge import inspect_rom

ROOT = Path(__file__).resolve().parents[1]
VIDEO_BYTES = 256 * 224 * 2
# Only controller input and emulator output cross the game boundary.
ROUTE = [
    ("title", 0, 100), ("start", 8, 3), ("loss", 0, 100),
    ("select", 4, 3), ("reset", 0, 10), ("retry", 8, 3),
    ("release", 0, 3), ("pause", 8, 3), ("blocked", 128, 12),
    ("resume", 8, 3), ("right", 128, 32), ("first", 0, 48),
    ("left", 64, 64), ("second", 0, 16),
    ("return", 128, 48), ("win", 0, 44),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pixels(frame):
    if len(frame) < VIDEO_BYTES:
        raise ValueError("Missing complete 256x224 frame")
    return memoryview(frame[:VIDEO_BYTES]).cast("H")


def ship_x(frame):
    screen = pixels(frame)
    xs = [i % 256 for i in range(182 * 256, 202 * 256)
          if screen[i] >> 11 >= 27 and (screen[i] & 2047) < 320 and screen[i] & 31 < 6]
    return min(xs) if xs else None


def read_game(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Expected a regular ROM file")
    with path.open("rb") as source:
        rom = source.read(32769)
    if len(rom) != 32768 or inspect_rom(rom)["title"] != "ORBIT DROP":
        raise ValueError("Expected the 32 KiB ORBIT DROP cartridge")
    return rom


def capture(name, path, out, *, retain_pcm=False):
    if __package__:
        from .emulation import Emulator, cores, png
    else:
        from emulation import Emulator, cores, png

    rom = read_game(path)
    if out.parent.absolute() != out.parent.resolve():
        raise ValueError("Refusing redirected output directory")
    out.mkdir()
    (out / "orbit.sfc").write_bytes(rom)
    binaries = [ROOT / "toolchains" / cores[name], ROOT / "build/core.dylib"]
    revision = subprocess.check_output(
        ["git", "-C", str(binaries[0].parent), "rev-parse", "HEAD"],
        text=True, timeout=5).strip()
    trace = []
    report = {
        "command": sys.argv, "python": platform.python_version(),
        "platform": platform.platform(), "rom_sha256": sha(rom),
        "core": name, "core_revision": revision, "passed": False,
        "binary_sha256": {p.name: sha(p.read_bytes()) for p in binaries},
        "trace": trace,
    }
    machine = Emulator(name, rom)
    report["rate"] = machine.rate
    frames = {}
    video = hashlib.sha256()
    pcm = bytearray()
    step = 0
    peak = 0
    try:
        for scene, mask, count in ROUTE:
            for _ in range(count):
                raw = machine.step(mask)
                step += 1
                if len(raw) < VIDEO_BYTES:
                    raise ValueError(f"Missing video frame {step}")
                video.update(raw[:VIDEO_BYTES])
                pcm.extend(raw[VIDEO_BYTES:])
                samples = memoryview(raw[VIDEO_BYTES:]).cast("h")
                peak = max(peak, max(map(abs, samples), default=0))
            frames[scene] = raw[:VIDEO_BYTES]
            x = ship_x(raw)
            image, _ = png(raw)
            (out / (scene + ".png")).write_bytes(image)
            trace.append({"scene": scene, "pad": mask, "frames": count,
                          "png_sha256": sha(image), "red_x": x})
        report["video_sha256"] = video.hexdigest()
        report["peak"] = peak
        report["pcm_sha256"] = sha(pcm)
        report["stereo_frames"] = len(pcm) // 4
        if retain_pcm:
            (out / "audio.pcm").write_bytes(pcm)
        if peak < 100:
            raise ValueError("Expected audible PCM output")
        check(frames)
        report["passed"] = True
    finally:
        (out / "trace.json").write_text(json.dumps(report, indent=2) + "\n")
    print(name, report["rom_sha256"], "motion, loss, reset and win passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", choices=("bsnes", "snes9x"))
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    capture(args.core, args.rom, args.output)


# Reviewed glyph rows sampled independently from the displayed 3x text.
WORDS = {
    "win": ("9e9", "94d", "94b", "f49", "6e9"),
    "loss": ("867f", "8982", "8962", "8912", "f6e2"),
}


def terminal(frame, scene):
    screen = pixels(frame)
    rows = WORDS[scene]
    x0 = (256 - 15 * len(rows[0])) // 2
    for line, row in enumerate(rows):
        for column, digit in enumerate(row):
            for bit in range(4):
                x = x0 + column * 15 + bit * 3 + 1
                y = 80 + line * 3
                p = screen[y * 256 + x]
                r, g, b = p >> 11, (p >> 5) & 63, p & 31
                ink = (r < 16 and g >= 50 and b >= 24 if scene == "win"
                       else r >= 27 and 27 <= g <= 42 and b < 15)
                if ink != bool(int(digit, 16) & (8 >> bit)):
                    raise ValueError(f"Unexpected {scene} glyph at {x},{y}")


def check(frames):
    for scene, expected in (("retry", 125), ("blocked", 125), ("first", 189),
                            ("second", 61), ("win", 157)):
        if ship_x(frames[scene]) != expected:
            raise ValueError(f"Unexpected ship position in {scene}")
    if frames["pause"] != frames["blocked"] or frames["pause"] == frames["resume"]:
        raise ValueError("Unexpected pause behavior")
    title = frames["title"][:160*512]  # exclude animated ship
    if title != frames["reset"][:160*512] or title == frames["start"][:160*512]:
        raise ValueError("Unexpected title or reset")
    for scene in WORDS:
        terminal(frames[scene], scene)


if __name__ == "__main__":
    main()
