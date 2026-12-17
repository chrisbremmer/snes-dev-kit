# 0006 · Preview the tested ROM

Accepted for trusted local projects, 2026-12-17.

Use `sdk.py play PROJECT --check` for an integrated test and preview. [SDK test](../sdk.md) builds once through the two-pass compiler, then loads the result for a scripted run. A separate preview process checks the returned digest against the bytes it loads. A failed assertion prevents the preview from starting.

Reusing the replay emulator would leave the user at the last scripted input. Rebuilding after a test could pick up edits made during the replay. Launching a fresh process costs a second emulator boot but respects the native host’s single-load restriction and starts the game at reset. The UI receives only the local session capability. Keep the CLI response private.

The [workflow tests](../../tests/test_workflow.py) cover stale builds, artifact replacement, script overrides and failure evidence. The [live check](../../tools/check_play.py) exercises both modes with temporary projects. Revisit when the host can reset reliably or clients need persistent preview sessions. The model assumes a trusted filesystem and does not authorize device operations.
