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
| Play and test | Both games passed scripted input, screen and audio checks on bsnes-mercury Accuracy and Snes9x. The browser preview supports keyboard input. Gamepad tests used simulated controllers. |
| Codex and MCP | A repository skill guides local authoring. The read-only MCP prototype lists starters and inspects the two reference builds. No packaged plugin yet. |
| Hardware | MiSTer transfer and recovery tests run in memory. Physical deployment, cartridge boot and save persistence remain unverified. |

**Latest experiment** · [Orbit Drop movement in C](experiments/orbit-c/README.md) matched the assembly version’s video across 492 steps on each emulator. It used ten more bytes. [Assembly remains the default](docs/decisions/0005-c-movement.md). The longer-term goal is to take the exact ROM tested in emulation to compatible hardware.

## Play your first game

The tested setup uses an **Apple Silicon Mac** with Git, Apple Clang, Make and Python 3.9 or newer. First setup needs GitHub access. It fetches pinned cc65 and emulator revisions, checks Git objects and builds inside the checkout. Review the [dependency terms](docs/software.md) before setup. Use trusted source only.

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

The offline review generates both projects, tests gameplay, compares the MCP reports with the builds and exercises simulated MiSTer recovery. Find the ROMs in `build/` and the frame captures, input traces and verification reports under `artifacts/<ROM SHA-256>/runs/<run>/`. For an optional **personal noncommercial** Snes9x comparison, run `tools/setup.sh --both` followed by `python3 tools/review.py --both`.

## Make your own game

From the kit root, choose a fresh sibling directory and either `reef` or `orbit`. The build executes project code, so only build projects you trust.

```sh
python3 tools/sdk.py doctor
python3 tools/sdk.py new ../my-game --template reef
python3 tools/sdk.py build ../my-game
```

Copy the exact `artifact` path from the build JSON into the preview command in place of `PATH_TO_ROM`.

```sh
python3 tools/preview.py "PATH_TO_ROM"
```

Change movement or scoring in `game.s`, draw sprites in `art.py` or edit the melody in `sound.inc`. Rebuild and preview the new artifact. Each starter includes editable copies of the runtime and graphics encoder. The bundled replays cover the original games. Changed rules need their own gameplay checks.

### Test an edited game

Run a [scripted controller test](docs/replay.md) on the exact ROM you just built. The [sample script](examples/pause.json) works with both original starters. Adapt the inputs and expected frames when you change gameplay.

```sh
python3 tools/replay.py "PATH_TO_ROM" examples/pause.json
```

The runner saves screenshots, controller inputs and the ROM hash in a private run directory. If a check fails, open the last captured frame to see what happened.

## Explore the repository

| If you want to… | Start here |
|---|---|
| Understand the build | [SDK commands](docs/sdk.md) · [ROM inspection](docs/cartridge.md) · [Cartridge runtime](docs/runtime.md) |
| Edit graphics or controls | [Asset budgets](docs/assets.md) · [Gamepad support](docs/gamepad.md) · [Orbit Drop replay](docs/orbit-check.md) |
| Connect an AI client | [Codex skill](.agents/skills/snes-starter/SKILL.md) · [MCP tools](docs/bridge.md) · [Client boundaries](docs/clients.md) |
| Evaluate hardware | [Multi-console options](docs/multi-console.md) · [Original SNES bench](docs/first-bench.md) · [USB, SD and saves](docs/hardware.md) · [MiSTer simulation](docs/mister-mock.md) |
| Follow development | [Project brief](docs/KICKOFF.md) · [Decisions](docs/decisions/README.md) · [Working agreements](AGENTS.md) |

## Project and licensing

SNES Dev Kit is a working name. The source is public for inspection. No project license or packaged release has been issued. [Third-party tools and emulators](docs/software.md) have their own terms. This independent project is unaffiliated with Nintendo, OpenAI and ModRetro.
