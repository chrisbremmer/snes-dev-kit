# Browser controller input

The preview starts with keyboard input. The optional **Use gamepad** box unlocks audio and enables polling while the page has focus. The browser may require a button press before exposing a controller. Deselect the box to stop polling. This path is simulated-only during kickoff. No hardware has been qualified.

The first connected device with [standard browser mapping](https://www.w3.org/TR/gamepad/#remapping) provides D-pad directions (buttons 12–15), Start (9) and Select (8). The preview combines them with keyboard input into the existing one-byte mask. No analog sticks, remapping, vibration or identifiers are used. Missing API access, disconnect or nonstandard mapping contributes zero bits. An attached second standard controller can take over after a disconnect.

Run `node tests/gamepad.js` from the repository root. Node is optional for this test and unnecessary for preview playback. The test evaluates the page script with mock browser APIs, synthetic presses and a fake frame transport. It checks opt-in, standard mapping, release, keyboard taps, diagonals, focus loss, disconnection and blocked access. Browser permissions, physical button labels, latency and audio quality remain untested.
