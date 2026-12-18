# Project HQ · 2026-12-17

**Offline rehearsal passed for both starter games in both emulators.** SNES Dev Kit remains provisional. Public source repository approved. No license grant, packaged release or hardware activity. [Build and play](README.md) · [Architecture](docs/decisions/0002-local-loop.md) · [Shopping and transfers](docs/hardware.md) · [Software and rights](docs/software.md) · [Clients](docs/clients.md)

## Current verification

The dual-core review passed 202 Python tests, the simulated controller suite, linked asset checks, both starter runs, Pad Check, Save Counter, MCP inspection and simulated transfers. The [clean source rehearsal](docs/source-check.md) passed 179 tests and skipped 23 requiring native dependencies. The [arrival sheet](docs/arrival.md) keeps future target approval, read-back, boot and gameplay evidence separate. No board, card or controller was accessed.

## Pre-arrival review

[Architecture and outstanding gates](docs/pre-arrival.md) · [Loader assessment](docs/arrival.md#loader-review-before-first-boot)

Both original ROMs and the controller panel retained their hashes. A fresh paired rehearsal passed and the earlier retained pair still rechecked. Setup guards, pinned emulator checkouts, shared binary identities, empty frame rejection and damaged journal handling have regression coverage. The dual-core stack probe repeated the four-byte observation. No target, installation, write or hardware behavior has been verified on MiSTER Pi.

## Controller display

[Pad Panel](experiments/pad-panel/README.md) produced identical captures across both cores for all 20 checkpoints, including one-at-a-time releases from a four-button chord. Each frame check samples 13 lamp centers. The reviewed diagnostic hash is `12f20ba19ee421269d11fc61c7322a15d044f9bf7fc7a82b063f5da149551015`. It remains separate from the two-game receipt and any physical operation.

## Sustained sound commands

The [burst test](experiments/orbit-c/stress.md) measured all 1,024 consecutive pitches in each of eight runs through four sequence wraps. The last pending pitch won when cues competed. Assembly and C produced 1,152 unequal channel samples on Snes9x and none on bsnes. Keep the experimental timer out of both starters.

## Retained bench pair

[Bench rechecks](docs/rehearsal.md#check-the-same-pair-later) bind both games to a single private token. The reference routes now require non-silent PCM and repeatable bsnes audio. Rechecks reject changed sources, scripts, traces, captures, reports and ROMs. Rebuild the local host with `tools/setup.sh` to reject missing video callbacks and audio overflows. The simulator also blocks a second transfer after journal rollback while the slot retains the first write count.

## Audio timing trial

All 14 [Orbit Drop variants](experiments/orbit-c/audio.md) preserved video and 40 checkpoints across 1,098 steps in each emulator. Only the combination of next-update dispatch and timer sampling gave matching assembly and hybrid PCM on both cores among the scheduling strategies tested. Six melody and ten gameplay cues passed pitch checks on both channels. Local WAVs and trace evidence stay under the trial directory. [Decision 0015](docs/decisions/0015-orbit-timing.md) keeps the starter driver unchanged because of the added delay and potential for competing commands to collapse.

## Reef Run baseline

Game source at cd9c992, test harness at 1dae9c1. macOS 27.2.1 arm64, Apple clang 21.0.0, Python 3.9.6, ca65 and ld65 V2.19 Git 0264732. Fresh project-local dependency fetch and rebuild in an isolated directory matched the working build. Two separate assemblies also compared equal. No cross-platform reproducibility claim.

- SHA-256 `bd4780741c23f0f3eb2283e03236782cf8d5b463404cac3ac1952fd6d904b6c4`
- Headerless NTSC LoROM, 32,768 bytes, ROM only, no SRAM. Header title, mapping, size, cartridge type, reset range ($8000), checksum ($2791) and complement checked. Structural checks are specific to this example.
- Run `tools/check.sh --both` after setup. Inspect private `artifacts/<sha256>/runs/<run>/<core>/` for the ROM, PNGs, game.wav and trace.json. Each trace records frame counts per mask, leftmost bright red pixel, capture hashes, audio peak, environment, tool versions and binary hashes. Each successful verification retains its own directory and verification.json. The trace records the original staging command. To replay, use `python3 tools/reef.py test bsnes --rom PATH/TO/ARCHIVED/reef.sfc`. Manual tests get a separate directory under manual/.
- The 16 captured scenes per core and WAVs matched their respective fresh runs. The two cores displayed YOU WIN with the same PNG SHA-256 `edcce9ad3109ffdb8464e5307a107e4aae17716fd84d9cdd463e51f9dce8a827`. Review pixel changes and PNG encoder differences before updating this baseline.

| Core | Idle x | Right 20 frames | Release 10 | Paused + Right | Win | Select then idle | PCM absolute peak |
|---|---:|---:|---:|---:|---:|---:|---:|
| bsnes-mercury Accuracy 79d7f9de | 35 | 73 | 75 | 75 | 66 | 35 | 6341 |
| Snes9x af870e0e | 35 | 75 | 75 | 75 | 66 | 35 | 6340 |

Independent replay confirmed movement, pause, resume and reset. Live Codex browser verified Start and Right on the audio build. A silent early SPC branch error and the initial Mercury frame-size rejection are resolved. Nonzero PCM tests signal presence only. Audio fidelity, browser latency, power-on variability, PAL, physical compatibility, persistent saves and deployment remain unqualified.

## Orbit Drop and shared preview

[Orbit Drop](examples/orbit/README.md) source at b600c8c. The second generated game has SHA-256 `7c22da2de8d5104afdbf193f88c229332d407e1892d858de7e330cb767fba0fe`. Both cores passed the [16-scene replay](docs/orbit-check.md). Confirmed loss, reset, pause, resume, horizontal movement, three catches, victory and PCM peak 6340. The browser displayed the reviewed build. Physical compatibility remains unknown.

Use `python3 tools/review.py --both` after optional dual-core setup, then `python3 tools/preview.py build/orbit.sfc`. Review writes one verification.json per game run and separate core evidence. Orbit Drop promotes only after its requested cores pass. The two games publish independently. No multi-game deployment or save support. The C host still uses a fixed virtual filename internally, suitable only for these ROM-only examples.

| Starter | Linked CODE including assets | Remaining before header | Header |
|---|---:|---:|---:|
| Reef Run | 17,846 | 14,858 | 64 |
| Orbit Drop | 21,679 | 11,025 | 64 |

Counts in bytes from ld65 maps. The SDK compares both maps’ usage and ROM bytes. A test distinguishes a linked $FF byte from otherwise identical fill.

## SDK checkpoint

Run `python3 tools/review.py --both` with the optional second core installed. On the baseline Mac with Node 25.2.1, 108 Python tests and the simulated browser gamepad suite passed. A generated project, both emulator runs, the read-only MCP subprocess and in-memory MiSTer recovery agreed on the baseline digest. A lost acknowledgement produced one simulated write and matching read-back. Transfer status remained uncertain. No real controller or MiSTer exercised.

[SDK](docs/sdk.md) supports doctor, new, build, inspect, test, play, status and reopen. [Asset checks](docs/assets.md) count 173 of 256 starter background tiles. [Review](docs/decisions/0003-project-hq.md) added missing target checks, strict JSON, bounded image handling and checks for archived ROM and media corruption. A failed emulator pass leaves the previous playable build in place. The full review runs client checks after emulator promotion. Archives are local files, not tamper-proof storage. Timeouts target direct children only. Use trusted sources and stable local folders.

## Shared framework milestone

[Starter snapshots](docs/decisions/0004-starter-snapshots.md) now include the shared runtime and graphics encoder. Both games matched the hashes above across four-file legacy sources at 040abb5, in-tree builds and generated six-file projects. Both cores replayed both games. The read-only MCP catalog and both inspections matched the SDK. A game manifest records only that game’s checks. The full review separately checks client and mock behavior.

The [Codex skill](.agents/skills/snes-starter/SKILL.md) passed structural validation. The temporary CLI install is covered below. Automatic model invocation remains untested.

## C movement trial

On the baseline Mac, `make -C toolchains/cc65 -j4 cc65` and `python3 tools/compare_c.py --both` rebuilt both variants twice. The [hybrid](experiments/orbit-c/README.md) SHA-256 was `91f24ef1534d6df43f4f1b6f4caca27bcc745fa39e836bddeb39def8bdbb3066`. Linked CODE used 21,689 bytes with 11,015 free. The original Orbit Drop hash above stayed unchanged.

Within each core, the 492 host video frames and 16 checkpoint records agreed across variants. Both passed the PCM signal check. Audio identity, CPU timing and physical behavior remain untested. See `artifacts/<hybrid SHA-256>/comparisons/<run>/comparison.json` for video digests, source hashes, tools and budgets. [Decision](docs/decisions/0005-c-movement.md)

## Custom controller replays

The [pause script](examples/pause.json) passed three visual assertions per game in bsnes during the dual-core review. The [custom runner](docs/replay.md) also passed on a generated Reef Run with the first palette color changed from 091636 to 250942, SHA-256 `fdedc1e4d3e39131d8647fe21b1c145d56b02b4eb48e0bf8ad0df136bc809ac0`. Replacing the final same_as check with different_from failed at held as expected, retained the fifth PNG and returned exit 1. Custom scripts currently use bsnes only.

## Integrated authoring

[Checked preview](docs/decisions/0006-checked-preview.md) runs an editable project test and starts a fresh preview only for the matching digest. The default review passed 61 tests including an additional artifact-replacement regression after the 60-test dual-core run. The [live loopback check](tools/check_play.py) ran via `python3 tools/check_play.py` with permission to bind localhost. Direct Reef Run and checked Orbit Drop each served 100 neutral frames with the original hashes and closed cleanly. This checks HTTP delivery. Browser controls and gameplay have separate tests. The project skill passed structural validation after the command update.

## Project return

[SDK status and reopen](docs/sdk.md#return-to-a-game) follow the development workflow in [decision 0007](docs/decisions/0007-project-return.md). Preview dependency checks passed on the baseline Mac. The live loopback check served another 100 Orbit Drop frames after deliberately breaking the disposable project's art generator, with the same SHA-256 and no rebuild. Source and test drift, renamed projects, foreign pointers, redirected records and damaged ROMs have regression coverage. Full dual-core review passed 74 tests. The default review passed 75 after adding a special-file preservation check. No library or hardware integration was attempted.

## Project selection

[The catalog](docs/bridge.md) accepts explicit folders only. With Codex CLI 0.178.0, `python3 tools/check_codex.py` discovered five tools and listed and inspected one generated game by ID using temporary settings and an ephemeral thread. No permanent installation or model turn. Separate bridge tests verified actual bsnes evidence, detected source drift and rejected invalid IDs and replaced folders. The 83-test dual-core review retained both baseline ROM hashes. [Design](docs/decisions/0008-project-selection.md)

## Local plugin and authoring trial

The [temporary installation check](plugin/README.md) passed with Codex CLI 0.178.0. The cached authoring skill was enabled, five tools were listed and both project calls succeeded without standalone MCP configuration. The default bridge check passed separately. The dual-core review passed 86 tests with both baseline ROM hashes unchanged. No persistent installation or automatic model routing was tested.

Separately, a Codex agent used the repository skill to create Dusk Drop from Orbit Drop in a disposable project. The ROM SHA-256 was `72463ab10328c347741f5e8b582fa9f3af25cd7102a219750bb825ad393c1aa0` with 10,543 linked bytes free. On the baseline Mac, SDK test ran [five assertions](plugin/dusk-playtest.json) in bsnes. An idle failure preserved the passing selection. SDK reopen served the tested ROM in the Codex browser. Start, Right and reset were visible. The scratch project and evidence remain local.

## Changing plugin selections

Codex CLI 0.178.0 passed `python3 tools/check_refresh.py`. The same disposable home switched between distinct projects by reinstalling a local stage and reopening the client. Each client rejected the other project's ID. A separate staged launcher test rejected a replacement project at the previous path. The dual-core review passed 88 tests. This is a same-version reinstall. Live reload and persistent desktop upgrades remain untested.

## Plugin routing

The dual-core review passed 93 tests. On Codex CLI 0.178.0, `python3 tools/check_routing.py` verified the installed skill name and all five tools in the plain-turn request, two scripted tool round trips and the cached instructions in a separate explicit turn. An independent agent also selected list_projects and inspect_project through a temporary relay using the plain question “Which of my SNES games are available, and have they changed since testing?” It correctly reported the untested project's unknown change status. [Trial design and limitations](docs/decisions/0010-plugin-routing.md)

## Mock transfer restart

[Restart exercises](docs/mister-mock.md#process-restart-exercise) passed with a disposable mock journal and target. The reviewed Reef Run ROM produced the expected read-back in four scenarios. Dusk Drop’s last passing ROM also matched after a lost acknowledgment with one simulated write. Transfer remained uncertain. No target was discovered, no real save was read and no hardware was exercised. [Decision](docs/decisions/0011-simulated-restart.md)

## Plugin replacement and source review

The [local upgrade trial](docs/plugin-upgrade.md) on Codex CLI 0.178.0 showed that editing a stage and restarting the app-server kept the old project visible. Explicitly repeating the local add in the disposable home and starting a new client selected the replacement and rejected the old ID. The checked-in version is unchanged. The [source-only runner](docs/source-check.md) checks indexed files without installed cores, previous builds or existing project data.

## Offline rehearsal

`python3 tools/bench.py --both` ran the [full input routes](docs/rehearsal.md) for both starters. The repeat bsnes runs matched all selected frames. Snes9x differed at seven Reef and nine Orbit checkpoints. Both victory PNGs matched in both cores. Eight Reef assertions and six Orbit assertions passed per core. All eight independent mock transfer scenarios produced their expected outcomes. Each report includes 32 local captures. [Decision](docs/decisions/0014-rehearsal.md)

## Framework measurements

The [linked asset audit](docs/asset-check.md) verified both starter hashes, palette, tile, map and sound ranges. Reef Run and Orbit Drop have 83 and 26 background tile slots left. Both use 134 of 253 bytes in the current audio upload.

[Guarded C physics](experiments/orbit-c/loop.md) added 69 bytes including instrumentation. The assembly and hybrid video streams matched within each core over 1,098 steps and 40 checkpoints. Independent comparison found reproducible PCM differences despite equal peaks. The wrapper adds two hardware stack bytes for the return address. No visible VBlank guard failure occurred. Assembly remains the starter default.

The [stack probe](experiments/orbit-c/stack.md) observed four bytes of write residue at the top of the stack across 12 runs with and without test patterns. Patterned runs preserved audio and video. A separate [scanline probe](experiments/orbit-c/vblank.md) recorded 4,390 post-draw samples across both variants and cores, all on lines 229 or 230. At least 31 whole lines remained before wrap at the sample point. Timing instrumentation preserved video and changed PCM. These measurements describe this route in emulation.

## Preview lifetime

The [preview worker](docs/clients.md) now isolates native emulator startup and frame processing in a child process. Tests cover expiration, stalled boot and frame calls, abrupt exit, invalid lengths and slow request headers. Three fresh loopback sessions each returned 100 frames through direct play, checked play and reopening. This limits hangs and crashes. Trusted inputs remain required.

## Controller input

[Pad Check](experiments/pad-check/README.md) ROM SHA-256 `ca7890bacc836916f1992cad339f5b9397a7ce922176c2862f59fa059f2f718f` produced identical traces and 15 matching PNGs per core across idle, 12 single buttons, a six-button chord and release. The archived script passed 14 visual assertions in bsnes. The full review passed 143 tests and simulated browser controls. [Keyboard layout and game code](docs/gamepad.md) cover the new inputs. Existing starter behavior and ROM digests remain unchanged. No physical controller was used.

## Save Counter

The [SRAM experiment](experiments/save-counter/README.md) built a 32 KiB LoROM twice with SHA-256 `d5f6962f51c2f80dc47fdee3d397605b27ae1a5384eee2b6746a06aa4e903123`. bsnes-mercury Accuracy and Snes9x each recovered the other's first count and advanced to two. A damaged cartridge record produced blue on boot. A damaged backup with an intact record failed full-buffer verification. Reopening the prior revision restored green and the next Start produced yellow. The dual-core review ran 116 unit tests and eight isolated Save Counter boots. The default standalone exercise passed four bsnes boots. [Boundaries and alternatives](docs/decisions/0012-save-counter.md)

A separate [worker exit test](experiments/save-counter/README.md#interrupted-backups) left only the original revision before commit and both revisions after a lost reply. The parent retained the expected receipt and inspected twice without replaying the write. The default review passed 118 tests.

[Coordinator and writer exit](experiments/save-counter/README.md#losing-both-processes) now runs in both emulator directions. The dual-core review passed 127 tests. Three fresh readers agreed on each original operation across a later identical backup. Only the committed scenario supplied a receipt. Both cores resumed revision 2 while revision 3 was latest. Separate concurrent tests verified duplicate rejection and distinct operation identities. [Decision](docs/decisions/0013-backup-identity.md)

[Directory-only recovery](experiments/save-counter/README.md#when-the-original-caller-has-lost-the-id) adds an independent reader that receives no operation ID. It classified the original request and both competing operations in each scenario without selecting a save. The expanded dual-core review passed 133 tests. The original exercise assumed writers had stopped. Missing evidence cannot establish that a write never occurred.

[Live inventory](experiments/save-counter/README.md#inventory-during-a-write) passed with a separate writer paused during its transaction. The pending request stayed unconfirmed through rollback and became verified only after commit. Tests also cover a commit between scans, incomplete publication and bounded retries during continuous changes.

## Next milestone and risk register

[Multi-console buying review](docs/multi-console.md) recommends MiSTER Pi Turbo first for expansion. Original hardware remains a separate qualification step.

[First hardware bench](docs/first-bench.md) priced for HDMI. Standard LoROM matches the tagged FXPAK firmware by inspection. Rev D USB remains experimental. No physical qualification.

| Risk | Next gate |
|---|---|
| Two trusted examples cannot establish a general SDK | Exercise competing sound delivery, deeper calls and other workloads before expanding C support. |
| Native tools and cores execute locally, upstream builds emit warnings | Measure memory limits and subprocess cleanup beyond the preview worker. Resolve [embedded data provenance and notice questions](docs/dependency-audit.md), review warnings and test more OS versions before packaging. |
| Browser session and untrusted metadata could expose local controls | Keep preview input-only. Preview request tests cover origin, token, duplicate headers and input length. Keep local session capabilities private. Keep the MCP prototype read-only. |
| Prices, firmware, USB behavior and save flushing vary | Keep save conflicts blocked. Review retention, deletion and recovery from host failure before considering persistent storage. Require separate approval for qualification. |
| Release identity and rights unresolved | Owner decisions on name, license and packaged releases remain separate. |
