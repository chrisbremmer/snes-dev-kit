# Rehearse a tested build

After [setup](../README.md#play-your-first-game), run either path from the trusted kit root. No attached device, network service or mounted storage is needed.

## Start with both reference games

```sh
python3 tools/bench.py
```

This creates a fresh ignored `build/bench-*/` with separate Reef Run and Orbit Drop projects. It installs a complete input route as each project's default test, builds and tests each game, then rehearses the same bytes. The JSON gives you two project folders and two private HTML reports. Open each `report` file locally to see the captured sequence and simulated results. Each invocation keeps its own projects and evidence. No server is needed for the reports.

[Reef Run](../examples/reef-route.json) checks movement, pause, a frozen win and reset. [Orbit Drop](../examples/orbit-route.json) includes a miss, retry, pause and three catches. Both scripts check their exact victory PNG against the reviewed [gallery](screenshots/README.md). The [full review](../tools/review.py) separately checks coordinates, audio output and game-specific results. The more general starter test stays short so it can survive artwork edits.

## Check the same pair later

Keep the returned `token` privately. Run `python3 tools/bench.py --check TOKEN` from the trusted kit with that value. It selects only the original ignored bench directory by name and SHA-256. No game code, emulator, subprocess, network service or simulated write runs during this check. It returns the exact local `artifact` paths and reports for both games. The token already binds the choice of cores.

The check verifies project IDs and current source and script matches, ROMs, independent replay traces and captures, HTML, and all four simulated transfer receipts for each game. It requires a nonzero audio peak in every run and identical bsnes audio summaries across the initial test and independent replay. All selected and repeated traces must agree on a single host library hash and one library hash per core across both games. Each core revision must match the pin in the kit performing the recheck. Keep the corresponding kit revision for older receipts if pins change. This uses the archived identities and does not inspect today's installed binaries. The secondary core can produce different PCM. Audio summaries are retained in hashed traces. Rechecking cannot regenerate or listen to past audio.

A changed project, replaced selection or missing evidence requires investigation. A fresh rehearsal creates a different pair. Keep the original record. This local checksum detects drift under trusted parents. It cannot authenticate a substituted token or freeze concurrent edits, grant permission, or identify hardware. Earlier rehearsals without a token remain viewable.

## Use your own project

```sh
python3 tools/sdk.py test ../my-game
python3 tools/sdk.py rehearse ../my-game
```

Skip the first line to use an existing passing selection. The second command never rebuilds the game or runs its current source. It validates the saved project ID, ROM, script, trace and captures, then replays the archived bytes in a fresh bsnes process. Every checkpoint PNG must match the selected run. A changed source or default test is flagged. Missing or damaged evidence blocks rehearsal. The selection stays intact.

Both commands that perform rehearsal accept `--both` after `tools/setup.sh --both` for a personal noncommercial Snes9x comparison. Script assertions must pass in each core. Checkpoint PNG differences between cores are listed by name. Timing and PNG encoding can affect hashes. Inspect the frames before concluding that gameplay differs.

## Read the evidence

The offline HTML and `verification.json` live under `artifacts/<ROM SHA-256>/rehearsals/<run>/`. Each replay has its own `replays/<run>/trace.json` with core revision, binary hashes, commands, inputs and PNG hashes. The JSON report binds those traces and the static HTML by SHA-256. Keep these private alongside the original local project. Rehearsal never exports a ROM to removable storage.

Each [restart simulation](mister-mock.md#process-restart-exercise) uses an independent disposable mock target and the tested ROM. Success means the four expected outcomes occurred. It includes an interrupted write whose read-back mismatches and an unacknowledged write whose bytes match. Neither is retried. Programming, boot, controller feel, audio and save persistence on the actual bench remain unverified.
