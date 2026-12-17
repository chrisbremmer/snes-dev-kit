# 0012 · Verify cartridge save recovery in isolation

Accepted for experiments only. [Save Counter](../../experiments/save-counter/README.md) is a fixed, double-built ROM. Its exact SHA-256 gates execution. Only this test opts into the 32 KiB LoROM profile with cartridge type 2 and RAM code 1. The ordinary SDK, preview, inspector clients and transfer mocks retain their restrictions.

## Why use cartridge RAM?

An emulator snapshot could carry the running CPU and working RAM into the next test. A new process receiving only the 2 KiB save region must rediscover the count through the ROM's reset code. The host copies bytes through the pinned core's libretro memory interface and checks the reported size. It permits loading only before the first step. This costs four boots per direction and a native host rebuild. The two-core test also carries Snes9x's personal noncommercial restriction.

## Why keep two revisions?

Overwriting a single file loses the known good copy when a new backup fails. A temporary SQLite transaction serializes inserts and checks each record before commit. Read-only recovery requires the original receipt for a specific ROM hash, slot, format, revision and full-buffer digest. Hashes detect accidental substitution. Anyone controlling both the data and receipt can replace them. The helper trusts the private temporary parent and database selected by the test. Never point it at external storage.

The test covers failed read-back, corrupt data and recovery across emulator processes. It makes no durability claim about power loss, battery life, firmware flushing, mapper variants or arbitrary games. Save conflicts still block simulated transfers. Revisit before supporting user saves, cross-build migration or durable storage. Those need an explicit compatibility policy, independently retained receipts, failure testing and a reviewed restore workflow.
