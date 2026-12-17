# 0010 · Test plugin visibility, selection and execution separately

Accepted for local development, 2026-12-17.

The [installation check](../../tools/check_codex.py) exercises plugin loading and direct MCP calls. It cannot tell whether a plain-language turn presents those tools to a model. A successful model choice alone also cannot prove that the tool ran. Keep independent checks for each layer.

1. Test a fresh installation and a [selection change](../../tools/check_refresh.py). Pin the staged UUIDs alongside the folder paths. This catches a different game at a previously configured path when the server restarts. A copy retaining the same UUID is still the same logical project.
2. Inspect actual CLI requests using a temporary [local provider](https://developers.openai.com/codex/config-advanced/). The [routing fixture](../../tools/check_routing.py) uses two ephemeral read-only turns and synthetic responses. Verify the skill listing and tool namespace, pass the listed UUID to inspection, and require the installed skill body on explicit invocation. The model name selects a CLI request format. No hosted model generates those responses.
3. Evaluate model choices independently. In one local trial an agent received only the plain question, the available SNES tool descriptions and then each result. A temporary relay forwarded its read-only decisions to the CLI. It selected listing and inspection in order, then correctly reported a missing test history. This is a small assisted trial. The repeatable fixture scripts its choices.

Avoid using a personal model account, active desktop installation or private project data for routine regression tests. The fixture needs a loopback listener and the installed CLI. It keeps requests in memory and supplies no credentials. It makes no general guarantee about background activity by the CLI. The checks are sensitive to changes in request formats, namespacing and client versions.

Revisit live client evaluation when a dedicated test profile is available. Verify ambiguous titles, changed sources, untrusted display text, unrelated requests and explicit device boundaries before widening tool access. Keep the bridge read-only.
