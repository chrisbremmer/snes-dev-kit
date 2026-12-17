"""Verify Codex CLI plugin visibility and dispatch against a local Responses fixture."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import tempfile
from threading import Thread

if __package__:
    from .check_codex import install
    from .sdk import new_project
    from .stage_plugin import CACHED
else:
    from check_codex import install
    from sdk import new_project
    from stage_plugin import CACHED

PROMPT = "Which of my SNES games are available, and have they changed since testing?"
EXPLICIT = "$snes-dev-kit:snes-starter Explain how to preview a new SNES game."
TOOLS = {"list_projects", "inspect_project", "list_starters", "inspect_reef", "inspect_orbit"}


def output(request, key):
    replies = [row["output"] for row in request["input"]
               if row.get("type") == "function_call_output" and row.get("call_id") == key]
    if len(replies) != 1:
        raise ValueError("Missing or repeated tool result")
    return json.loads(replies[0].split("Output:\n", 1)[-1])


def namespace(request):
    return next((t["tools"] for t in request["tools"] if t.get("name") == "mcp__snes"), [])


def verify(requests, info):
    if len(requests) != 4:
        raise ValueError("Expected two tool round trips and an explicit skill turn")
    first, second, final, explicit = requests
    if {tool["name"] for tool in namespace(first)} != TOOLS:
        raise ValueError("Missing model-visible tools")
    if not any(row.get("role") == "developer" and "snes-dev-kit:snes-starter" in str(row)
               for row in first["input"]):
        raise ValueError("Missing model-visible skill")
    if not any(row.get("role") == "user" and PROMPT in str(row) for row in first["input"]):
        raise ValueError("Missing plain-language prompt")
    if output(second, "call_1")["projects"] != [{"id": info["id"], "title": info["title"]}]:
        raise ValueError("Wrong project listing")
    selected = output(final, "call_2")
    if selected["project"] != info or selected["last_tested"] is not None:
        raise ValueError("Wrong project selection")
    if (CACHED in str(first["input"]) or CACHED not in str(explicit["input"])
            or EXPLICIT not in str(explicit["input"])):
        raise ValueError("Explicit turn did not load the installed skill")


def action(index, request):
    if index > 2:
        return {"type": "message", "id": "msg_local", "role": "assistant",
                "content": [{"type": "output_text", "text": "Done."}]}
    # The fixture is deterministic. It does not infer intent from the prompt.
    args = {} if index == 1 else {"id": output(request, "call_1")["projects"][0]["id"]}
    return {"type": "function_call", "id": f"fc_{index}", "call_id": f"call_{index}",
            "namespace": "mcp__snes", "name": "list_projects" if index == 1 else "inspect_project",
            "arguments": json.dumps(args)}


def handler(token, requests):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()

        def log_message(self, *args):
            pass

        def do_POST(self):
            if (self.path != f"/{token}/responses" or "Authorization" in self.headers
                    or "Transfer-Encoding" in self.headers or len(requests) >= 4):
                return self.send_error(400)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 1 <= length <= 4_000_000:
                    return self.send_error(400)
                request = json.loads(self.rfile.read(length))
                item = action(len(requests) + 1, request)
            except (ValueError, KeyError, TypeError, IndexError, RecursionError):
                return self.send_error(400)
            requests.append(request)
            events = [{"type": "response.created", "response": {"id": "resp_local"}},
                      {"type": "response.output_item.added", "item": item, "output_index": 0},
                      {"type": "response.output_item.done", "item": item, "output_index": 0},
                      {"type": "response.completed", "response": {"id": "resp_local",
                                                                  "status": "completed", "output": [item]}}]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for event in events:
                self.wfile.write(("data: " + json.dumps(event) + "\n\n").encode())
    return Handler


def check(folder):
    work = folder / "work"
    work.mkdir()
    info = new_project(folder / "demo")["metadata"]
    codex = shutil.which("codex")
    if not codex:
        raise ValueError("Optional Codex CLI is missing")
    env = {"HOME": str(folder), "CODEX_HOME": str(folder),
           "PATH": os.environ["PATH"], "TMPDIR": str(folder)}
    token = secrets.token_hex(20)
    requests = []
    with ThreadingHTTPServer(("127.0.0.1", 0), handler(token, requests)) as server:
        config = f'''model_provider = "fixture"
model = "gpt-5.4"
[analytics]
enabled = false
[model_providers.fixture]
name = "Fixture"
base_url = "http://127.0.0.1:{server.server_port}/{token}"
wire_api = "responses"
requires_openai_auth = false
'''
        (folder / "config.toml").write_text(config)
        install(codex, folder, env, folder / "demo")
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for prompt in (PROMPT, EXPLICIT):
                subprocess.run([codex, "exec", "--ephemeral", "--skip-git-repo-check",
                                "--sandbox", "read-only", prompt], cwd=work, env=env,
                               stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=40)
            verify(requests, info)
        finally:
            server.shutdown()
            thread.join()
    print("Explicit skill loaded. Five tools visible. Scripted list and inspection passed.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp).resolve())
