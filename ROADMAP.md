# Roadmap

## First session · local baseline complete, 2026-12-17

See [results and unresolved risks](STATUS.md). No physical qualification or release implied.

1. **Feasibility.** Assess hardware, existing tools, emulator automation, plugin integration, licensing, cost and community needs. Document sources, risks, comparisons and an initial architecture.
2. **First playable build.** Compile an original ROM on macOS, validate the artifact, capture real emulator output, test deterministic controller input and document how to repeat the build from a clean checkout. See [kickoff acceptance criteria](docs/KICKOFF.md).

## After the first build

3. **Local development tools (in progress).** [Starter CLI](docs/sdk.md) and reviewed demo builds work. Both starters include editable tests. [Pad Check](experiments/pad-check/README.md) verifies all 12 digital inputs in both cores. SDK play can require a passing replay and then preview the same ROM. [Preview diagnostics and project return](docs/decisions/0007-project-return.md) are available. The SDK and bridge now share explicit project selection. [Offline rehearsal](docs/rehearsal.md) validates the last passing build and generates local visual reports. Scope includes project generator, environment diagnostics, deterministic builds, bounded asset conversion, ROM inspection, resource reports and retention of good builds.
4. **AI clients.** [Read-only stdio catalog and two inspectors](docs/bridge.md) tested. [Project skill](docs/clients.md) structurally validated. [Scripted input and visual assertions](docs/replay.md) work locally on edited starters in bsnes. [Codex CLI discovery and selection](docs/bridge.md) tested with temporary settings. [Local plugin](plugin/README.md) installation, skill discovery and MCP calls tested in a fresh CLI home. [CLI routing checks](plugin/README.md#test-what-codex-sees) and selection replacement by reinstall passed. Native desktop routing and automatic version upgrades remain open. Keep build and preview actions separate from read-only inspection.
5. **Hardware adapters.** [In-memory and worker restart simulations](docs/mister-mock.md) tested. The latter accepts a project's last passing ROM. [Synthetic save recovery](experiments/save-counter/README.md) passed across both cores. Recovery by operation ID survives loss of both coordinator and writer. Concurrent duplicate submissions commit once. Read-only inventory handles concurrent append-only writers without selecting a backup. Remaining scope includes documented transports, explicit target selection, review, save precautions, protected deployment and original-operation recovery. Test with mocks. Request separate authorization for any physical qualification.
6. **Reusable framework.** [Shared assembly runtime](docs/runtime.md) and graphics encoder verified in both games. [C movement trial](experiments/orbit-c/README.md) complete. [C physics](experiments/orbit-c/loop.md) matched video with measurable PCM differences. [Graphics and sound budgets](docs/asset-check.md) checked at link time. Measure timing and investigate audio differences before expanding C support. Keep advanced low-level access.
7. **Distribution.** Select branding and license with the owner, resolve [dependency audit findings](docs/dependency-audit.md), then prepare releases, tutorials, CI, community documentation and an optional desktop integration.

Revisit the sequence when technical evidence warrants it. Hardware availability must never block independent work on the software.
