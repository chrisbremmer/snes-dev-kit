# 0004 · Self-contained starter snapshots

Accepted for local development, 2026-12-17.

Two games duplicated the same boot, DMA, input, sound and graphics conversion routines. Maintain one [runtime](../runtime.md) and one [graphics module](../assets.md) in the kit. Copy both into each new project. Build from those copies and record their hashes. Existing four-file games can still build without them.

A live link to the kit would silently change generated projects after an upgrade. Per-game duplication inside the kit would require parallel fixes. Snapshots trade automatic bug fixes for predictable rebuilds. Compare and port changes deliberately. Reconsider versioned packages when there is a third consumer, more than one memory layout or a supported upgrade policy.

The SDK runs trusted project code. Keep the [MCP interface](../bridge.md) limited to catalog and inspection of fixed local paths. A project-local skill guides authoring without registering a background service. Revisit executable tools after defining project trust and process isolation.

Both generated games, direct kit builds and legacy sources from 040abb5 produced the [reviewed digests](../../STATUS.md). Both cores passed gameplay checks. Editing a generated helper affected only that project's build. Incomplete or redirected helper pairs failed.
