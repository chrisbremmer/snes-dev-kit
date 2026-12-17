"""Verify local plugin reselection in one disposable Codex home. No model turn."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile

if __package__:
    from . import check_codex as client
    from .sdk import new_project
else:
    import check_codex as client
    from sdk import new_project


def verify(codex, folder, env, installed, selected, excluded):
    with subprocess.Popen([codex, "app-server"], cwd=folder, env=env, text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as process:
        try:
            signal.alarm(45)
            client.exercise(process, folder, selected, installed)
            thread = client.rpc(process, "thread/start", {
                "ephemeral": True, "cwd": str(folder),
                "approvalPolicy": "never", "sandbox": "read-only"}, 7)
            reply = client.rpc(process, "mcpServer/tool/call", {
                "server": "snes", "threadId": thread["thread"]["id"],
                "tool": "inspect_project", "arguments": {"id": excluded["id"]}}, 8)
            if reply.get("isError") is not True or reply.get("structuredContent") is not None:
                raise ValueError("Unselected project remained accessible")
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


def check():
    codex = shutil.which("codex")
    if not codex:
        raise ValueError("Optional Codex CLI is missing")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        env = {"HOME": str(folder), "CODEX_HOME": str(folder),
               "PATH": os.environ["PATH"], "TMPDIR": str(folder)}
        (folder / "config.toml").write_text("[analytics]\nenabled=false\n")
        first = folder / "first game"
        second = folder / "second game"
        a = new_project(first)["metadata"]
        b = new_project(second, "orbit")["metadata"]
        installed = client.install(codex, folder, env, first)
        verify(codex, folder, env, installed, a, b)

        # Only remove the test plugin and source inside this private home.
        for args in (["remove", "snes-dev-kit@snes-local"],
                     ["marketplace", "remove", "snes-local"]):
            subprocess.run([codex, "plugin", *args], cwd=folder, env=env,
                           capture_output=True, timeout=20, check=True)
        installed = client.install(codex, folder, env, second)
        verify(codex, folder, env, installed, b, a)
        print("Fresh Codex sessions selected Reef then Orbit and rejected the other ID each time")


if __name__ == "__main__":
    signal.signal(signal.SIGALRM, client.timeout)
    check()
