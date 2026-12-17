# Local Codex plugin prototype

The plugin combines the [authoring skill](../.agents/skills/snes-starter/SKILL.md) with the [read-only project bridge](../docs/bridge.md). Authoring uses the SDK from a trusted local checkout. The bridge exposes inspection only. The plugin contains no ROM, emulator, compiler or deployment code.

## Try a temporary installation

From the kit root with Python 3.9+ and the Codex CLI on PATH, run

```sh
python3 tools/check_codex.py --plugin
```

The check creates a temporary game and a temporary Codex home. It adds a local marketplace, installs the plugin, checks the cached files and enabled skill, discovers five tools and calls both project tools in an ephemeral CLI app-server thread. It runs no model turn and removes the temporary home on exit. The original `python3 tools/check_codex.py` checks the standalone bridge separately.

Tested with Codex CLI 0.178.0 on Apple Silicon. Desktop activation and automatic model routing remain unverified. The [local upgrade test](../docs/plugin-upgrade.md) showed that a restart alone retained the old selection.

## Test what Codex sees

Run `python3 tools/check_routing.py` with the Codex CLI installed and permission to bind a temporary loopback port. It creates a disposable home and a synthetic game. It checks two independent turns from an empty working directory.

- A plain question about available SNES games must expose the skill name and all five tools. A local fixture requests the project list, extracts the returned ID and inspects that game.
- An explicit `$snes-dev-kit:snes-starter` mention must load the actual cached instructions. The name alone does not satisfy this check.

The fixture supplies scripted responses. It tests discovery and dispatch without relying on a model account. A separate [model choice trial](../docs/decisions/0010-plugin-routing.md) tested one question through a local relay. Automatic desktop routing is still unverified.

## Inspect a private local package

```sh
python3 tools/stage_plugin.py
```

The printed path is a fresh local marketplace under ignored `build/`. Staging makes no settings changes. To include project inspection, append `--project ../my-game` for each trusted SDK project you intend to expose. Without any selections, only the three starter tools are available.

Review the generated files under `plugins/snes-dev-kit/` before use. The manifest references the skill and the read-only MCP command. The adjacent `kit.json` points the cached skill back to the checkout. Paths in this package are machine-specific. **Keep the stage private.** Keep the kit and selected project paths trusted and stable for the life of the configuration. The bridge resolves folders on every startup. Restaging alone does not refresh an installed cache. No public release or persistent install is performed here.

## Refresh selected games

Run `python3 tools/check_refresh.py` to rehearse a selection change inside a single disposable home. It installs a stage for Reef Run, starts a client and checks that Orbit Drop is unavailable. It closes that client, removes the temporary plugin and marketplace registration, then adds a new local stage and reinstalls the same version. A fresh client must see only Orbit Drop and reject the old ID. The script never targets a regular installation.

Each newly staged launcher records the expected UUID alongside each selected folder. Replacing a folder with a different game blocks the bridge on restart. A copy retaining the UUID represents the same logical game. The checks assume trusted local paths. Old cached launchers do not acquire pins by restaging. A fresh installation and restart are required to use updated arguments. [Selection policy](../docs/decisions/0008-project-selection.md)

## Rehearse an upgrade

Run `python3 tools/check_upgrade.py` for the [isolated version change](../docs/plugin-upgrade.md). Changing staged files and restarting the CLI left the previous game visible in the trial. Repeating the local add and starting a fresh client exposed the replacement and rejected the old ID. Recheck access after every change. This does not revoke an existing live session.

## Authoring trial

Try this prompt with the [repository skill](../.agents/skills/snes-starter/SKILL.md) from a trusted kit checkout.

> Create a disposable Orbit Drop variant called Dusk Drop. Give it a twilight sky and a mint ship. Make capsules fall 50% faster and prove a win with a controller replay.

In the local trial a Codex agent changed the title, added a K glyph, edited the palette and changed the fall step from two to three pixels. The normal Orbit timing no longer applied. [Dusk Drop’s replay](dusk-playtest.json) exercises a faster route and checks that the victory frame freezes. It targets this specific local design. A separate generation can produce different art or timing. Review the actual frames before choosing expected hashes.

To reproduce the specific ROM from a fresh Orbit project, change both title strings to DUSK DROP, pad the assembly header with 12 spaces, add `'K':'9aca9'` to FONT and add one more `inc py` at `@fall`. Use this 16-color palette in art.py in the order shown.

```text
130b2e 271548 462356 803b70 d65476 ff9084 ffad62 ffe884
fffbde 54f8ef 2ab2ce 7350a4 d3aeff 9678dc 544584 58ff99
```

Run `python3 tools/sdk.py test PROJECT --script plugin/dusk-playtest.json` from the kit root. The test expects the following sequence.

| Input | Frames |
|---|---:|
| Neutral | 100 |
| Start | 3 |
| Right | 27 |
| Neutral | 25 |
| Left | 54 |
| Right | 43 |
| Neutral | 27 |
| Left after win | 14 |

The trial verified a natural-language edit using the repository skill. The separate temporary installation test verified that Codex loaded the packaged skill and bridge. See [evidence](../STATUS.md) and the [packaging decision](../docs/decisions/0009-local-plugin.md).
