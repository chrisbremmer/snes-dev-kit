# Read-only MCP experiment

The local Python process exposes one tool, `inspect_reef`, with no arguments. It reads the fixed project-local file `build/reef.sfc` and returns the [structural report](cartridge.md) as JSON and text. Compare its SHA-256 with [Project HQ](../STATUS.md). A structurally valid rebuild with a different hash still requires its own gameplay and provenance checks.

## Smoke test

Run from the trusted repository root after `tools/check.sh`. The process exits at end of input. This does not register a server, install a plugin or change Codex settings.

```sh
python3 -B tools/bridge.py <<'EOF_MCP'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","clientInfo":{"name":"test","version":"1"},"capabilities":{}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"inspect_reef"}}
EOF_MCP
python3 -m unittest discover -s tests -p test_bridge.py
```

Expect three responses. The initialization notification receives none. Check for `result.isError` when the build is missing or invalid. Tests start a real subprocess against temporary synthetic fixtures. A separate live smoke test returned the original 32 KiB baseline on 2026-12-17.

## Scope and protocol

This implements a small subset of MCP 2025-11-25, following [lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), [stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) and [tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools). Only initialize, initialized notification, ping, tools/list and tools/call are supported. Unknown requests fail. Unknown notifications are ignored. UTF-8 JSON messages are capped at 64 KiB including newline. No negotiated extensions or full protocol conformance claimed.

Use a trusted Python environment and checkout on macOS. Directory-relative opens and no-follow flags reject symlinked build and ROM paths. Only a regular 32 KiB file with the expected title can produce a report. No file path parameter, arbitrary command, game execution, networking or device control is exposed. No real Codex client integration tested. Keep build and deployment outside this server until the [client security design](clients.md) has an independent review.
