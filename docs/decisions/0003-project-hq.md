# 0003 · Project HQ and independent review

Accepted for local development, 2026-12-17.

Keep one Codex project and the existing Project HQ chat. The sidebar already groups chats by project. Additional sections or a long-running chat per agent would split decisions across several histories. Start a durable thread only when a workstream needs its own continuing decisions or device evidence. Give independent games their own repositories. Use STATUS.md for handoff and ROADMAP.md for priorities.

Use the [project-scoped agent definitions](https://developers.openai.com/codex/subagents/) under .codex/agents. Roles inherit the session's settings. Review-only instructions are behavioral guidance, not a filesystem sandbox. No global config or MCP registration required. Use temporary workers when authorized, with HQ responsible for integration.

| Phase | Owner | Evidence required |
|---|---|---|
| Scope | HQ | Check Git state, assign disjoint files and agree on inputs, outputs, supported formats and failure cases. |
| Implementation | kit_builder | Include a success case and negative tests. Record exact commands, limits and unresolved claims. |
| Independent review | rom_reviewer | Reproduce the source hash chain, inspect resource limits and compare input with real frames and PCM. |
| Independent review | boundary_reviewer | Trace untrusted data, path handling, approvals, overwrite risks and ambiguous mock outcomes. |
| Integration | HQ | Resolve findings, rerun affected tests, inspect staged paths and keep generated artifacts private. Update status before handoff. |

No reviewer approves their own change. With limited capacity, rotate owners into unrelated reviews. Review before integrating changes to checksums, golden images or permission boundaries. Never regenerate an expected output simply to pass a test.

The first rotation found missing target validation, unstable media references and ambiguous JSON. Keep the corresponding regressions. A single worker would cut coordination costs but lose the independent checks. Revisit when parallel edits regularly overlap or one workstream needs a separate release cycle.
