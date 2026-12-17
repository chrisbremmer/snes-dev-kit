"""Rehearse a local source bump inside a disposable Codex home without a model turn."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile

if __package__:
    from . import check_codex as client
    from .check_refresh import verify
    from .sdk import new_project
    from .stage_plugin import NAME, MARKET, stage, save
else:
    import check_codex as client
    from check_refresh import verify
    from sdk import new_project
    from stage_plugin import NAME, MARKET, stage, save


def check():
    codex = shutil.which("codex")
    if not codex:
        raise ValueError("Optional Codex CLI is missing")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        env = {"HOME": str(folder), "CODEX_HOME": str(folder),
               "PATH": os.environ["PATH"], "TMPDIR": str(folder)}
        (folder / "config.toml").write_text("[analytics]\nenabled=false\n")
        version = subprocess.check_output([codex, "--version"], cwd=folder, env=env,
                                          text=True, stderr=subprocess.PIPE, timeout=10).strip()
        first = folder / "first game"
        second = folder / "second game"
        a = new_project(first)["metadata"]
        b = new_project(second, "orbit")["metadata"]
        original = client.install(codex, folder, env, first)
        expected = folder / "plugins/cache" / MARKET / NAME
        if original != expected / "0.1.0":
            raise ValueError("Unexpected initial cache layout")
        verify(codex, folder, env, original, a, b)
        market, = folder.glob("snes-market-*")
        source = market / "plugins" / NAME
        staged = stage(folder, [second]) / "plugins" / NAME
        manifest = source / ".codex-plugin/plugin.json"
        data = json.loads(manifest.read_bytes())
        if data["version"] != "0.1.0":
            raise ValueError("Review upgrade fixture for new base version")
        data["version"] = "0.1.1"
        shutil.copyfile(staged / ".mcp.json", source / ".mcp.json")
        save(manifest, data)
        skill = source / "skills/snes-starter/SKILL.md"
        with skill.open("a") as output:
            output.write("\nDisposable upgrade fixture 0.1.1.\n")
        # Restart alone kept the cached selection on the tested CLI.
        verify(codex, folder, env, original, a, b)

        result = subprocess.run(
            [codex, "plugin", "add", NAME+"@"+MARKET, "--json"],
            env=env, cwd=folder, capture_output=True, timeout=20, check=True)
        updated = Path(json.loads(result.stdout)["installedPath"]).resolve()
        if updated != expected / data["version"] or original.exists():
            raise ValueError("Expected the replacement version as the only active cache")
        for name in (".codex-plugin/plugin.json", ".mcp.json", "skills/snes-starter/SKILL.md",
                     "skills/snes-starter/kit.json"):
            if (source / name).read_bytes() != (updated / name).read_bytes():
                raise ValueError("Replacement cache differs from local source")
        verify(codex, folder, env, updated, b, a)
        print(version, "kept Reef on restart, then selected Orbit and denied Reef after explicit add")


if __name__ == "__main__":
    signal.signal(signal.SIGALRM, client.timeout)
    check()
