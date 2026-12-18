# MiSTer SD transfer simulation

This is an in-memory failure model for the [planned bench](multi-console.md). It reads only the project's baseline build, prints JSON, and never opens a device, mounts storage, starts a service or writes a file. The [MiSTer SNES core](https://github.com/MiSTer-devel/SNES_MiSTer) documents SFC files in games/SNES. All other transfer behavior below is a proposed SDK policy.

## Run from the repository root

Use the [verified Reef Run build](../STATUS.md), SHA-256 `bd4780741c23f0f3eb2283e03236782cf8d5b463404cac3ac1952fd6d904b6c4`. Run `tools/check.sh` first if needed.

```sh
python3 tools/mister_mock.py
python3 tools/mister_mock.py --fault lost-ack
python3 -m unittest discover -s tests -p test_mister_mock.py
```

The command is a scripted exercise. A successful exit means the simulated destination hash matched. The transfer acknowledgment remains independent.

| Fault | Simulated writes | Transfer | Last read-back | Exit |
|---|---:|---|---|---:|
| none | 1 | acknowledged | match | 0 |
| before | 0 | not-started | unchecked | 1 |
| partial | 1 | uncertain | mismatch | 1 |
| lost-ack | 1 | uncertain | match | 0 |
| corrupt | 1 | acknowledged | mismatch | 1 |

Each reviewed request names the mock target, immutable source digest, content-derived path and operation ID. Returning the unchanged review object once models approval. The CLI performs both roles automatically **only inside the simulation**. Any save data blocks planning and transfer because the model lacks a verified backup mechanism. The slot checks for changes again under its lock, rejects overwrites including case-only collisions and invalidates outstanding approvals when a write starts.

Recovery takes the original operation ID. It checks the same target and reads the destination without a second write. A missing or mismatched file keeps the slot blocked. A match after a lost acknowledgment establishes byte identity while preserving the original uncertain transfer status. SD file copying does not program a cartridge. Boot and gameplay remain untested in every scenario.

## Limits

The lock, files and journal live for one simulated slot in one process. The model assumes a trusted caller and mock target labels. It cannot establish identity across reconnects, recover after process exit, authorize a physical write or prove filesystem durability. A real adapter would need durable records, exclusive access, explicit human approval, verified save protections and separate permission for device testing. Never use these scripted approvals for real devices.

## Process restart exercise

The separate [restart simulator](../tools/restart_mock.py) uses two temporary SQLite databases for a mock slot and operation journal. It creates its own private directory and does not accept a destination path. No device or real save data is involved.

```sh
python3 tools/restart_mock.py --fault lost-ack
python3 tools/restart_mock.py --project ../my-game --fault partial
python3 -m unittest discover -s tests -p 'test_restart*.py'
```

The default input is the reviewed Reef Run build. The optional project input uses the **last passing ROM** and retained replay evidence, even if current source has changed. It reads that ROM into memory and verifies its digest before starting the exercise. No game code is run.

| Scenario | Writer exit | Simulated writes | Transfer | Read-back |
|---|---:|---:|---|---|
| none | 0 | 1 | acknowledged | match |
| before | 73 | 0 | uncertain | missing |
| partial | 73 | 1 | uncertain | mismatch |
| lost-ack | 73 | 1 | uncertain | match |

Exit 73 is an intentional abrupt exit of a disposable worker. The parent exits successfully if it observes the expected scenario, including a simulated failure. Unlike the in-memory model’s pre-transfer rejection, the restart exercise’s before case loses the writer after it records uncertainty. Never treat the parent exit code as a transfer result.

The simulated approval is consumed before preflight. A save conflict, changed target, changed artifact or existing destination blocks transfer. A single operation can never be submitted twice. A separate process inspects only the original operation through read-only connections. The parent checks the read-back again. Temporary databases disappear after the exercise. See [design limits](decisions/0011-simulated-restart.md).

Recovery rejects malformed operation IDs, target labels and ROM hashes before constructing the simulated destination. The slot maintains an independent write count. If an old planned journal reappears after a committed write and the destination disappears, the slot still refuses a second write. Recovery compares the recorded count and file in one read transaction. Rolling back both stores together can erase this evidence. Keep this model confined to disposable simulations.
