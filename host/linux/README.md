# Linux voice-note control

This optional MIT adapter is independent of the QMK build. It uses Python 3, PyGObject and a running Wispr Flow desktop instance with a session D-Bus interface. The application, audio service, desktop shortcuts and note repository are external. No transcription service or note storage is bundled.

The [profile](../../via/README.md) sends Ctrl+F19 for ordinary dictation, Ctrl+Alt+Super+N for a voice note and the same combination with Shift for a private writing idea. The receiving desktop is responsible for interpreting those actions. In the reference workflow the second shortcut creates a blank draft. Adding Shift assigns the private `substack` tag. It does not publish anything.

Construct one [Session](wispr.py) for the current draft on the GLib main loop. Supply a focus predicate for the active editor, a status callback, a function to raise the existing editor, a blank-buffer predicate and the shortcut label. Call `activate()` on another press. Keep the original destination until the draft closes. Only allow saving when `blocked()` is false and reviewed text is present. Use plain Enter to save and Shift+Enter for a newline. Route close requests through `close(callback)` and postpone closure when it returns false.

Check `Flow().active()` before moving focus away from another app. Watch the Flow indicator and test with disposable text. Stop acknowledgement alone cannot confirm where a transcript arrived. The adapter requests cancellation when focus changes during recording. The active window can still change during transcription. It neither reads the clipboard nor records audio.

Run `/usr/bin/python3 -IB test_flow.py` to exercise the mock service on a disposable bus. The test needs `dbus-run-session` and never contacts the desktop session. The protocol is based on the locally observed Linux interface. Verify availability before use on another version.

## Wide 0 listening light

The [watcher](talk_light.py) uses one loop to check the Linux Wispr Flow `Dictating` flag about every 125 ms. A color follows the reported state. Very short sessions can end before the user sees a light. There is no minimum display time or special retry sequence for the green light.

The watcher does not start dictation or read audio, text, the clipboard, switch states or macros. It needs the [listening module](../../firmware/keymap/modules/listening/indicator.h) in the K10 Max ANSI RGB firmware, a USB data cable connected to the Linux host, RGB lighting enabled and access to the board's VIA interface. Receiver keystrokes may go to a different machine. The LED always reflects Flow on the computer running the watcher. If the Mac is running its own dictation, that session is outside this design.

| Color on wide 0 | Meaning |
| --- | --- |
| Emerald | Ordinary dictation. Holding wide 0 gives a brighter, steady light once Flow confirms dictation. Otherwise emerald pulses, including when using the microphone key or Caps Lock. |
| Sky blue | Fn+0 starts a voice note |
| Violet | Shift+Fn+0 starts a private writing idea |
| Two quick red flashes | Lost status during dictation, or a missed refresh. Check the Flow window. |
| Usual keyboard lighting | No current indicator. Check the application itself before assuming a microphone is off. |

Pass `writing=True` when constructing a Session for a writing draft. Other drafts default to the blue color. The editor sends only the current Flow D-Bus owner and a color hint via a private local datagram socket at `$XDG_RUNTIME_DIR/starcoil-talk.sock`. Hints expire after 1.2 seconds and cannot light the keyboard on their own. The helper checks for actual dictation before requesting an active color. On stop or cancellation, the ordinary lighting effect resumes. The LED gives no indication of processing, microphone mute, rolling audio capture or note storage.

### Install on a Linux desktop with systemd

Use Python 3.11 or newer with PyGObject for the test suite. Check the paths in [talk-light.service](talk-light.service) before installing. From this directory, run the tests first. The second test suite uses a fake HID endpoint.

```sh
/usr/bin/python3 -IB test_flow.py
/usr/bin/python3 -IB test_talk_light.py
install -Dm600 talk_light.py "$HOME/personal-jobs/apps/starcoil-talk-light/talk_light.py"
install -Dm600 talk-light.service "$HOME/.config/systemd/user/talk-light.service"
systemctl --user daemon-reload
systemctl --user enable --now talk-light.service
systemctl --user status talk-light.service
```

To stop the helper, run `systemctl --user disable --now talk-light.service`. The keyboard returns to its ordinary effects after at most one lease and a short warning. The helper needs no administrator privileges, internet access or Wispr API key.

### Protocol for another host

The keyboard accepts a volatile VIA custom value on channel 0. A 32-byte report starts with the command (`08` to query, `07` to set), then hex `00 73 53 43 01`, one mode byte and 25 zero bytes. Query using mode zero. The board returns the current mode in byte 6 and hex `AC` in byte 7, indexed from zero. Require an acknowledged query before every write. Modes 0–4 mean idle, ordinary, note, writing and status lost. Writes change RAM only. Queries never renew the lease.

The host refreshes an active mode twice a second. After 1.8 seconds without a refresh, the firmware displays the 600 ms warning and clears the overlay. Pulsing colors follow a 2.4-second cycle and stay visible between peaks. Triangle's 15-second countdown takes priority. RGB off, wireless low battery or sleep can suppress the light. Check the application and system microphone controls directly for privacy decisions.
