# VIA controls for the K10 Max ANSI RGB

[profile.json](profile.json) describes the shortcuts stored separately from the firmware. The firmware supplies defaults and intercepts selected physical keys. VIA stores per-layer assignments and a timed control sequence. The receiving computer decides what each shortcut does.

[Temporary Fn+△ for firmware updates](bootloader.md) belongs to the update procedure. The everyday profile leaves those two Fn assignments alone.

## Key reference

Each profile row gives the physical key, zero-based matrix row and column, then Mac base, Mac Fn, Windows base and Windows Fn. The switch selects layers 0–1 or 2–3 even when the receiver runs another operating system. Hold Fn first. GUI means Command on a Mac or Super on Linux.

| Physical key | Tap | Fn held | Intended use |
| --- | --- | --- | --- |
| Screen | Print Screen | Inherit | The firmware substitutes Shift+GUI+4 on the 2.4 GHz link |
| Mic and Caps Lock | Ctrl+F19 | Caps Lock | Push-to-talk |
| Lighting | F18 on Mac layer, next RGB mode on Windows layer | Toggle RGB | Optional trigger on Mac |
| E | E | Ctrl+Alt+GUI+E | Emoji picker |
| S | S | Ctrl+Alt+S | Snippet search. Add Shift for a draft or GUI for a thread picker |
| N | N | Inherit | Fn+N no longer toggles N-key rollover |
| Clear | Ctrl+Alt+N | Num Lock | Capture selected text |
| Keypad / | Ctrl+Alt+Shift+N | Keypad / | Blank note |
| Keypad `*` | Ctrl+Alt+J | Ctrl+Alt+GUI+K | Recall via Wispr or locally. Add Shift to Fn for a local writing draft. |
| Keypad − | Ctrl+Alt+Shift+O | Ctrl+Alt+Shift+F | Open a library or launch favorites |
| Keypad + | Ctrl+Alt+Shift+B | Keypad + | Save the current thread |
| Wide keypad 0 | Ctrl+F19 | Ctrl+Alt+GUI+N | Hold to dictate. Tap Fn+0 for a voice note. Add Shift for a private writing idea. See the [listening colors](../host/linux/README.md#wide-0-listening-light). |
| Keypad 1, 2, 4, 5, 6, 7 | Alt+digit | Ctrl+Alt+digit | Optional launchers |
| Keypad 3 | F24 | Ctrl+Alt+3 | Clipboard manager |
| Keypad 8 | Timed sequence below | Ctrl+Space | Launch a palette, optionally followed by an action |
| Keypad 9 | Ctrl+Alt+Y | Ctrl+Alt+Shift+Y | Open tasks or draft one from the clipboard |

“Inherit” means the transparent keycode on an Fn layer falls through to its base layer. Digit shortcuts use number-row usages so Num Lock does not affect them. The ordinary number row is unchanged. The key marked Mic still sends the dictation chord. It has no system mute action.

Fn+D adjusts hue downward. Shift+Fn+D adjusts it upward. Fn+W and Shift+Fn+W adjust brightness in opposite directions. Keep Shift held through release of the letter.

## Recall on the keypad asterisk

The physical asterisk between / and − selects recent microphone audio. Both switch settings emit the same pair of chords. The three actions below require a separate handler on the configured Linux host. No macOS handler is included. With keyboard sharing, check which host has focus first.

| Gesture | Linux shortcut | Action on the configured host |
| --- | --- | --- |
| Tap `*` | Ctrl+Alt+J | When configured, one tap directly requests Wispr transcription of the available microphone buffer, up to the last 180 seconds. |
| `Fn+*` | Ctrl+Alt+Super+K | Transcribe locally, entirely offline. No cloud fallback. |
| `Shift+Fn+*` | Ctrl+Alt+Super+Shift+K | Transcribe locally. Review the transcript and save it to Constellation as a private draft tagged for Substack. This does not publish anything. |

**Wispr API access is currently closed to new partners.** See [Wispr’s API availability notice](https://api-docs.wisprflow.ai/quickstart). The bare key requires existing API access and local configuration. Neither Fn action uses Wispr. Ordinary push-to-talk and the wide 0 voice-note key are separate. The profile itself contains no recorder, audio, credentials or desktop handlers.

Hold Fn and the physical Shift key together before tapping `*` for the writing route. The use of J and K keeps a lost Super modifier from turning local Recall into the Wispr shortcut. The mapping replaces keypad multiplication on both base and Fn layers. Shift+8 still produces `*` on a US layout. To return this key to factory behavior, assign keypad multiply to the two base layers and Transparent to the two Fn layers.

## Apply individual controls

1. Confirm the ANSI RGB variant and back up any existing settings privately. Check for shortcut conflicts on each host, including the machine running a keyboard-sharing server.
2. Run `python3 -IB verify.py --codes` here to list example keycodes in layer order. Select only the controls you want in VIA. Use the corresponding standard keys, modifiers or custom keycode field. Test ordinary typing and both switch positions.
3. For keypad 8, first choose an unused VIA macro slot. This example uses zero-based slot 8. If it is occupied, change `sequence.slot` in a local copy to a free slot. The script recalculates the two base-layer references. Never replace an existing macro bank.
4. In that slot, record **left Ctrl down → tap Space → Ctrl up → wait 1,000 ms → left GUI down → tap D → GUI up**. Bind the slot to keypad 8 on both base layers. Keep the same destination focused for the whole sequence. The delay can block other keystrokes. The Fn layers use only Ctrl+Space.
5. Configure the intended shortcut handlers on each receiving host. Test with a scratch document. To revert an individual key, restore its previous four entries. Remove the example macro only after checking all references.

The profile leaves two reserved positions untouched. The example firmware assigns them no action by default. Existing VIA settings can survive firmware updates. A reset can erase custom bindings and macros, so keep private backups separate.

## Offline checks

Run the following in this folder with Python 3.9 or newer. No additional packages are required. No command in this folder accesses a keyboard, writes firmware or applies a setting.

```sh
python3 -IB test_verify.py
python3 -IB verify.py --codes
python3 -IB verify.py --elf build/source/.build/keychron_k10_max_ansi_rgb_via.elf --map map-only.json
```

Replace the build and map arguments with local files. The unstripped ARM ELF provides the compiled defaults from its 960-byte `keymaps` object. The map-only JSON must have one `keymap` field containing 1,920 hexadecimal characters representing four layers of 6 × 20 unsigned 16-bit big-endian values, in layer, row, column order. Optional metadata fields are `firmware`, `transport` and `layout`. A full VIA backup is unsuitable. Keep all device-derived files outside the repository.

- Without inputs, the checker validates the profile and encodes its sequence using the QMK Send String format.
- With `--map` only, it checks all four layers at the 22 listed physical positions, including unchanged layers.
- With `--elf` only, it counts differences from compiled defaults. With both inputs, it overlays the profile on those defaults and compares 472 cells. The eight reserved cells remain excluded. Mismatches report only matrix coordinates.
- A matching map verifies the two references to the sequence. The checker never reads the device macro bank, so independently test the sequence and host routing.

The keymap layout comes from the K10 Max ANSI 108 layout. The codes and sequence format follow the pinned QMK build’s `quantum/keycodes.h`, `quantum/dynamic_keymap.c` and `quantum/send_string/send_string_keycodes.h`.
