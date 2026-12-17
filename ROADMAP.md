# Roadmap

## First session · local baseline complete, 2026-12-17

See [results and unresolved risks](STATUS.md). No physical qualification or release implied.

1. **Feasibility.** Assess hardware, existing tools, emulator automation, plugin integration, licensing, cost and community needs. Document sources, risks, comparisons and an initial architecture.
2. **First playable build.** Compile an original ROM on macOS, validate the artifact, capture real emulator output, test deterministic controller input and document how to repeat the build from a clean checkout. See [kickoff acceptance criteria](docs/KICKOFF.md).

## After the first build

3. **Local development tools (in progress).** [Starter CLI](docs/sdk.md) and reviewed demo builds work. Both starters include editable tests. SDK play can require a passing replay and then preview the same ROM. [Preview diagnostics and project return](docs/decisions/0007-project-return.md) are available. Next evaluate explicit local project selection for the read-only client. Scope includes project generator, environment diagnostics, deterministic builds, bounded asset conversion, ROM inspection, resource reports and retention of good builds.
4. **AI clients.** [Read-only stdio catalog and two inspectors](docs/bridge.md) tested. [Project skill](docs/clients.md) structurally validated. [Scripted input and visual assertions](docs/replay.md) work locally on edited starters in bsnes. Remaining scope includes a shared CLI and MCP implementation, Codex plugin and scoped skills, interactive previews, automated playtests, captures and debugger support where verified.
5. **Hardware adapters.** [In-memory SD simulation](docs/mister-mock.md) tested. Remaining scope includes documented transports, explicit target selection, review, save precautions, protected deployment and original-operation recovery. Test with mocks. Request separate authorization for any physical qualification.
6. **Reusable framework.** [Shared assembly runtime](docs/runtime.md) and graphics encoder verified in both games. [C movement trial](experiments/orbit-c/README.md) complete. Evaluate a larger gameplay loop before offering general C support. Test graphics and audio budgets and compatibility. Keep advanced low-level access.
7. **Distribution.** Select branding and license with the owner, review dependencies and notices, then prepare releases, tutorials, CI, community documentation and an optional desktop integration.

Revisit the sequence when technical evidence warrants it. Hardware availability must never block independent work on the software.
