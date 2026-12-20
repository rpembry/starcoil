# Enter the bootloader without opening the case

On the Keychron K10 Max ANSI RGB, the second key above the number pad has two jobs. A tap gives you 15 seconds to change a keycap. During a prepared update, holding **Fn** first and tapping **△** puts the board in USB firmware update mode (DFU). Leave the spacebar in place.

**The shortcut exists only while an updater has assigned it.** The physical press asks QMK to enter the bootloader. A separate program on the computer checks the target and writes the firmware. This source package includes a runnable offline example of the assignment and restoration logic. It contains no USB uploader.

## Try it without a keyboard

From the project root, run the first command for a synthetic map. After a [local build](../README.md#build-from-a-clean-checkout), run the second to check the compiled defaults.

```sh
python3 -IB via/boot_chord.py
python3 -IB via/boot_chord.py --elf ../build-one/source/.build/keychron_k10_max_ansi_rgb_via.elf
```

The [Python module](boot_chord.py) compares all 480 map entries and models exactly two changes. Its [tests](test_boot_chord.py) include a partial write on either layer, an already restored keyboard and a conflicting edit. It never opens a USB device, asks for a macro export or prints the map.

## What changes when the updater is ready

| Position above the number pad | ○ | **△** | □ | × |
| --- | --- | --- | --- | --- |
| Switch position | First | **Second** | Third | Fourth |
| During setup | Unchanged | **Only the two Fn layers change** | Unchanged | Unchanged |

The OS selector chooses which Fn layer is active. Both point to the same physical Triangle switch at matrix row 0, column 18. The [pause guard](../firmware/keymap/modules/pause/guard.h) checks for Fn before it starts the countdown. Pressing Triangle first starts the pause and swallows the next keypress.

| Layer | Before | Armed | Restored |
| --- | --- | --- | --- |
| 0 · Mac | F14 | F14 | F14 |
| 1 · Mac Fn | Transparent | **QK_BOOT** | Transparent |
| 2 · Windows | Transparent | Transparent | Transparent |
| 3 · Windows Fn | Transparent | **QK_BOOT** | Transparent |

These values describe the tested baseline. A transparent Fn cell inherits the action below it. This build uses `0x0001` for transparent and `0x7C00` for `QK_BOOT`. A different starting map needs its own plan. Never assume a custom binding can be overwritten.

## What the computer checks

1. **Before the cue.** Connect a data cable, select USB for input and release all keys. Confirm the board variant, physical port, current build and a recovery path. Save two matching reads of the original map, layout and macro checksum privately. Keep a known working image. Verify the replacement image and flash layout.
2. **Assign the chord.** Set only the two Fn cells through VIA. Read back the entire map and verify the layout and macro checksum. Give the cue only after the result matches the two-cell plan.
3. **Use the switch.** Hold Fn, tap △ once, release both and keep USB connected. On the tested board the normal USB identity `3434:0aa0` disappeared and the STM32 DFU identity `0483:df11` appeared on the same port. Confirm the internal flash descriptor. A dark keyboard or another device with that ID is insufficient.
4. **Preserve settings.** The updater made a private full backup in DFU and compared the settings sector with a second read. On this build the vectors start at `0x08000000`, settings occupy `0x08004000–0x08007fff` and the application starts at `0x08008000`. The updater wrote the application first, then the vectors, verifying each and checking the untouched settings before reboot. A flat binary can span the settings sector. Determine the ranges from the actual ELF and erase geometry for every target.
5. **Give the key back.** Confirm normal USB on the same port and the expected build. Restore the two Fn assignments from the pre-cue snapshot. Read back all 480 entries, layout and macro checksum twice. Keep backups private.

## If the board stays lit or the session stops

- **No DFU.** Check USB input mode, the two assignments and Fn-first ordering. If the original keyboard is still present when the window closes, undo the temporary assignments and verify. Stop if the port or device changes unexpectedly.
- **Only one layer changed.** VIA persists across reboots. Compare the current map to the original. Restore only the Fn cells still holding the expected boot action. An unrelated difference needs inspection.
- **Already in DFU.** Keep power connected. Use the board-specific recovery procedure and known matching images. The flash backup was captured *after* arming and contains those assignments. Writing back the entire dump can put the boot shortcut back. If the running firmware cannot scan keys or accept VIA, use the board maker’s documented recovery method.

## Tested scope and credits

Two successive updates on one K10 Max ANSI RGB completed with this gesture on December 20, 2026. Each restored the original assignments, layout and macro checksum. Other models and firmware revisions need independent checks.

[QMK provides the bootloader action](https://docs.qmk.fm/quantum_keycodes). [The pinned Keychron fork](https://github.com/Keychron/qmk_firmware/tree/666862cb8123b64a6b96718d739c6203ad99031f) implements that action and VIA’s persistent keymap. Starcoil combines them with the two-layer assignment, explicit physical cue, USB checks and restoration. See [source credits](../ATTRIBUTION.md) and [QMK’s flashing guide](https://docs.qmk.fm/flashing).
