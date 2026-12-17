"""Opt-in live loopback test for SDK play. No existing preview is used."""
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SDK = str(ROOT / "tools/sdk.py")


def check(project, template, checked):
    subprocess.run([sys.executable, SDK, "new", str(project), "--template", template],
                   check=True, stdout=subprocess.PIPE, timeout=15)
    cmd = [sys.executable, SDK, "play", str(project)]
    if checked:
        cmd.append("--check")
    digest = session(cmd, template, checked)
    if checked:
        (project / "art.py").write_text("raise RuntimeError('broken edit')")
        if session([sys.executable, SDK, "reopen", str(project)], template, False) != digest:
            raise ValueError("Reopened wrong build")


def session(cmd, template, checked):
    with tempfile.TemporaryFile() as log, subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=log, text=True) as process:
        try:
            if not select.select([process.stdout], [], [], 130)[0]:
                raise TimeoutError("Preview did not start")
            report = json.loads(process.stdout.readline())
            if not report["ok"]:
                raise RuntimeError(report["error"])
            url = urlsplit(report["url"])
            digest = report["sha256"]
            if (url.hostname != "127.0.0.1" or not url.fragment
                    or hashlib.sha256(Path(report["artifact"]).read_bytes()).hexdigest() != digest
                    or checked != ("replay" in report)):
                raise ValueError("Unexpected preview identity")
            if checked and report["replay"]["rom_sha256"] != digest:
                raise ValueError("Replay differs from preview")
            conn = HTTPConnection(url.hostname, url.port, timeout=5)
            conn.request("GET", "/")
            page = conn.getresponse().read()
            if digest[:12].encode() not in page or url.fragment.encode() in page:
                raise ValueError("Invalid preview page")
            headers = {"Origin": "http://" + url.netloc, "X-Session": url.fragment}
            for _ in range(100):
                conn.request("POST", "/", b"\x00", headers)
                response = conn.getresponse()
                frame = response.read()
                if response.status != 200 or len(frame) < 256 * 224 * 2:
                    raise ValueError("Preview did not return video")
            conn.close()
            if cmd[2] == "reopen" and b"Last tested build" not in page:
                raise ValueError("Reopened build unlabeled")
            print(template, digest, "checked" if checked else cmd[2], "100 frames")
        finally:
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    raise
        if process.returncode:
            raise RuntimeError("Preview failed to shut down cleanly")
        return digest


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp) / "reef game", "reef", False)
        check(Path(tmp) / "orbit game", "orbit", True)
