// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

static bool fit_lighting_allowed(void) {
    return !(get_transport() & TRANSPORT_WIRELESS) || (!battery_is_critical_low() && !battery_is_empty());
}

// Keychron's wireless status indication can reload the stored RGB settings
// during a pause. Reassert a nonzero rendering effect if needed, so QMK
// continues calling the indicator hook even when lighting normally stays off.
// The solid effect is replaced in the PWM buffers before QMK flushes them.
static void fit_keep_lighting(void) {
    if (!fit_lighting_allowed()) return;
    if (!rgb_matrix_is_enabled()) rgb_matrix_enable_noeeprom();
    if (rgb_matrix_get_mode() != RGB_MATRIX_SOLID_COLOR) rgb_matrix_mode_noeeprom(RGB_MATRIX_SOLID_COLOR);
    rgb_matrix_disable_time_reset();
}
