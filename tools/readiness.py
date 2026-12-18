"""Offline static checks for the local bsnes preview, without loading a core."""
import hashlib
import platform
import subprocess

if __package__:
    from .emulation import ROOT, cores
    from .sdk import read_file, run
else:
    from emulation import ROOT, cores
    from sdk import read_file, run

PIN = "79d7f9de218b6ffa65a80bbdc5828532bc239232"
PINS = {"bsnes": PIN, "snes9x": "af870e0e46e02c64818d02db221040cc06d4aafc"}
CORE_API = {"retro_init", "retro_load_game", "retro_run", "retro_get_system_av_info",
            "retro_set_environment", "retro_set_video_refresh", "retro_set_audio_sample",
            "retro_set_audio_sample_batch", "retro_set_input_poll", "retro_set_input_state",
            "retro_set_controller_port_device"}


def local(path):
    if path.resolve() != path:
        raise ValueError("Redirected dependency")
    return path


def checkout(directory, name="bsnes"):
    if not local(directory / ".git").is_dir() or run(["git", "rev-parse", "HEAD"], directory) != PINS[name]:
        raise ValueError(f"Missing or unexpected {name} checkout")
    run(["git", "diff", "--no-ext-diff", "--quiet", "HEAD", "--"], directory)
    return {"revision": PINS[name]}


def native_paths(name):
    """Validate the requested checkout before loading either local library."""
    core = local(ROOT / "toolchains" / cores[name])
    host = local(ROOT / "build/core.dylib")
    checkout(ROOT / "toolchains" / cores[name].split("/")[0], name)
    if not core.is_file() or not host.is_file():
        raise ValueError("Missing emulator or host. Run tools/setup.sh")
    return core, host


def native_hashes(name):
    """Use the same checked paths and bounds for each evidence producer."""
    return {path.name: hashlib.sha256(read_file(path, 32 * 1024 * 1024)).hexdigest()
            for path in native_paths(name)}


def library(path, required):
    data = read_file(local(path), 32 * 1024 * 1024)
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise ValueError("Unsupported host")
    symbols = run(["/usr/bin/nm", "-arch", "arm64", "-gU", str(path)], ROOT)
    exports = {line.split()[-1] for line in symbols.splitlines() if " T _" in line}
    if not {"_" + name for name in required} <= exports:
        raise ValueError("Missing exports")
    return {"sha256": hashlib.sha256(data).hexdigest()}


def page():
    data = read_file(local(ROOT / "tools/play.html"), 1024 * 1024)
    text = data.decode("utf-8")
    if any(token not in text for token in ("GAME_TITLE", "GAME_MOVEMENT", "RATE", "DIGEST")):
        raise ValueError("Missing preview placeholders")
    return {"sha256": hashlib.sha256(data).hexdigest()}


def check():
    core = ROOT / "toolchains" / cores["bsnes"]
    checks = {}

    def probe(name, action, guidance):
        try:
            checks[name] = {"ok": True, **action()}
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError):
            # Avoid emitting local paths and Git or tool diagnostics in reports.
            checks[name] = {"ok": False, "error": guidance}

    probe("bsnes_source", lambda: checkout(core.parent),
          f"Check Git and the clean bsnes-mercury checkout at {PIN}. Run tools/setup.sh in a fresh kit.")
    probe("bsnes", lambda: library(core, CORE_API),
          "Check Apple Silicon macOS and nm, then rebuild the bsnes Accuracy library with tools/setup.sh.")
    probe("host", lambda: library(ROOT / "build/core.dylib", {"boot", "step"}),
          "Check Apple Silicon macOS and nm, then rebuild build/core.dylib with tools/setup.sh.")
    probe("preview", page, "Check tools/play.html against a clean kit checkout.")
    return {"ready": all(item["ok"] for item in checks.values()), "checks": checks,
            "setup": "tools/setup.sh"}
