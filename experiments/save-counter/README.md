# Save Counter

This original 32 KiB NTSC LoROM tests battery-backed RAM in isolated emulator runs. Use synthetic 2 KiB buffers only. Pressing Start on controller 1 replaces the first four bytes even when they contain unrelated data. Keep this experiment away from personal saves and physical devices.

The cartridge reads the record at boot and leaves RAM unchanged until Start is pressed. Each press increments the count once. Release Start before pressing again. The full screen shows the outcome.

| Scenario | First four bytes after the step (hex) | Backdrop | CGRAM 0 |
| --- | --- | --- | --- |
| Boot with zeroed RAM | 00 00 00 00 | Blue | $7C00 |
| Hold Start for several frames | 53 01 01 FE | Red | $001F |
| Load that buffer into a fresh core before its first frame | 53 01 01 FE | Green | $03E0 |
| Press Start in the fresh run | 53 01 02 FD | Yellow | $03FF |
| Boot with a damaged check byte | 53 01 02 FC | Blue | $7C00 |
| Press Start after that failed check | 53 01 01 FE | Red | $001F |

At CPU address $70:0000 the record stores a marker ($53), version ($01), count (1–255) and the count XOR $FF. A failed check starts the in-memory counter at zero. Incrementing 255 wraps to 1. Odd writes show red and even writes show yellow. The routine clears the marker first and restores it last. This simple check can miss corruption and provides no recovery after an interrupted write.

Build the four source files with `tools.sdk.project_sources` and `tools.sdk.compile_rom`. The empty art and sound modules keep the source layout compatible with the SDK. The ROM uses only the backdrop and produces no audio. The table describes expected results. Copying a buffer between emulator instances tests the cartridge logic and says nothing about battery life, save files or flash cartridge persistence.

## Reproduce the recovery test

From the checkout root, run `tools/setup.sh` to build the host with SRAM support, then `python3 tools/save_check.py`. For a personal noncommercial comparison, use `tools/setup.sh --both` and `python3 tools/save_check.py --both`. The same test runs during offline review. There are no save, project or device arguments.

Each direction uses four fresh emulator processes in separate empty working directories.

1. Start from zero, hold Start, release and back up count 1.
2. Restore count 1 before the first frame, observe green and advance to count 2. Back up again. Both revisions must still read back in full.
3. Inject the invalid check byte from the table directly into a fresh core. Confirm blue and a new count of 1 on Start.
4. Change a byte in the unused tail of the newest backup. Its four-byte game record still looks valid. Require the archive to reject it, then boot revision 1 and advance to count 2 again.

With both cores, steps 2 and 4 run on the other core. Then the roles reverse. Each boot checks all 2,048 bytes and the full displayed backdrop after 100 neutral frames, four Start frames, ten more held frames and four released frames. Short and late loads must fail.

The command prints the private evidence directory under `artifacts/<ROM SHA-256>/saves/`. Its `verification.json` ties the ROM, command, source and tool hashes, checkout revisions, environment, input sequence, backup receipts, SRAM hashes and 256×224 PNGs together. The database is temporary. Only synthetic data enters the workers. See the [design limits](../../docs/decisions/0012-save-counter.md).

## Interrupted backups

Run `python3 -m unittest discover -s tests -p 'test_save*.py'` for the archive and worker tests. One writer exits after checking its insert inside the transaction. Only revision 1 remains visible. A second scenario exits after commit without returning a receipt. Both revisions remain visible. The parent checks each result twice through read-only connections, checks database integrity and never retries the write.

The parent knows the synthetic payload and next revision in advance. This exercises one writer exiting while the parent stays alive. It does not cover a host crash, physical power loss, competing writes during recovery or a missing parent receipt.

## Losing both processes

The emulator exercise goes further. Before step 2 it creates two additional disposable archives using the exact SRAM from step 1. For each archive, a coordinator records a request, another backup with identical bytes takes revision 1 and the requested writer exits abruptly. The coordinator exits too. Only the test harness survives.

Each fresh inspector receives the private directory and operation ID. It looks up the original request once before a later identical backup and twice afterward. All three results must agree. Read the `recovery` section of `verification.json` to see the exits, selected receipt and latest revision for each source core.

| Writer exit | Requested revision | Latest revision after competing backup | Action |
|---|---|---|---|
| 71, after read-back inside the transaction | No receipt found | 2 | Leave unconfirmed |
| 72, after commit before reply | 2 | 3 | Restore revision 2 into the fresh emulator in step 2 |

Acknowledgment remains unknown in both cases. No inspector retries the write. Identical backups arrive in sequence here. Separate concurrent tests race two writers using shared and distinct IDs. See [why we retain operation identity](../../docs/decisions/0013-backup-identity.md).

### When the original caller has lost the ID

A separate reader receives only the temporary directory and its output channel after the writers exit. It lists every tracked operation in the initialized fixture, selects nothing and restores nothing. The `inventory` field reports one of three outcomes per ID.

| Outcome | Evidence |
|---|---|
| `verified` | The request matches the database binding, receipt and full SRAM digest. |
| `unconfirmed` | The request exists without a matching committed operation. |
| `orphan` | An operation exists without a request file. Its payload is unverified. |

The two competing writes deliberately omit request files. A missing database, damaged request or mismatched binding fails inspection. A request lost along with every corresponding database entry leaves nothing to discover. This test assumes an idle private directory and never scans a game library.

### Inventory during a write

Run `python3 -m unittest discover -s tests -p 'test_save_live*.py'`. The test starts from an initialized database on a trusted local filesystem. Writers flush a temporary request and publish the complete file with an exclusive hard link. Staging names are invisible to inventory. Published requests stay immutable.

A reader scans request names, reads the committed operations in a SQLite transaction and scans names again. If the set changed, the reader discards that snapshot. Three unstable attempts raise `InventoryBusy`. A stable result describes the moment of the first database read. A later commit may change the next result. This avoids holding a separate lock across both stores at the cost of an extra scan. No reader retries a write.

These limits matter for the test. Only append-only publishers cooperate. Removing or replacing requests during inspection, host power loss and physical media remain untested.
