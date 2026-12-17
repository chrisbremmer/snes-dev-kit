# Save Counter

This original 32 KiB NTSC LoROM tests battery-backed RAM in isolated emulator runs. Use synthetic 2 KiB buffers only. Pressing Start on controller 1 replaces the first four bytes even when they contain unrelated data. Keep this experiment away from personal saves and physical devices.

The cartridge reads the record at boot and leaves RAM unchanged until Start is pressed. Each press increments the count once. Release Start before pressing again. The full screen shows the outcome.

| Scenario | First four bytes after the step (hex) | Backdrop | CGRAM 0 |
| --- | --- | --- | --- |
| Boot with zeroed RAM | 00 00 00 00 | Blue | $7C00 |
| Hold Start for several frames | 53 01 01 FE | Red | $001F |
| Load that buffer into a fresh core before its first frame | 53 01 01 FE | Green | $03E0 |
| Press Start in the fresh run | 53 01 02 FD | Yellow | $03FF |
| Boot with a damaged check byte | 53 01 02 FC | Blue | $7C00 |
| Press Start after that failed check | 53 01 01 FE | Red | $001F |

At CPU address $70:0000 the record stores a marker ($53), version ($01), count (1–255) and the count XOR $FF. A failed check starts the in-memory counter at zero. Incrementing 255 wraps to 1. Odd writes show red and even writes show yellow. The routine clears the marker first and restores it last. This simple check can miss corruption and provides no recovery after an interrupted write.

Build the four source files with `tools.sdk.project_sources` and `tools.sdk.compile_rom`. The empty art and sound modules keep the source layout compatible with the SDK. The ROM uses only the backdrop and produces no audio. The table describes expected results. Copying a buffer between emulator instances tests the cartridge logic and says nothing about battery life, save files or flash cartridge persistence.
