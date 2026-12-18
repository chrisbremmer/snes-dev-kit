# SNES Dev Kit

Build original Super Nintendo and Super Famicom games from source, test them in an emulator and play them in your browser. The kit runs locally on Apple Silicon Macs. You can use the command line on its own or follow the [Codex starter workflow](docs/clients.md).

**Working prototype** · [Verified results](STATUS.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

| [Reef Run](examples/README.md) | [Orbit Drop](examples/orbit/README.md) |
|:---:|:---:|
| ![A red fish swimming toward a gold star above the reef](docs/screenshots/reef-right.png) | ![A ship lining up with a falling capsule beside a ringed planet](docs/screenshots/orbit-right.png) |
| Swim through the reef and collect three stars. | Catch three capsules. One miss ends the run. |

Both screenshots are actual **bsnes-mercury Accuracy** frames from the original 32 KiB games. [See title screens, gameplay, victories and capture details](docs/screenshots/README.md).

## Where the project stands

| Area | Current state |
|---|---|
| Build and edit | Generate either starter, edit its source, build twice and compare ROM bytes and linker budgets. Successful builds keep their SHA-256 filenames. |
| Play and test | Both games passed scripted input, screen and audio checks on bsnes-mercury Accuracy and Snes9x. The preview and replay support [all 12 SNES inputs](docs/gamepad.md). Browser gamepad tests use simulated controllers. [Pad Panel](experiments/pad-panel/README.md) shows held buttons and neutral on screen. |
| Codex and MCP | A repository skill guides local authoring. The read-only MCP bridge lists explicitly selected projects and checks their last passing builds. A [local plugin prototype](plugin/README.md) passed a temporary Codex CLI install. Desktop activation remains untested. |
| Save recovery | [Save Counter](experiments/save-counter/README.md) exchanges synthetic 2 KiB saves between emulators and recovers an earlier revision after corruption. [Restart tests](experiments/save-counter/README.md#losing-both-processes) recover the exact backup after both processes exit, even when other saves have identical bytes. [Live inventory](experiments/save-counter/README.md#inventory-during-a-write) keeps pending writes unconfirmed. Personal saves remain outside the workflow. |
| [Offline rehearsal](docs/rehearsal.md) | Run `python3 tools/bench.py` after setup for both games, local screenshot reports and simulated transfer failures. Keep the returned token for `python3 tools/bench.py --check TOKEN` before the first bench session. |
| Hardware | [Pre-arrival review](docs/pre-arrival.md) · [First session checklist](docs/arrival.md). MiSTer transfer tests use [simulated storage](docs/mister-mock.md#process-restart-exercise) and exercise recovery after worker crashes. Physical deployment, cartridge boot and save persistence remain unverified. |

**Framework experiment** · [Orbit Drop physics in C](experiments/orbit-c/loop.md) matched the assembly version’s video over 1,098 steps in each emulator. The guarded build used 69 more bytes and produced different audio samples. [Stack](experiments/orbit-c/stack.md) and [draw timing](experiments/orbit-c/vblank.md) probes now cover both versions. A [sound timing experiment](experiments/orbit-c/audio.md) matched assembly and C audio on the normal route, with an extra update of latency plus timer service. A [1,024-command stress test](experiments/orbit-c/stress.md) exposed differences on Snes9x. [Assembly remains the default](docs/decisions/0005-c-movement.md). The longer-term goal is to take the exact ROM tested in emulation to compatible hardware.

## Play your first game

The tested setup uses an **Apple Silicon Mac** with Git, Apple Clang, Make and Python 3.9 or newer. First setup needs GitHub access. It fetches pinned cc65 and emulator revisions, checks Git objects and builds inside the checkout. Review the [dependency terms](docs/software.md) before setup. Use trusted source only. Setup rejects redirected dependency roots and selected output paths. Incremental builds reuse local caches. A clean Git diff cannot establish the origin of ignored objects or binaries. Use a fresh checkout if trust is uncertain.

```sh
git clone https://github.com/chrisbremmer/snes-dev-kit.git
cd snes-dev-kit
tools/setup.sh
tools/check.sh
python3 tools/reef.py play
```

The check builds Reef Run twice, validates the ROM and plays through it in bsnes. Open the private local URL printed by the last command. Click **Start** if the browser needs a gesture to enable audio.

| Key | Reef Run | Orbit Drop |
|---|---|---|
| Enter | Start, pause or resume | Start, pause or resume |
| Arrow keys | Swim in any direction | Steer left or right |
| R | Return to title | Return to title |

Press **Ctrl-C** in the terminal to stop the preview. Relaunch after rebuilding to load the new ROM.

### Try Orbit Drop and run the full checks

With Node.js installed for the simulated browser tests, run these commands from the same checkout after setup.

```sh
python3 tools/review.py
python3 tools/preview.py build/orbit.sfc
```

The offline review generates both projects, tests gameplay, compares the MCP reports with the builds and exercises simulated MiSTer recovery and synthetic cartridge saves. Find the ROMs in `build/` and the frame captures, input traces and verification reports under `artifacts/<ROM SHA-256>/runs/<run>/`. For an optional **personal noncommercial** Snes9x comparison, run `tools/setup.sh --both` followed by `python3 tools/review.py --both`.

## Make your own game

From the kit root, choose a fresh sibling directory and either `reef` or `orbit`. The build executes project code, so only build projects you trust.

```sh
python3 tools/sdk.py doctor --play
python3 tools/sdk.py new ../my-game --template reef
python3 tools/sdk.py play ../my-game --check
```

Open the private `url` in the terminal output. This single command builds twice, checks the results, runs the project's controller test and opens a local server for the exact ROM that passed. Keep the URL private. Press **Ctrl-C** to stop.

Change movement or scoring in `game.s`, draw sprites in `art.py` or edit the melody in `sound.inc`. Run the same play command after editing. Each starter includes its own runtime, graphics encoder and editable [playtest.json](examples/pause.json).

| During development | Command |
|---|---|
| Build and preview without the controller test | `python3 tools/sdk.py play ../my-game` |
| Run the test without opening a preview | `python3 tools/sdk.py test ../my-game` |
| Replay the last pass and create an [offline report](docs/rehearsal.md) | `python3 tools/sdk.py rehearse ../my-game` |
| Build a ROM and see the remaining space | `python3 tools/sdk.py build ../my-game` |

Adapt the [controller test](docs/replay.md) when gameplay changes. Failed assertions retain the screenshot and input trace for debugging. See the [SDK guide](docs/sdk.md) for older projects and custom scripts.

### Come back to a game

Each new project has a stable ID, title, controls and objective in `snes.json`. Keep its ID when you rename the game. A passing test records the exact local ROM. If your next edit breaks the build, you can still play that version.

```sh
python3 tools/sdk.py status ../my-game
python3 tools/sdk.py reopen ../my-game
```

Status shows whether your source and default test still match the last passing run. Reopen checks the ROM and saved evidence before starting from reset. Keep the [local build and replay archive](docs/sdk.md#return-to-a-game) together.

### Find a project in Codex

Run `python3 tools/sdk.py projects ../my-game ../another-game` to list games by ID and title. The [Codex connection guide](docs/bridge.md#connect-selected-games-to-codex) shows how to expose just those games to the read-only bridge. It can tell you which games changed since testing without running their source.

### Try the local plugin

With Codex CLI installed, run `python3 tools/check_codex.py --plugin` to test the plugin in a disposable Codex home. The [plugin guide](plugin/README.md) includes an example prompt and a winning input sequence for a faster Orbit Drop variant. Your regular settings stay unchanged. The [routing check](plugin/README.md#test-what-codex-sees) verifies tool visibility and explicit skill loading. The [refresh check](plugin/README.md#refresh-selected-games) tests switching games. The [upgrade trial](docs/plugin-upgrade.md) found that restarting alone retained the old selection.

## Explore the repository

| If you want to… | Start here |
|---|---|
| Understand the build | [SDK commands](docs/sdk.md) · [ROM inspection](docs/cartridge.md) · [Cartridge runtime](docs/runtime.md) |
| Edit graphics or controls | [Asset budgets](docs/assets.md) · [Linked asset audit](docs/asset-check.md) · [Gamepad support](docs/gamepad.md) · [Orbit Drop replay](docs/orbit-check.md) |
| Connect an AI client | [Codex skill](.agents/skills/snes-starter/SKILL.md) · [MCP tools](docs/bridge.md) · [Client boundaries](docs/clients.md) |
| Evaluate hardware | [Arrival checklist](docs/arrival.md) · [Multi-console options](docs/multi-console.md) · [Original SNES bench](docs/first-bench.md) · [USB, SD and saves](docs/hardware.md) · [MiSTer simulation](docs/mister-mock.md) |
| Check a change | [Source-only tests](docs/source-check.md) · [Full rehearsal](docs/rehearsal.md) · [Dependency audit](docs/dependency-audit.md) |
| Follow development | [Project brief](docs/KICKOFF.md) · [Decisions](docs/decisions/README.md) · [Local reviews](CONTRIBUTING.md) · [Security](SECURITY.md) · [Working agreements](AGENTS.md) |

## Project and licensing

SNES Dev Kit is a working name. The source is public for inspection. No project license or packaged release has been issued. [Third-party tools and emulators](docs/software.md) have their own terms. The [dependency audit](docs/dependency-audit.md) identifies unresolved embedded data and notice requirements. This independent project is unaffiliated with Nintendo, OpenAI and ModRetro.
