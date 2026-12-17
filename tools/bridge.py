"""Read-only MCP stdio experiment for the local Reef Run build."""
import json
import os
from pathlib import Path
import stat
import sys

if __package__:
    from .cartridge import inspect_rom
else:
    from cartridge import inspect_rom

ROOT = Path(__file__).resolve().parents[1]
VERSION = "2025-11-25"
LIMIT = 65536
TOOL = {
    "name": "inspect_reef",
    "description": "Validate the fixed local build/reef.sfc header and return its SHA-256.",
    "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    "annotations": {"readOnlyHint": True, "openWorldHint": False},
}


def inspect_demo():
    # Open relative to a pinned directory descriptor. Do not follow links or
    # wait on a named pipe. The kit root and its code must be trusted.
    directory = os.open(ROOT / "build", os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        fd = os.open("reef.sfc", os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK,
                     dir_fd=directory)
    finally:
        os.close(directory)
    with os.fdopen(fd, "rb") as rom:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size != 32768:
            raise ValueError("unexpected build")
        result = inspect_rom(rom.read(32769))
        if result["title"] != "REEF RUN":
            raise ValueError("unexpected title")
        return result


class Session:
    def __init__(self):
        self.phase = "new"

    def answer(self, msg):
        if not isinstance(msg, dict):
            msg = {}
        method = msg.get("method")
        key = msg.get("id")
        params = msg.get("params", {})
        if (msg.get("jsonrpc") != "2.0" or not isinstance(method, str)
                or ("id" in msg and type(key) not in (int, str))):
            return error(None, -32600, "Invalid request")
        if "id" not in msg:
            if (method == "notifications/initialized" and self.phase == "starting"
                    and isinstance(params, dict)):
                self.phase = "ready"
            return None
        if not isinstance(params, dict):
            return error(key, -32602, "Expected object parameters")
        if method == "initialize" and self.phase == "new":
            client = params.get("clientInfo")
            if not (isinstance(params.get("protocolVersion"), str)
                    and isinstance(params.get("capabilities"), dict)
                    and isinstance(client, dict) and isinstance(client.get("name"), str)
                    and isinstance(client.get("version"), str)):
                return error(key, -32602, "Invalid client details")
            self.phase = "starting"
            result = {"protocolVersion": VERSION, "capabilities": {"tools": {}},
                      "serverInfo": {"name": "reef-inspector", "version": "0.1.0"}}
        elif method == "ping":
            result = {}
        elif self.phase != "ready":
            return error(key, -32600, "Initialization required")
        elif method == "tools/list":
            result = {"tools": [TOOL]}
        elif method == "tools/call":
            if (params.get("name") != TOOL["name"] or params.get("arguments", {}) != {}
                    or set(params) - {"name", "arguments", "_meta"}):
                return error(key, -32602, "Only inspect_reef without arguments is supported")
            try:
                report = inspect_demo()
            except (OSError, ValueError):
                result = {"isError": True, "content": [
                    {"type": "text", "text": "Missing or invalid local Reef Run build"}]}
            else:
                result = {"structuredContent": report, "content": [
                    {"type": "text", "text": json.dumps(report)}]}
        else:
            return error(key, -32601, "Unsupported method")
        return {"jsonrpc": "2.0", "id": key, "result": result}


def error(key, code, message):
    return {"jsonrpc": "2.0", "id": key, "error": {"code": code, "message": message}}


def reject_constant(_):
    raise ValueError("invalid number")


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate property")
    return result


def serve(stream):
    session = Session()
    while True:
        raw = stream.readline(LIMIT + 1)
        if not raw:
            break
        try:
            if len(raw) > LIMIT:
                while raw and not raw.endswith(b"\n"):
                    raw = stream.readline(LIMIT + 1)
                raise ValueError("oversize")
            msg = json.loads(raw.decode("utf-8"), parse_constant=reject_constant,
                             object_pairs_hook=unique_object)
        except (ValueError, RecursionError):
            reply = error(None, -32700, "Parse error")
        else:
            reply = session.answer(msg)
        if reply is not None:
            print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    serve(sys.stdin.buffer)
