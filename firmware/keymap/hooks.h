// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

// Compose the hooks once. QMK invokes the scan guard before per-key processing.
#include "modules/pause/state.h"
#include "modules/lighting/power.h"
#include "modules/pause/guard.h"
#include "modules/lighting/keypad.h"
#include "modules/listening/indicator.h"
#include "modules/lighting/countdown.h"
#include "modules/literal-text/typing.h"
#include "modules/addresses/keys.h"
// Keep these three filters in the original callback frames. Moving them
// into inline functions changes code generation with the pinned compiler.
static bool connection_switch_pending;

bool pre_process_record_user(uint16_t keycode, keyrecord_t *record) {
    if (!address_key_event(record)) return false;
    fit_pad_glint(record);
    #include "modules/transport/release.inc"
}

void housekeeping_task_user(void) {
    fit_task();
    listen_task();
    #include "modules/transport/switch.inc"
}

bool process_record_user(uint16_t keycode, keyrecord_t *record) {
    #include "modules/screenshot/capture.inc"
    if (!process_record_keychron_common(keycode, record)) {
        return false;
    }
    return true;
}
