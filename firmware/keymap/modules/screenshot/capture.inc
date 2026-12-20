// SPDX-License-Identifier: GPL-2.0-or-later
// In process_record_user, before the common handler. Consume the pair only on capture.
static bool mac_capture_pressed;

// The dedicated screenshot key shares its VIA mapping across transports.
if (record->event.key.row == 0 && record->event.key.col == 14) {
    if (record->event.pressed && get_transport() == TRANSPORT_P2P4) {
        mac_capture_pressed = true;
        tap_code16(S(G(KC_4)));
        return false;
    }
    if (!record->event.pressed && mac_capture_pressed) {
        mac_capture_pressed = false;
        return false;
    }
}
