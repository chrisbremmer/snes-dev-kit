"""Optional local Codex CLI app-server smoke test. No model turn or user config."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def rpc(process, method, params, key=None):
    message = {"method": method, "params": params}
    if key is not None:
        message["id"] = key
    process.stdin.write(json.dumps(message) + "\n")
    process.stdin.flush()
    if key is None:
        return
    for line in process.stdout:
        response = json.loads(line)
        if response.get("id") == key:
            if "error" in response:
                raise ValueError(f"Codex rejected {method}")
            return response["result"]
    raise ValueError("Codex exited before responding")


def exercise(process, folder, info, installed=None):
    rpc(process, "initialize", {"clientInfo": {"name": "snes_check", "version": "1.0.0"},
                                "capabilities": {"experimentalApi": True}}, 1)
    rpc(process, "initialized", {})
    if installed:
        listing = rpc(process, "skills/list", {"cwds": [str(folder)], "forceReload": True}, 6)
        skills = [entry for entry in listing["data"][0]["skills"]
                  if entry.get("pluginId") == "snes-dev-kit@snes-local"]
        if (len(skills) != 1 or not skills[0]["enabled"]
                or Path(skills[0]["path"]).resolve() != installed / "skills/snes-starter/SKILL.md"):
            raise ValueError("Installed skill not discovered in the temporary cache")
    servers = rpc(process, "mcpServerStatus/list", {}, 2)
    tools = next((r["tools"] for r in servers["data"] if r["name"] == "snes"), {})
    if set(tools) != {"inspect_reef", "inspect_orbit", "list_starters", "list_projects", "inspect_project"}:
        raise ValueError("Unexpected SNES tool catalog")
    thread = rpc(process, "thread/start", {"ephemeral": True, "cwd": str(folder),
                                         "approvalPolicy": "never", "sandbox": "read-only"}, 3)

    def call(key, tool, arguments):
        result = rpc(process, "mcpServer/tool/call", {
            "server": "snes", "threadId": thread["thread"]["id"],
            "tool": tool, "arguments": arguments}, key)
        if result.get("isError") or str(folder) in json.dumps(result):
            raise ValueError(f"Invalid {tool} result")
        return result["structuredContent"]

    listing = call(4, "list_projects", {})
    if listing["projects"] != [{"id": info["id"], "title": info["title"]}]:
        raise ValueError("Unexpected project listing")
    selected = call(5, "inspect_project", {"id": listing["projects"][0]["id"]})
    if selected["project"] != info or selected["last_tested"] is not None:
        raise ValueError("Incorrect selection")


def install(codex, folder, env, game):
    if __package__:
        from .stage_plugin import stage
    else:
        from stage_plugin import stage
    market = stage(folder, [game])

    def run(*args):
        return json.loads(subprocess.check_output(
            [codex, "plugin", *args, "--json"], env=env, cwd=folder,
            stderr=subprocess.PIPE, timeout=20))

    run("marketplace", "add", str(market))
    result = run("add", "snes-dev-kit@snes-local")
    installed = Path(result["installedPath"]).resolve()
    if not installed.is_relative_to(folder / "plugins/cache"):
        raise ValueError("Unexpected plugin cache")
    source = market / "plugins/snes-dev-kit"
    for name in (".codex-plugin/plugin.json", ".mcp.json", "skills/snes-starter/SKILL.md",
                 "skills/snes-starter/kit.json"):
        if (source / name).read_bytes() != (installed / name).read_bytes():
            raise ValueError("Plugin cache differs from staged source")
    return installed


def check(folder, plugin=False):
    codex = shutil.which("codex")
    if not codex:
        raise ValueError("Optional Codex CLI is missing")
    game = folder / "demo game"
    info = json.loads(subprocess.check_output(
        [sys.executable, ROOT / "tools/sdk.py", "new", game], timeout=10))["metadata"]
    args = ["-B", str(ROOT / "tools/bridge.py"), "--project", str(game)]
    config = ('[analytics]\nenabled=false\n[mcp_servers.snes]\ncommand='
              + json.dumps(sys.executable) + '\nargs=' + json.dumps(args) + '\n')
    if plugin:
        # No standalone MCP registration. Discovery must come from the plugin.
        config = "[analytics]\nenabled=false\n"
    (folder / "config.toml").write_text(config)
    env = {"HOME": str(folder), "CODEX_HOME": str(folder),
           "PATH": os.environ["PATH"], "TMPDIR": str(folder)}
    installed = install(codex, folder, env, game) if plugin else None
    with subprocess.Popen([codex, "app-server"], cwd=folder, env=env, text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        try:
            signal.alarm(45)
            exercise(process, folder, info, installed)
        finally:
            signal.alarm(0)
            process.stdin.close()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                raise
    if process.returncode:
        raise RuntimeError("Codex did not close cleanly")
    if installed:
        print("Temporary plugin installation and cached skill verified")
    print("Codex discovered five SNES tools and selected the temporary project by ID")


def timeout(*_):
    raise TimeoutError("Codex check timed out")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", action="store_true", help="test a disposable local plugin install")
    args = parser.parse_args()
    signal.signal(signal.SIGALRM, timeout)
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp).resolve(), args.plugin)
