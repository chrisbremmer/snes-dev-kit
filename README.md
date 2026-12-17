# SNES Dev Kit

A working name for an independent public project in development. The goal is to go from a new idea to a playable, original Super Nintendo or Super Famicom homebrew game with a reproducible local build, a controllable emulator and an optional path to compatible hardware.

**Two playable starters on Apple Silicon** · [Reef Run](examples/README.md) and [Orbit Drop](examples/orbit/README.md) are original 32 KiB SNES games. Source is public for inspection. No distribution license or packaged release yet.

## Play locally

Start in a trusted checkout on an Apple Silicon Mac with Git, Apple clang, make and Python 3.9+ available. First setup needs GitHub access. Review [dependency terms](docs/software.md) before use. Setup fetches fixed Git commits, checks commit IDs and object integrity, then builds under ignored local directories. It does not verify publisher signatures. Use fresh dependency directories for a clean build.

```sh
tools/setup.sh
tools/check.sh
python3 tools/reef.py play
```

Open the printed private URL in one browser tab. **Enter** starts, pauses or resumes. **Arrow keys** swim. Collect three stars, then press **R** for the title. Click Start to enable browser audio if needed. Ctrl-C stops the server. Rebuild and relaunch after editing. The server holds the exact ROM loaded at launch. No cloud service or cartridge needed after setup.

The check builds twice, compares bytes, validates the image and runs a scripted playthrough in bsnes-mercury Accuracy. Find the playable file in `build/reef.sfc` and evidence in `artifacts/<ROM SHA-256>/runs/<run>/bsnes/`. For an optional **personal noncommercial** Snes9x comparison, use `tools/setup.sh --both` and `tools/check.sh --both`. See [verified results and limits](STATUS.md).

## Develop and review

[Create an editable starter](docs/sdk.md) with the project CLI or follow the [Codex starter skill](.agents/skills/snes-starter/SKILL.md). Each project includes its own [runtime](docs/runtime.md) and graphics encoder. See [cartridge profiles](docs/cartridge.md), [asset budgets](docs/assets.md) and [optional gamepad input](docs/gamepad.md). Both starters use trusted source. After the full review, run `python3 tools/preview.py build/orbit.sfc` and use Left and Right to catch three falling capsules. Enter starts or pauses. R resets.

For the full offline review after setup, run `python3 tools/review.py` from the root with Node available for simulated browser tests. Use `--both` only with the optional noncommercial comparator. This runs unit tests, creates and rebuilds both temporary starters, checks [Orbit Drop’s win and loss](docs/orbit-check.md) and Reef Run’s playthrough, and compares both digests with the [read-only MCP inspectors](docs/bridge.md). Reef Run also exercises [simulated MiSTer recovery](docs/mister-mock.md). No physical devices, network connection or plugin installation required. See [Project HQ review roles](docs/decisions/0003-project-hq.md).

## Research

- [Multi-console shopping list](docs/multi-console.md) and [original SNES qualification bench](docs/first-bench.md)
- [Hardware, US costs, USB, SD, standalone cartridges and saves](docs/hardware.md)
- [Toolchains, consoles, asset and audio pipelines, emulators and licensing](docs/software.md)
- [SDK, Codex, MCP, preview security and library boundaries](docs/clients.md)
- [Local changes](CHANGELOG.md)

## Start here

- [First session brief](docs/KICKOFF.md) covers the research questions, prototype and evidence to deliver.
- [Current status](STATUS.md) records the last verified result, remaining risks and next step.
- [Roadmap](ROADMAP.md) separates the first playable milestone from longer-term features.
- [Decision log](docs/decisions/README.md) records choices and the evidence behind them.
- [Working agreements](AGENTS.md) cover repo boundaries, safety, licensing and testing.

Use **Project HQ** for coordination. Keep product decisions and repeatable instructions in this repository so later sessions can pick up a task independently. Future standalone games belong in their own repositories. The tooling should work locally with or without an AI client.

This project is independent of Nintendo, OpenAI and ModRetro.
