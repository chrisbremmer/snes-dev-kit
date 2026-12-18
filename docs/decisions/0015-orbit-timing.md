# 0015 · Keep timer-based audio experimental

Accepted · 2026-12-17

Keep assembly and the current sound driver as the default. Retain the [timed audio pair](../../experiments/orbit-c/audio.md) for regression research. Both emulators produced identical PCM within that pair across the tested gameplay route. A queue alone and a timer with same-update dispatch each left differences on at least one core.

The timer trial costs three direct-page bytes and adds 16 linked bytes to the assembly reference or 22 to the guarded hybrid. It delays a note by one update plus timer service time. The original single voice already has competing events. The experiment explicitly keeps only the last pending pitch. A sequence number prevents repeated key-on for an unchanged command, but cannot prove delivery.

The [stack observations](../../experiments/orbit-c/stack.md) and [draw timing measurements](../../experiments/orbit-c/vblank.md) concern separate builds. Recheck them on any adoption candidate. Before changing the shared runtime, exercise adjacent notes, simultaneous cues, sequence wrap, paused or reset gameplay and the second starter. Evaluate latency and sound on a separately authorized physical bench. Retain the original reference hashes until a reviewed change is intentional.
