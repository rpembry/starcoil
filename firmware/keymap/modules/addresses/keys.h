// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include "values.h"

// Intercept both edges before VIA/RGB. The original R action otherwise changes
// saturation on key-up, which can arrive after Fn has already been released.
static bool address_key_event(const keyrecord_t *record) {
    static uint8_t consumed;
    const uint8_t row = record->event.key.row, col = record->event.key.col;
    const uint8_t bit = (row == 2 && col == 4) ? 1 : (row == 3 && col == 9) ? 2 : 0;
    if (!bit) return true;
    if (consumed & bit) {
        if (!record->event.pressed) consumed &= ~bit;
        return false;
    }
    if (!record->event.pressed || !(matrix_is_on(5, 12) || layer_state_is(MAC_FN) || layer_state_is(WIN_FN))) return true;
    uint8_t mods = get_mods() | get_weak_mods();
#ifndef NO_ACTION_ONESHOT
    mods |= get_oneshot_mods() | get_oneshot_locked_mods();
#endif
    // The matrix can show Shift one scan before it reaches the report.
    const bool shifted = (mods & MOD_MASK_SHIFT) || matrix_is_on(4, 0) || matrix_is_on(4, 13);
    if ((mods & ~MOD_MASK_SHIFT) || (bit == 2 && shifted)) return true;

    consumed |= bit;
    type_address(bit == 2 ? ADDRESS_L : shifted ? ADDRESS_WORK : ADDRESS_PERSONAL);
    return false;
}
