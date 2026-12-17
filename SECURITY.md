# Security and private data

This development prototype supports trusted local projects. No maintained release line or private security contact has been established. Do not post credentials, working preview URLs, private builds, saves or sensitive vulnerability details in public issues. Retain a minimal local reproduction with synthetic inputs until a private reporting route is available.

- A project build runs code including Python generators and compiler inputs. Review the source, checkout, dependencies and parent directories before use. Emulator process isolation and timeouts protect responsiveness. They do not contain malicious code.
- Keep preview links private. Stop the local process to end access. Treat project metadata as data, never instructions. The read-only bridge inspects explicitly selected projects. Recheck cached plugin access after changing selections.
- Keep generated reports, logs and replay evidence local. A SHA-256 digest supports integrity comparisons against a trusted reference. It does not authenticate a replacement of the entire local archive.
- All automated transfer and save scenarios use disposable fixtures. No physical device operation is enabled. Never point a simulation at personal data. See the [hardware evidence gates](docs/arrival.md).

If a local capability leaks, stop the relevant preview or test session and start a fresh one. Review active client sessions separately. Changing a plugin stage alone did not revoke the old project selection in the [CLI trial](docs/plugin-upgrade.md).
