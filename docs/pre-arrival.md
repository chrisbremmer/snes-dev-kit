# Pre-arrival review · 2026-12-17

**Proceed to a supervised first bench session once the equipment and separate authorization are available.** Keep the first test small. Verify the supplied configuration, then qualify one ROM through independent read-back, cold boot and gameplay before considering the second. There is no physical deployment command.

## Architecture assessment

| Keep | Why | Revisit when |
|---|---|---|
| [Project-local CLI](sdk.md) and separate games | The generator, builder and test scripts work without the plugin. A passing selection survives later edits. | A third game needs new shared mechanics or a different cartridge layout. |
| [Read-only MCP](bridge.md) and scoped skill | Clients can inspect explicit selections. Executable project code stays in the trusted local workflow. | A concrete client needs another action with a defined permission model. Desktop discovery and upgrades remain unqualified. |
| [Assembly runtime](runtime.md) and original 32 KiB examples | Both games are reproducible with no linked third-party game runtime. The [C sound stress trial](../experiments/orbit-c/stress.md) still loses competing cues. | Measured workloads justify a different calling convention, memory layout or sound queue. |
| [One native process per core](decisions/0002-local-loop.md) | Automated replays and browser previews exercise the actual cartridge bytes. Missing frames now fail closed. | A game needs high-resolution or interlaced video, a new host platform or a stronger execution sandbox. |
| [Retained rehearsal](rehearsal.md) and [separate transfer simulation](mister-mock.md) | The exact selected ROM can be checked without rebuilding. A matching read-back after a lost reply still leaves acknowledgment uncertain. | The real target, medium, write semantics, recovery and save policy are known. |

## Evidence and limits

The incremental setup, indexed source tests, full dual-core review, paired rehearsal and stack probe ran locally. See [current totals](../STATUS.md) and the [source manifest](source-check.md). The setup check reused trusted local dependencies. It did not repeat first-time downloads. Pinned source and recorded hashes can expose drift but cannot establish the provenance of ignored build products.

An independent replay used the [Reef Run](../examples/reef-route.json) and [Orbit Drop](../examples/orbit-route.json) inputs. All 64 checkpoint PNGs and four PCM digests reproduced **within their respective cores**. To compare cores, hash the first 114,688 RGB565 bytes from each step and compare the final step of each script entry. Of 32 checkpoint pairs, 16 matched at the same step. For 14 more, the bsnes image matched the preceding Snes9x step. Reef Run's pause and blocked checkpoints differed in background detail, with both cores showing the pause prompt and holding their own image unchanged. Keep the exact per-core observations. No tolerances or reference hashes were changed.

## Remaining work by dependency

- **Equipment and authorization.** Follow the [arrival sheet](arrival.md). Check the actual board, media, software versions, input mapping and display. The emulator cannot establish these. Record any mismatch and stop before writing. Physical transfers, power-cycle behavior and original-console compatibility are open.
- **Independent software work.** A broader game framework, additional operating systems, stronger subprocess resource limits and desktop client testing can proceed separately. None is required to compare the two retained games on the first bench. Keep saves synthetic until recovery and retention requirements are settled.
- **Owner and distribution decisions.** The project name, public license, dependency provenance and packaged release remain open. Keep [emulator binaries and firmware data](dependency-audit.md) out of packages. No change to those decisions is needed for this local test.
