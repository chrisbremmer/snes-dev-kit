# 0005 · Keep C movement experimental

Accepted for the two local starters, 2026-12-17.

Keep assembly as the default. In the [Orbit movement comparison](../../experiments/orbit-c/README.md), the optional cc65 compiler builds from the same pinned checkout. The resulting C call costs ten more linked bytes and two hardware stack bytes. The longest movement path increases from an estimated 30 to 43 CPU cycles. That cost is small, but the call depends on the inspected instruction sequence, including how cc65 handles address zero. A different expression could introduce runtime dependencies or index-width assumptions. The experiment rejects unreviewed compiler output.

Both cores produced matching video within each assembly and hybrid pair across a 492-step replay. This covers one game route. It does not measure VBlank headroom or prove equivalence for every input. See [results](../../STATUS.md).

A general C interface would need a defined calling convention, reserved memory, stack checks and review of any linked library. A separate 65816 toolchain such as the one used by [PVSnesLib](../software.md) adds dependencies but could support more natural gameplay code. Revisit after testing a larger update loop, boundary inputs, stack use and frame timing. Keep the starter build independent of this experiment.
