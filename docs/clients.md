# From prompt to local preview

Evidence reviewed 2026-12-17. The [starter CLI](sdk.md), native host, preview, [read-only stdio inspector](bridge.md) and [in-memory transfer simulator](mister-mock.md) are implemented. Broader interfaces below remain proposals.

[Codex plugins](https://developers.openai.com/codex/plugins/) can package [skills](https://developers.openai.com/codex/skills/) and [MCP servers](https://developers.openai.com/codex/mcp/). A skill directory uses SKILL.md with name and description. Use one narrowly scoped guide per authoring, testing or later deployment task. The desktop [browser](https://developers.openai.com/codex/app/browser/) can show a local preview here. CLI and IDE users can use an ordinary browser. This session opened the loopback URL in Codex and tested live input. The [local plugin prototype](../plugin/README.md) was installed and checked in a temporary Codex home only.

The installed ModRetro Chromatic plugin's public listing describes editable GB Studio projects, build, playtest, streaming and compatible cartridge flashing. Borrow the short iteration loop and distinct confirmation step. No dependency on its internals, activation, assets, device protocol or support for SNES is implied.

## Local authoring

The repository includes a [starter skill](../.agents/skills/snes-starter/SKILL.md). In a session where it is available, try “Use $snes-starter to create a disposable Orbit game under build/, change the capsule colors and show me the result.” The skill passed structural validation. The [routing check](../plugin/README.md#test-what-codex-sees) verifies skill visibility and explicit invocation in fresh CLI turns. Automatic desktop invocation remains untested. The [bridge](bridge.md) lists and inspects explicitly configured projects by ID as well as the two starter builds. The CLI handles project creation and trusted builds.

## Proposed interfaces

1. The [offline SDK](sdk.md) now includes project creation, doctor, build, inspect, test and preview. Create new games in separate owner-selected folders. Return versioned JSON diagnostics, resource usage, an artifact ID derived from SHA-256, tool revisions and relative capture paths. Keep immutable successful builds. A failed candidate must leave the last known good build available.
2. Map the same typed requests to a local MCP stdio process for Codex and other clients. [Transport specification](https://modelcontextprotocol.io/specification/latest/basic/transports) defines the process streams. Reserve stdout for messages. Keep progress and redacted diagnostics separate. No remote executor, account or always-running daemon required. Preview returns a short-lived local capability, never a shell command from a manifest. Provide explicit session stop and bounded input scripts.
3. Grant only selected project roots. Reject traversal, symlink escapes, unknown versions, oversized media and executable metadata. Treat game source and build scripts as code requiring trust. Pin and review upstream commits, retain notices, verify downloaded objects and record output digests. Run workers with time, memory and filesystem limits. The prototype assumes a trusted checkout, trusted local dependency folders and original ROM. Build and verification subprocesses have direct-child timeouts. The interactive host lacks a worker sandbox and watchdog. Never point it at untrusted binaries.
4. The current preview binds IPv4 loopback on a random port. The URL fragment supplies an in-memory session token. POST checks exact Host, Origin, token and a one-byte body. Only controller input advances emulation. Keep the URL private. Stop with Ctrl-C. One active player per process. No filesystem browsing or device interface. A future signed companion is justified only for native permissions, device locks or recovery across client restarts. Keep it separate with authenticated local IPC and no public listeners.
5. A future mock adapter should model target changes, stale approvals, concurrent calls, disconnect before and after programming, read-back mismatch, failed save backup and power loss. Track one operation ID through receipt, transfer, programming, verification, boot and gameplay. An uncertain write remains unresolved until inspected. Never retry automatically. See [save and device policy](hardware.md).

## Returning to a project

Use [project status and reopen](sdk.md#return-to-a-game) for the local development workflow. Keep stable identity, display metadata and the last passing ROM separate. A new game can describe itself before its first build. There is no automatic discovery, shared game index or release channel. See [the comparison and decision](decisions/0007-project-return.md).

## Optional library adapter

The Cabinet's [manifest](https://github.com/chrisbremmer/the-cabinet/blob/main/MANIFEST.md) and [schema](https://github.com/chrisbremmer/the-cabinet/blob/main/schema/cabinet.schema.json) currently target gb and gbc and require format-specific validation. No compatible SNES import established. A future extension needs an explicit platform and LoROM validator. Reuse stable identity, relative paths, channel, build digest, source revision, test summary and independent save-compatibility labels. Treat these as claims until locally verified. Leave library storage, launch, battery data and device journals entirely outside the SDK.
