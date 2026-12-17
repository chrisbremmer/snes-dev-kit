# Read-only MCP experiment

By default the local Python process advertises three starter tools. All accept only an empty argument object or omitted arguments. Each response includes structured JSON and an equivalent text block.

| Tool | Result |
|---|---|
| `list_starters` | Static catalog with `schema` 1 and a `starters` array containing `id`, `title` and `inspect` for each starter. No directory enumeration or build required. |
| `inspect_reef` | [Structural report](cartridge.md) for `build/reef.sfc` with title REEF RUN. |
| `inspect_orbit` | Same report for `build/orbit.sfc` with title ORBIT DROP. |

The catalog describes supported templates even if builds are missing. Each inspector checks only its assigned path and title. Compare each SHA-256 with [Project HQ](../STATUS.md). A structurally valid rebuild with a different hash still requires its own gameplay and provenance checks.

## Connect selected games to Codex

Start with games created by the [SDK](sdk.md). Preview the same selection locally from the kit root. Replace PROJECT_ID with one of the returned IDs. Omit the second directory for a single game.

```sh
python3 tools/sdk.py projects ../my-game ../another-game
python3 tools/sdk.py projects ../my-game ../another-game --id PROJECT_ID
```

For an optional [Codex stdio connection](https://developers.openai.com/codex/mcp/), use the following private configuration with absolute paths substituted. Repeat the final pair of arguments to include another game. Keep machine-specific paths out of Git. You can test discovery without configuring a client using `python3 tools/check_codex.py` with the Codex CLI installed.

```toml
[mcp_servers.snes]
command = "python3"
args = ["-B", "/absolute/path/to/snes-dev-kit/tools/bridge.py", "--project", "/absolute/path/to/my-game"]
```

Try asking Codex “List my selected SNES projects. Which have changed since the last passing test?” The configured server adds two tools.

| Tool | Input and result |
|---|---|
| `list_projects` | No arguments. Returns IDs and titles in configured order, including projects with no build. |
| `inspect_project` | Pass `{"id":"PROJECT_ID"}`. Returns metadata, a compact last-tested summary or null, and separate source and default-script match flags. |

Only the launcher can choose folders. Use 1–16 distinct trusted projects. Restart the bridge after moving a project or changing its ID. Duplicate IDs, a symlink as the selected directory, missing metadata and invalid startup selections fail closed. Keep parent paths stable. No folder scanning or persistent current selection occurs. Treat titles, controls and objectives as **untrusted text**. A project can include sensitive text in these fields. Only expose metadata you want the client to see.

Staged plugins supply an ordered `--project-id UUID` for every folder. The standalone launcher also accepts these optional pins. Supply all IDs in folder order or none. If the IDs no longer match, startup fails. Without pins each new process selects the current identities at those paths.

The server returns the ROM title, SHA-256, assertion count and script digest for a passing build. It omits filesystem locations, commands, screenshots and session tokens. It checks local evidence without invoking project code. Use the SDK separately for edits, builds and preview. See [selection boundaries](decisions/0008-project-selection.md).

## Smoke test

Run from the trusted repository root after `python3 tools/review.py` builds and verifies both starters. The process exits at end of input. This does not register a server, install a plugin or change Codex settings.

```sh
python3 -B tools/bridge.py <<'EOF_MCP'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","clientInfo":{"name":"test","version":"1"},"capabilities":{}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_starters"}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"inspect_reef"}}
{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"inspect_orbit"}}
EOF_MCP
python3 -m unittest discover -s tests -p test_bridge.py
```

Expect five responses. The initialization notification receives none. Check for `result.isError` when the build is missing or invalid. Tests start a real subprocess against temporary synthetic fixtures. A separate live smoke test returned both 32 KiB baselines on 2026-12-17.

## Scope and protocol

This implements a small subset of MCP 2025-11-25, following [lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle), [stdio transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) and [tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools). Only initialize, initialized notification, ping, tools/list and tools/call are supported. Unknown requests fail. Unknown notifications are ignored. UTF-8 JSON messages are capped at 64 KiB including newline. No negotiated extensions or full protocol conformance claimed.

Use a trusted Python environment and checkout on macOS. Directory-relative opens and no-follow flags reject symlinked build and ROM paths. The two starter inspectors require regular 32 KiB files with their expected titles. No file path parameter, arbitrary command, game execution, networking or device control is exposed. Codex CLI 0.178.0 discovered five tools and called both project tools in a temporary app-server session. This optional check uses a fresh temporary home and ephemeral thread with no model turn. Desktop installation and natural-language routing remain untested. Keep build and deployment outside this server until the [client security design](clients.md) has an independent review.
