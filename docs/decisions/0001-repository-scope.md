# 0001 · Repository and workspace boundaries

Accepted 2026-12-17

The immediate goal is to shorten the path between a game idea and an independently reproducible SNES build. The owner wants one place to coordinate the toolset while preserving existing game projects.

Keep one local Git repository and one pinned Codex project for the toolkit. Use Project HQ as the coordinating thread. Related long-lived threads can share source and decisions. Temporary investigations stay with task agents. Keep independent games in their own repositories and the first small demonstration in this one.

The alternative of separate repositories for each tool would add release coordination before stable interfaces exist. Splitting later remains an option for licensing, ownership or distribution reasons. The Cabinet can consume a future documented adapter, but is not a dependency. No new sidebar sections are needed until real SNES games or historical reference chats exist.
