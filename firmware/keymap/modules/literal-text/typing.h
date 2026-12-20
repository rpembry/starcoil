// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

static void type_address(const char *text) {
    const uint8_t held = get_mods(), weak = get_weak_mods();
#ifndef NO_ACTION_ONESHOT
    const uint8_t pending = get_oneshot_mods();
    clear_oneshot_mods();
#endif
    clear_mods();
    clear_weak_mods();
    send_keyboard_report();

    // Only compensate for letters. Never toggle the user's lock or voice keys.
    // QMK's US layout emits its own Shift+2 for '@'. Keep the wireless queue
    // draining between characters, even on a single long chord.
    const bool caps = host_keyboard_led_state().caps_lock;
    while (*text) {
        char c = *text++;
        if (caps && c >= 'a' && c <= 'z') c -= 'a' - 'A';
        const char glyph[] = {c, 0};
        send_string_with_delay(glyph, 5);
    }
    set_mods(held);
    set_weak_mods(weak);
#ifndef NO_ACTION_ONESHOT
    if (pending) set_oneshot_mods(pending);
#endif
    send_keyboard_report();
}
