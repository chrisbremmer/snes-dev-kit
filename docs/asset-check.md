# Check linked starter assets

After [setup](../README.md), run this from the trusted kit checkout. No emulator, network access or device is needed.

```sh
python3 tools/asset_check.py | python3 -m json.tool
python3 -m unittest discover -s tests -p test_asset_check.py
```

For automation, run the first command without the formatting pipe. Successful output contains `ok`, the local toolchain report and a `starters` object keyed by `reef` and `orbit`. Each entry records ROM SHA-256, source and generated-file hashes, linker space, graphics counts and sound budgets. A failed check returns exit 1 with an error. Use the diagnostic only on the trusted in-tree templates. Their Python art generators run in private temporary build directories with the same privileges as [SDK builds](sdk.md).

| Measured resource | Reef Run | Orbit Drop |
|---|---:|---:|
| Background tiles used / available | 173 / 256 | 230 / 256 |
| Background tiles referenced by maps | 173 | 230 |
| Screen maps used / available | 5 / 12 | 6 / 12 |
| VRAM bytes transferred at initialization | 16,800 | 20,672 |
| SPC upload bytes used / allowed | 134 / 253 | 134 / 253 |
| Pitch table bytes | 70 | 70 |
| Frames per score step | 18 | 12 |
| Rests in the 32-step loop | 11 | 10 |

The [checker](../tools/asset_check.py) builds each snapshot twice. The second assembly exports labels for the [shared runtime](../examples/runtime.inc). It must produce the same sealed ROM and linker usage as the unmodified build. Relinking that object with a label file must preserve every unsealed byte. The checker compares the generated palette, tile, map and object files with their exact linked ranges. Each [map](assets.md) must reference available tiles without extra attributes and keep its four padding rows blank.

Free slots are separate limits. For example, Orbit Drop can allocate 26 more background tiles in the current layout. Each tile costs 32 ROM bytes. Additional screen maps each cost 2,048 bytes. Always check `linker.remaining_bytes` as well. The VRAM total counts tile, map and object transfers in bytes. The palette occupies separate color memory.

The sound checks use linked bytes, including the directory pointers to the single looping filter-zero BRR block, the upload length, tempo and pitch tables. The 119 spare bytes are headroom under this driver's single-block upload limit. They do not measure unused audio RAM. The diagnostic checks this specific starter layout and cannot establish audio quality, actual playback, scanline use, frame timing or physical compatibility. Run the [emulator review](../README.md) after editing.
