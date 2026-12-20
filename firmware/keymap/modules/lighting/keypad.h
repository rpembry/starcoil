// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

// Only the 17 numpad switches. The last column (-, +, Enter) shares row 3.
// The four special keys above the pad never participate in the glint.
static void fit_pad_glint(keyrecord_t *record) {
    const uint8_t row = record->event.key.row, col = record->event.key.col;
    if (!record->event.pressed || row == 0 || row >= MATRIX_ROWS || col >= MATRIX_COLS) return;
    if (col < 17 && !(row == 3 && col >= 14)) return;
    if (!rgb_matrix_is_enabled()) return;
    glint_led     = g_led_config.matrix_co[row][col];
    glint_started = timer_read32();
}
