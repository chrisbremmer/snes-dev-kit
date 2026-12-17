# 0009 · Stage a private Codex plugin

Accepted for local testing, 2026-12-17.

Keep the SDK independent of Codex. Stage a fresh local marketplace from a small template and the existing skill. The installed skill cannot use the repository skill’s relative paths from the plugin cache. The staging tool replaces that single instruction and stores the trusted checkout path in a private data file. It composes the MCP command as separate arguments for a fixed interpreter and script. No build artifacts, user configuration or credentials are copied.

The [OpenAI packaging guide](https://developers.openai.com/plugins/build/plugins) describes portable and compatibility layouts. In our Codex CLI 0.178.0 trial, the root plugin.json and mcp.json experiment exposed the skill but no MCP tools. The compatibility layout with .codex-plugin/plugin.json and an explicit .mcp.json exposed both. Use the latter for this prototype. This is a result for the tested client and files only.

Compared with a self-contained plugin, staging keeps dependencies local and avoids distributing native code. The tradeoff is that absolute paths can become stale. Use a fresh disposable home to verify discovery. The check has no separate MCP registration that could mask a packaging failure. Revisit portable packaging after testing another client version, and test replacement of cached paths before supporting persistent upgrades. Keep desktop configuration and public releases separate.

See [test and staging instructions](../../plugin/README.md).
