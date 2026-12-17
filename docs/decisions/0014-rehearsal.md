# 0014 · Rehearse from a passing project selection

Use the exact ROM and input script retained by [project return](0007-project-return.md). Rebuilding could select newer edits. Reusing existing screenshots alone would hide regressions in the installed emulator. The new [rehearsal](../rehearsal.md) runs an independent replay, compares every primary capture and checks the selection again before writing a report. Each core gets a fresh process and temporary working directory. The second core must pass the same assertions, while other cross-core differences remain visible for review.

The cost is another copy of the replay evidence per core and a static HTML file with embedded images. That file works offline without a session token, active scripts or a local service. Only the ROM header title and validated script labels are shown. They are escaped. The CLI response and report are private. Hashes detect unintended changes on trusted storage and cannot authenticate deliberate substitution of the whole archive.

Keep simulated transfer outcomes distinct from emulator evidence. No deployment permission follows from a passing rehearsal. Revisit after separate hardware qualification or when retained evidence needs a portable format.
