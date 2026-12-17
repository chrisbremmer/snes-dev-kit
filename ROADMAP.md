# Roadmap

## First session · local baseline complete, 2026-12-17

See [results and unresolved risks](STATUS.md). No physical qualification or release implied.

1. **Feasibility.** Assess hardware, existing tools, emulator automation, plugin integration, licensing, cost and community needs. Document sources, risks, comparisons and an initial architecture.
2. **First playable build.** Compile an original ROM on macOS, validate the artifact, capture real emulator output, test deterministic controller input and document how to repeat the build from a clean checkout. See [kickoff acceptance criteria](docs/KICKOFF.md).

## After the first build

3. **Local development tools (next).** Project generator, environment diagnostics, deterministic builds, bounded asset conversion, ROM inspection, resource reports and retention of good builds.
4. **AI clients.** A shared CLI and MCP implementation, Codex plugin and scoped skills, interactive previews, automated playtests, captures and debugger support where verified.
5. **Hardware adapters.** Documented transports, explicit target selection, review, save precautions, protected deployment and original-operation recovery. Test with mocks. Request separate authorization for any physical qualification.
6. **Reusable framework.** Build game systems and examples from demonstrated needs. Test graphics and audio budgets and compatibility. Keep advanced low-level access.
7. **Distribution.** Select branding and license with the owner, review dependencies and notices, then prepare releases, tutorials, CI, community documentation and an optional desktop integration.

Revisit the sequence when technical evidence warrants it. Hardware availability must never block independent work on the software.
