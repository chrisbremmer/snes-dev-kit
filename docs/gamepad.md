# Controller input

The local preview and [scripted replay](replay.md) accept all 12 digital inputs on controller 1. The two starter games still use movement, Start and Select. Each game decides what to do with the other buttons.

| SNES | Keyboard | Standard gamepad position | Replay name |
|---|---|---|---|
| D-pad | Arrow keys | D-pad (12–15) | `up`, `down`, `left`, `right` |
| Start | Enter | Center right (9) | `start` |
| Select | R | Center left (8) | `select` |
| B | Z | Bottom (0) | `b` |
| A | X | Right (1) | `a` |
| Y | A | Left (2) | `y` |
| X | S | Top (3) | `x` |
| L | Q | Left bumper (4) | `l` |
| R | W | Right bumper (5) | `r` |

Keyboard positions use browser key codes. The gamepad layout follows [standard browser button positions](https://www.w3.org/TR/gamepad/#remapping). Printed labels can differ. Checking **Use gamepad** enables polling while the page has focus and unlocks audio. Press a button if the browser has yet to expose a controller. The first connected standard controller contributes input alongside the keyboard. Disconnecting it can let another standard controller take over. Missing API access and nonstandard controllers contribute no input. There is no vibration, analog input, device identification or remapping.

## Game code

The [shared runtime](runtime.md) samples B and Y in the upper two bits of `held`. Its `pressed` byte reports new presses. Inside `update`, read the other four buttons from the upper nibble of `$4218` after the automatic controller read. A, X, L and R have masks `$80`, `$40`, `$20` and `$10` respectively. For example, branch while A is held with an 8-bit accumulator.

```asm
    lda $4218
    and #$80
    bne jump_held
```

Track the previous nibble in your own game state for single presses. The host sends controller bits in a different order. Bits 0 through 11 are B, Y, Select, Start, Up, Down, Left, Right, A, X, L and R.

## Checks

Run `node tests/gamepad.js` to exercise the page with simulated browser APIs, synthetic keys and a fake frame transport. Run [Pad Check](../experiments/pad-check/README.md) to test the ROM and host in emulation. Hardware controllers, browser permission prompts, latency and audio quality are unqualified.
