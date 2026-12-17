# 0008 · Select projects by ID within explicit folders

Accepted for local development, 2026-12-17.

The read-only client needs to distinguish projects that have the same title or identical first ROM. Share an explicit catalog between the SDK and MCP. The launcher chooses up to 16 trusted folders. The caller chooses one listed UUID per request. An unconfigured bridge continues to serve only starter tools.

A watched parent directory would expose unrelated games. An arbitrary path argument would let callers expand the scope. A global current selection would allow two clients to affect one another. Explicit folders require launcher changes as a collection grows, but keep permissions visible and selection independent. The limit bounds metadata reads per list request. Revisit opt-in indexing if larger libraries require pagination.

The catalog resolves trusted parents and pins the project directory's device and inode plus its UUID. It rechecks these before returning details. Metadata, including titles, is untrusted display text. The response omits local paths, commands and raw evidence. Inspection rechecks the retained ROM, script, trace and checkpoints. It does not establish authenticity against coordinated edits to all local files. Stable trusted parent directories remain required.

[Catalog tests](../../tests/test_catalog.py) cover identity changes, replaced directories, isolation, incorrect evidence and edited sources. [The Codex check](../../tools/check_codex.py) exercises an isolated CLI configuration. See the [connection guide](../bridge.md). No registration, watcher or executable project tool is required.
