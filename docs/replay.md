# Scripted controller tests

Use a JSON script to repeat inputs on a trusted, locally built 32 KiB starter. The runner launches bsnes-mercury Accuracy in a fresh process and saves the final frame of every step. It accepts the exact artifact from [SDK build](sdk.md), including edited projects.

New SDK projects include `playtest.json`. Use `python3 tools/sdk.py test PROJECT` to build and run it, or `python3 tools/sdk.py play PROJECT --check` to preview only after it passes. Both require at least one assertion. The standalone runner below also allows capture-only scripts.

From the repository root after setup and `tools/check.sh`, try the [pause test](../examples/pause.json).

```sh
python3 tools/replay.py build/reef.sfc examples/pause.json
```

After `python3 tools/review.py`, the same script works with `build/orbit.sfc`. It starts the game, holds Right, pauses and checks that the paused picture stays fixed for 12 frames of Right. The two earlier picture changes alone cannot prove movement. The game-specific replays separately check sprite positions.

## Write a test

Save a UTF-8 JSON object like this in your own project. Replace the two arguments above with the ROM path and your script path.

```json
{
  "schema": 1,
  "steps": [
    {"label": "title", "frames": 100},
    {"label": "play", "frames": 3, "buttons": ["start"], "different_from": "title"}
  ]
}
```

- Supply 1–64 steps, 1–600 frames per step, at most 3,600 frames and 64 KiB total script size. Unknown fields and duplicate keys fail validation.
- Labels start with a lowercase ASCII letter and may contain lowercase letters, digits, underscores and hyphens. Use unique labels up to 32 characters.
- Each step holds exactly its listed buttons. Omission releases all buttons. Choose from `b`, `y`, `select`, `start`, `up`, `down`, `left`, `right`, `a`, `x`, `l`, `r`. See the [keyboard layout](gamepad.md). Repeated and opposing buttons are rejected.
- Compare with an earlier label using either `same_as` or `different_from`. Optionally set `png_sha256` to a reviewed 64-character lowercase digest. PNG encoders can vary between environments. Review the actual frame before changing an expected hash.

## Read the result

Check exit status and the JSON fields `ok`, `rom_sha256`, `assertions` and `evidence`. Zero assertions means capture only. A failed assertion stops the run with exit 1 and retains the failed frame. Input validation may fail before a run directory exists.

Look under `artifacts/<ROM SHA-256>/replays/<run>/` for numbered PNGs, the exact ROM and script, and `trace.json` with per-step input masks, hashes, checks and environment. Keep these files private. The runner checks archived inputs and images before reporting success. New completed traces also record the SHA-256 of the concatenated interleaved stereo PCM, sample rate, stereo frame count and absolute peak under `audio`. A video-only replay records null. General scripts can intentionally be silent. These metrics cannot establish audible quality or isolate untrusted native code.
