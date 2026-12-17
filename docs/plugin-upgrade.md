# Local plugin replacement

On 2026-12-17, Codex CLI 0.178.0 on the development Mac kept the old project selection after the staged plugin changed and the app-server restarted. Repeating the local plugin add command refreshed the selection. **Editing a local marketplace alone left the old project accessible in this trial.**

## Reproduce privately

From the kit root with Codex CLI on PATH, run `python3 -B tools/check_upgrade.py`. This optional check creates two disposable projects, a local marketplace and a temporary home for HOME, CODEX_HOME and TMPDIR. Analytics are disabled in its temporary configuration. There is no standalone MCP registration, remote marketplace setup, credential input or model turn. The CLI may warn about skipped helper aliases under temporary directories.

| Fresh app-server session | Selected project | Rejected by ID | Cached skill version directory |
|---|---|---|---|
| Initial local install | Reef Run | Orbit Drop | 0.1.0 |
| Same marketplace edited in place, then restart | Reef Run | Orbit Drop | 0.1.0 |
| Explicit local add repeated, then restart | Orbit Drop | Reef Run | 0.1.1 |

The script changes the temporary manifest version, adds a skill marker and replaces the staged MCP project arguments. It runs `codex plugin add snes-dev-kit@snes-local --json` inside the disposable home without removing the plugin or marketplace first. The old version directory disappeared and the new manifest, skill, kit pointer and MCP configuration matched staged bytes. Each session checks skill discovery, all five tool names, listing, inspection by ID and rejection of the excluded ID.

The version bump is a fixture only. The checked-in template stays at 0.1.0. Neither a previous session's access nor the erasure of all historical data was tested. There is no desktop, background update, same-version refresh, interrupted upgrade or rollback guarantee. Recheck behavior when the CLI or template changes. The [separate removal and reinstall test](../tools/check_refresh.py) covers a different selection change.
