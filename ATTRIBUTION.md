# Sources and licensing

**Starcoil · December 20, 2026**

This is a modification of the Keychron K10 Max ANSI RGB VIA keymap. The firmware is based on [Keychron’s QMK fork at 666862c](https://github.com/Keychron/qmk_firmware/tree/666862cb8123b64a6b96718d739c6203ad99031f) and [QMK Firmware](https://github.com/qmk/qmk_firmware). The original notices and the [upstream GPL text](LICENSES/GPL-2.0-or-later.txt) are retained. The QMK-derived firmware has a copyleft license. This distribution makes no claim that the firmware is MIT-licensed.

| Upstream work | Credit and license | Changes in this distribution |
| --- | --- | --- |
| [K10 Max VIA keymap](https://github.com/Keychron/qmk_firmware/blob/666862cb8123b64a6b96718d739c6203ad99031f/keyboards/keychron/k10_max/ansi/rgb/keymaps/via/keymap.c) | Copyright 2024 Keychron · GPL-2.0-or-later | Changed December 20, 2026. Two inert default positions, modular event handlers, transport selection, screenshot, typing shortcuts, pause and lighting. |
| [VIA handling in QMK](https://github.com/Keychron/qmk_firmware/blob/666862cb8123b64a6b96718d739c6203ad99031f/quantum/via.c) | Copyright 2019 Jason Williams (Wilba) · GPL-2.0-or-later | Patch assembled December 20, 2026. Keep the EEPROM layout tag separate from the firmware build date. The patch retains the original file header in place. |
| [QMK version generator](https://github.com/Keychron/qmk_firmware/blob/666862cb8123b64a6b96718d739c6203ad99031f/lib/python/qmk/cli/generate/version_h.py) and [K10 Max board support](https://github.com/Keychron/qmk_firmware/tree/666862cb8123b64a6b96718d739c6203ad99031f/keyboards/keychron/k10_max/ansi/rgb) | Keychron and QMK contributors · external checkout and submodules retain their own notices | Build tool optionally pins a timestamp in the temporary build tree. Native tests read LED positions from the board definition. No upstream checkout is bundled. |

## Firmware update gesture

QMK provides [QK_BOOT](https://docs.qmk.fm/quantum_keycodes). In the pinned fork, [keycodes.h](https://github.com/Keychron/qmk_firmware/blob/666862cb8123b64a6b96718d739c6203ad99031f/quantum/keycodes.h#L651) (QMK, 2023) defines the keycode and [quantum.c](https://github.com/Keychron/qmk_firmware/blob/666862cb8123b64a6b96718d739c6203ad99031f/quantum/quantum.c#L397) (Jack Humbert, 2016–2017) handles a press. [via.c](https://github.com/Keychron/qmk_firmware/blob/666862cb8123b64a6b96718d739c6203ad99031f/quantum/via.c#L382) and [dynamic_keymap.c](https://github.com/Keychron/qmk_firmware/blob/666862cb8123b64a6b96718d739c6203ad99031f/quantum/dynamic_keymap.c#L135) (Jason Williams, 2019 and 2017) implement persistent assignment. These upstream files are GPL-2.0-or-later. The standalone [offline planner](via/boot_chord.py) and its tests are original MIT code. No vendor updater or device image is included.

## External linked dependencies

The pinned Keychron checkout selects ChibiOS commit `86a3ed9baf621c19b72fdcd7429a88c9f3237a1f`. The K10 Max build includes [ChibiOS RT](https://github.com/Keychron/ChibiOS/blob/86a3ed9baf621c19b72fdcd7429a88c9f3237a1f/os/rt/src/chsys.c) by Giovanni Di Sirio under GPL-3.0-only and the [USB HAL](https://github.com/Keychron/ChibiOS/blob/86a3ed9baf621c19b72fdcd7429a88c9f3237a1f/os/hal/src/hal_usb.c) under Apache-2.0. The [QMK ChibiOS USB endpoint source](https://github.com/Keychron/qmk_firmware/blob/666862cb8123b64a6b96718d739c6203ad99031f/tmk_core/protocol/chibios/usb_endpoints.c) also carries a GPLv3-or-later notice. These examples identify the version constraints for the release review. They are not a complete inventory of a compiled image.

## Other work

Original standalone tools, profile data, documentation and the Linux adapter use [MIT](LICENSES/MIT.txt). No code or assets from the third-party design survey were imported. Wispr Flow and Keychron are third-party products. The adapter targets the observed D-Bus interface and contains no vendor software. See [the license map](LICENSE) and [module and release rules](CONTRIBUTING.md).
