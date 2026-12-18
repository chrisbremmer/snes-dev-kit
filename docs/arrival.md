# First bench evidence sheet

The [planned platform](multi-console.md) is MiSTER Pi. This is a record template for a future authorized session. No device has been inspected. Do not treat an order confirmation, emulator run, simulated read-back or this sheet as permission to access a device.

## Before arrival

Run `python3 tools/bench.py` after setup. Keep the returned token privately alongside the two local project paths and reports. Before considering a physical operation, run `python3 tools/bench.py --check TOKEN` using that exact token. Stop if either game fails. This checks the retained evidence without rebuilding or touching a target. To recover the exact build path for one project, run `python3 tools/sdk.py status PROJECT` and check `last_tested.artifact`, `last_tested.sha256`, the project ID, and source and script match flags. Missing evidence or an unexpected identity needs investigation before proceeding. The [reports](rehearsal.md) are reference material. They have no hardware controls.

| Reference | SHA-256 of the 32,768-byte ROM | Expected visible result |
|---|---|---|
| Reef Run | `bd4780741c23f0f3eb2283e03236782cf8d5b463404cac3ac1952fd6d904b6c4` | Title, moving fish, pause, three stars and frozen win |
| Orbit Drop | `7c22da2de8d5104afdbf193f88c229332d407e1892d858de7e330cb767fba0fe` | Title, missed capsule and loss, restart, three catches and win |

Use [reference screenshots](screenshots/README.md) to recognize scenes. Do not require an HDMI photograph to hash like a raw emulator frame. Both cartridges are ROM-only. Exclude the synthetic Save Counter from this first session.

## Manual checks for a future authorized session

1. Start with Reef Run. Check the title and music, then press and release Start. Confirm the fish moves in all four directions. Pause with Start, hold a direction and verify the screen stays frozen. Resume, collect the three stars and check that the win screen stays put. Select returns to the title.
2. For Orbit Drop, let the first capsule fall past the ship. Confirm loss, press Select and restart. Catch the three capsules by steering right, left and right. Compare visible outcomes with the report. Record missing sound or input separately from video.
3. If mapping is unclear, [Pad Panel](../experiments/pad-panel/README.md) is a separate, silent diagnostic. It requires its own reviewed ROM, target and authorization. Observe NEUTRAL at rest, then each of the 12 labels and the four-button release sequence. Record intercepted button combinations separately. The diagnostic is outside the paired bench token.

## Record privately after authorization

Use a new local record per operation outside Git. Keep device identifiers, paths, photos, diagnostic output and any private notes out of the repository. Initially every observation below is **untested**.

| Gate | Record separately |
|---|---|
| Hardware identity | Actual model and board revision, installed system and SNES core versions, display and controller mode |
| Source identity | Project ID, reviewed ROM SHA-256 and size, matching local report and any newer edits |
| Target review | Exact device and medium, intended destination, existing content and save risks, backup status, single operation ID and scope of authorization |
| Transfer | Whether the request was received, acknowledged, interrupted or never started. Record any uncertainty |
| Independent read-back | Digest and length observed after remount, or explicit missing, mismatch or unavailable result |
| Programming | Inapplicable for a file copy. No standalone cartridge programming claim |
| Boot | Core and file selected, cold boot result, title visible and system independent of the Mac |
| Gameplay | Start, directions, pause and resume, Select, objective, victory, loss where applicable, music and pickup sounds |
| Persistence | ROM selectable on a later cold start. Battery RAM and save states remain separate untested questions |

Stop on a target change, existing destination, save conflict, missing approval, failed read-back or uncertain write. Inspect the original operation without replaying it. A matching digest after an interruption can establish byte identity while acknowledgment remains unknown. The [simulator](mister-mock.md) demonstrates these cases without touching real storage.

An FPGA run would qualify only the observed configuration. Original SNES compatibility, USB upload, networking and cartridge programming require their own evidence.
