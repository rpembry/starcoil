# Starcoil

**[MIT](LICENSE-MIT)** for independent tools and profiles · **[GPL-2.0-or-later](LICENSE-GPL)** for QMK firmware and its native tests

[Starcoil on Stardoc](https://stardoc.synaptogenesis.dev/starcoil/) · [Licenses by component](LICENSING.md) · [Credits](ATTRIBUTION.md) · [Adding GPL modules](CONTRIBUTING.md) · [Linux voice control](host/linux/README.md)

A modular QMK keymap and optional VIA controls for the **Keychron K10 Max ANSI RGB**. Circle moves the board between USB and its 2.4 GHz receiver. Triangle silences the switches while changing a cap. The dedicated screenshot key adapts to the link. Three example text shortcuts keep their case when a modifier is held.

## Update without opening the case

**Hold <kbd>Fn</kbd> and tap <kbd>△</kbd> when the updater is ready.** The same Triangle key that pauses typing for a keycap swap can put a running board into USB firmware update mode. The computer temporarily assigns QMK’s bootloader action on both Fn layers. After the update it gives the key back and checks all 480 assignments, the layout and the macro checksum.

This worked on two successive updates without removing a keycap. The shortcut is inactive during ordinary typing. Try the two-cell change and its reversal on a simulated board with `python3 -IB via/boot_chord.py`.

**[Follow the physical update step by step](via/bootloader.md)** · [Read the mapping code](via/boot_chord.py) · [See the interruption tests](via/test_boot_chord.py)

## How the features fit together

All features build together. Start at [hooks.h](firmware/keymap/hooks.h) to see the event order. Wide keypad 0 handles dictation. Fn+0 and Shift+Fn+0 send distinct voice-note shortcuts. The [VIA profile](via/README.md) describes the programmable keys and the one reusable timed sequence separately. The optional [Linux watcher](host/linux/README.md#wide-0-listening-light) colors wide 0 while Wispr reports dictation. The source package excludes keyboard dumps, device pairings, personal macros, binaries and CAD projects.

## Find the code

| Behavior | Source | How to exercise it |
| --- | --- | --- |
| Four factory-based layers | [keymap.c](firmware/keymap/keymap.c) | Switch the OS selector. The two reserved positions default to KC_NO on every layer. |
| Circle | [On release](firmware/keymap/modules/transport/release.inc) and [after the scan](firmware/keymap/modules/transport/switch.inc) | A tap toggles USB and the receiver. Return to USB requires power and an active or suspended USB interface. Bluetooth stays put. |
| Dedicated screenshot | [Capture](firmware/keymap/modules/screenshot/capture.inc) | The receiver emits Shift+GUI+4 and consumes the release even after a link change. Other transports pass the original mapping. Apply the VIA Screen row for Print Screen on both base layers. |
| Triangle guard | [State](firmware/keymap/modules/pause/state.h) and [scan filter](firmware/keymap/modules/pause/guard.h) | Release the keys and tap △ to silence the keyboard for 15 seconds. Each fresh tap restarts the full countdown and lights, even while fitting another cap. Holding △ never repeats. Typing resumes after the countdown and 25 ms with all contacts clear. Outside a pause, hold Fn first for the original action. |
| Temporary Fn+△ | [Bootloader entry](via/bootloader.md) | Only during an armed USB update. The host restores both Fn cells afterward. |
| Countdown | [Power](firmware/keymap/modules/lighting/power.h) and [indicators](firmware/keymap/modules/lighting/countdown.h) | Twenty short cyan pulses, then five slower amber pulses. A held key keeps the board amber. The wireless low-battery guard can suppress lighting. |
| Listening light | [Wide 0 overlay](firmware/keymap/modules/listening/indicator.h) and [Linux watcher](host/linux/talk_light.py) | Hold wide 0 for brighter, steady emerald once Flow confirms dictation. Fn+0 uses sky blue for a note and Shift+Fn+0 uses violet for a private writing draft. The countdown takes priority. |
| Keypad feedback | [Glint](firmware/keymap/modules/lighting/keypad.h) | The 17 keypad keys briefly light when RGB is active. |
| Literal typing | [Modifier handling](firmware/keymap/modules/literal-text/typing.h) | Clears held, weak and pending modifiers during output, compensates for host Caps Lock on lowercase letters and restores state. Uses US layout, no Enter. |
| Shortcut choices | [R/L dispatch](firmware/keymap/modules/addresses/keys.h) and [examples](firmware/keymap/modules/addresses/values.h) | Fn+R, Shift+Fn+R and Fn+L. Keep the examples in any published copy. Ordinary letters pass through. |
| Retained VIA settings | [Layout tag](firmware/keymap/config.h) and [upstream patch](firmware/modules/via-layout/quantum-via.patch) | Keeps a compatible EEPROM tag independent of build time. An existing layout with another tag may reset. Review layout, matrix, layer count and macro capacity before changing it. |

The receiver shortcut assumes a Mac on the 2.4 GHz link. It cannot tell which operating system has the pointer. The same distinction applies when using keyboard-sharing software. A custom shortcut requires a matching handler on the receiving computer.

## Build from a clean checkout

Use the [Keychron fork](https://github.com/Keychron/qmk_firmware/tree/666862cb8123b64a6b96718d739c6203ad99031f) and its pinned submodules. Tested on Linux with Arm GNU Toolchain 12.3.Rel1 (GCC 12.3.1), a QMK Python environment, GNU Make, Git, tar, a native GCC and dfu-suffix. Use external output directories. These commands build and test only.

```sh
git clone --no-checkout https://github.com/Keychron/qmk_firmware.git ../qmk-keychron
git -C ../qmk-keychron checkout --detach 666862cb8123b64a6b96718d739c6203ad99031f
git -C ../qmk-keychron submodule update --init
python3 -IB tools/build.py ../qmk-keychron ../build-one --stamp 2026-12-20-00:00:00
python3 -IB tools/test.py ../build-one/source
python3 -IB via/verify.py --elf ../build-one/source/.build/keychron_k10_max_ansi_rgb_via.elf --codes
```

The builder extracts the pinned objects to a new directory, applies the VIA patch, installs the modular keymap there and runs `make keychron/k10_max/ansi/rgb:via`. It does not edit the supplied working tree. The optional timestamp pins QMK’s version generator before compilation. Omit it for a new version. Build under a second fresh path with the same timestamp and toolchain, then use `cmp` on the resulting .bin files. The example build at the timestamp above is 98,980 bytes, SHA-256 `4c997b0f67b2561e65506980081066e40f57c61b430b5788281175e7ac05240e`.

The controller compiles a single translation unit. Three short .inc files are statement blocks within the original callbacks because separate inline helpers changed the generated machine code. Native tests compile these same sources with simulated transports, contacts, host LEDs and lighting. The physical LED index table comes from the pinned board file. The VIA tests are offline.

## Updating the board

Back up the current configuration privately before any update. The build output contains the compiled defaults. Stored VIA assignments and macro data live separately. This target’s linker reserves 0x08004000–0x08007fff for emulated EEPROM. On this revision the vector table starts at 0x08000000 and the application starts at 0x08008000. A flat binary can include padding across the reserved sector. Do not write it across existing settings. Check the actual ELF load ranges, board variant, bootloader and recovery path before using a board-specific updater. Verify program readback and separately verify existing VIA data. This project has no uploader or macro reader.

The sample text is compiled into the firmware. Never embed a secret. Keep personalized data in a private external build. Apply optional controls individually using the [VIA guide](via/README.md). Existing VIA assignments can override even the two factory-disabled positions.

## Development

When adding a feature, give it one location in the table, wire its hooks once, and add a focused check to [the native tests](tests/hooks.c) or [the profile tests](via/test_verify.py). Run the full build and both test sets. Update the explicit source allowlist only for reviewed files. Keep physical tests distinct from simulation results.

The QMK-derived firmware retains the upstream notices and [GPL license](LICENSE-GPL). The external Keychron checkout and its submodules retain their respective licenses.

See [sources, credits and reuse policy](ATTRIBUTION.md) for the exact upstream files and license boundaries.
