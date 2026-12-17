# 0011 · Recover a simulated operation after worker exit

Accepted for local tests, 2026-12-17.

The original in-memory simulation loses its receipt when the worker exits. To exercise the ambiguous interval between a target commit and acknowledgment, model one reviewed request per disposable workspace. Store the simulated target and journal in separate SQLite databases. A single shared transaction would hide the failure interval we need to observe. The cost is an extra journal commit and a lock spanning both stores.

Use a local file lock and consume the operation once before checking the target. After checks, commit uncertainty to the journal before mutating simulated target bytes. Store the write count with those bytes. Record acknowledgment separately. The inspection process receives only the original operation ID and private workspace. It opens both databases read-only and cannot promote matching bytes to an acknowledgment.

[Worker tests](../../tests/test_restart_workers.py) exercise abrupt exits before writing, after partial data and after complete data. [Guard tests](../../tests/test_restart_mock.py) cover concurrent attempts, changed target and artifact, stale approvals, saves, case-insensitive collisions and repeat inspection. The [scenario table](../mister-mock.md#process-restart-exercise) distinguishes test success from simulated transfer success.

The workspace survives the worker only. No evidence here establishes power-loss durability, filesystem behavior on actual SD media, long-term journal retention, device identity, save backups, cartridge programming, boot or gameplay. Revisit storage and identity before any persistent adapter. Physical operations remain outside this design.
