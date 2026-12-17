# Emulator captures

[Back to the project](../../README.md) · [Build and test results](../../STATUS.md)

These unedited 256 × 224 PNGs come from the bsnes-mercury Accuracy core at revision `79d7f9de`. Each column follows one original game from its title screen to a win.

| Reef Run | Orbit Drop |
|:---:|:---:|
| ![Reef Run title and Press Start prompt](reef-title.png) | ![Orbit Drop title and Press Start prompt](orbit-title.png) |
| ![Fish swimming right toward the first star](reef-right.png) | ![Ship moving right to catch the first capsule](orbit-right.png) |
| ![Reef Run You Win screen](reef-win.png) | ![Orbit Drop Win screen](orbit-win.png) |

## Reproduce the frames

After [setup](../../README.md#play-your-first-game), run `python3 tools/review.py` from the repository root. The published frames came from the bsnes portion of `python3 tools/review.py --both` on Apple Silicon macOS. The optional second core is unnecessary for these frames.

| Starter | ROM SHA-256 |
|---|---|
| [Reef Run](../../examples/README.md) | `bd4780741c23f0f3eb2283e03236782cf8d5b463404cac3ac1952fd6d904b6c4` |
| [Orbit Drop](../../examples/orbit/README.md) | `7c22da2de8d5104afdbf193f88c229332d407e1892d858de7e330cb767fba0fe` |

Find the matching run under `artifacts/<ROM SHA-256>/runs/<run>/bsnes/`. The suffixes `title`, `right` and `win` correspond to the scene names in `trace.json`. Each trace includes controller inputs, frame counts and PNG hashes. The gallery files match the recorded hashes byte for byte. To compare locally, run `shasum -a 256 docs/screenshots/*.png` from the root and check against the trace. PNG encoders can differ across environments.
