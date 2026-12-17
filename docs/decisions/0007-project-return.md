# 0007 · Return to a tested development build

Accepted for local starter projects, 2026-12-17.

Keep the short Chromatic authoring loop and the project identity and build history described in [The Cabinet’s manifest guide](https://github.com/chrisbremmer/the-cabinet/blob/main/MANIFEST.md). Use a separate SNES metadata file and explicit project folder. The current Cabinet adapter boundary covers GB and GBC. No library registration, watcher, shared database or device access is needed.

| Developer intent | Local behavior |
|---|---|
| Check readiness | `doctor --play` inspects the toolchain, emulator, host and preview template. Only actual playback proves boot. |
| Start a game | `new` creates editable sources, instructions for players, a test and a stable UUID before the first build. |
| Iterate | `play --check` promotes the tested development ROM after the replay passes. Quick previews leave that selection alone. |
| Return later | `status` compares source and script separately. `reopen` checks the selected bytes and retained evidence without running project code. |

A directory name changes on rename. A ROM hash identifies bytes but two unedited projects can yield identical ROMs. Bind the local record to both the project UUID and the tested hash, with a digest of the exact replay trace. Compared with copying a mutable latest ROM, a small atomic reference preserves content-addressed builds and saves a second project copy. Concurrent writers serialize the final update. The last completed promotion wins.

This choice requires the same kit’s local evidence archive. Retesting restores the reference after cleanup. A local digest detects accidental changes under trusted storage assumptions. It cannot authenticate deliberate replacement of all evidence. Development playtests do not establish release status, save compatibility or physical operation.

See [return tests](../../tests/test_return.py) and [live preview checks](../../tools/check_play.py). Revisit portable evidence bundles and an optional read-only adapter when a second machine or a compatible library needs them. Keep build, release and physical permissions separate.
