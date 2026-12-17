# Reviewing a change

SNES Dev Kit is a provisional public source project. The project license and external contribution terms are undecided. Please hold outside code and asset submissions until those terms are published. This guide documents the current local review process.

1. Start with [current evidence](STATUS.md), [roadmap](ROADMAP.md) and the [decision records](docs/decisions/README.md). Keep examples small and original. Independent games live in their own repositories.
2. Use trusted code and project-local tools. Review the [dependency inventory](docs/dependency-audit.md). Record origin and applicable terms for every new dependency or asset. Keep compiled ROMs, emulator binaries, credentials, saves, generated reports and logs out of Git.
3. Add a positive example and a failure case. Run targeted tests first. Run the [indexed source check](docs/source-check.md) for a clean source rehearsal and `python3 tools/review.py` after native setup. The [game walkthrough](docs/rehearsal.md) covers a complete playthrough. Optional Snes9x checks are for personal noncommercial use.
4. For a ROM change, compare actual gameplay, recorded input, frames, sound and linked resources. Explain any changed expectations before updating a reference hash. Record the toolchain, exact ROM and known limitations. For a client change, test access boundaries, malformed requests, stale evidence and shutdown. Use disposable fixtures and simulated devices.
5. Request independent review of cartridge evidence and permission boundaries. Update affected guides and the changelog. Keep hardware observations separate from emulation and mock results.

See [security boundaries](SECURITY.md) for handling sensitive findings.
