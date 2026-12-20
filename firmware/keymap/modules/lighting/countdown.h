// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

bool rgb_matrix_indicators_user(void) {
    if (!fitting) {
        if (glint_led != NO_LED) {
            uint32_t age = timer_elapsed32(glint_started);
            if (age < GLINT_MS && fit_lighting_allowed()) {
                uint8_t peak = rgb_matrix_get_val();
                if (peak > 145) peak = 145;
                const uint8_t v = peak * (GLINT_MS - age) / GLINT_MS;
                rgb_matrix_set_color(glint_led, v * 3 / 4, v * 7 / 8, v);
            }
        }
        // Listening takes precedence over a glint on wide 0 only.
        listen_render();
        return true;
    }
    if (!fit_lighting_allowed()) return true;
    const uint32_t age      = timer_elapsed32(fit_started);
    const uint8_t  triangle = g_led_config.matrix_co[0][18];

    // The clock may expire before the last key has been released. Show a
    // steady amber field and highlight held keys until both matrices settle.
    if (age >= FIT_MS) {
        rgb_matrix_set_color_all(86, 22, 0);
        rgb_matrix_set_color(triangle, 176, 50, 0);
        for (uint8_t row = 0; row < MATRIX_ROWS; ++row) {
            for (uint8_t col = 0; col < MATRIX_COLS; ++col) {
                const uint8_t led = g_led_config.matrix_co[row][col];
                if (led != NO_LED && matrix_is_on(row, col)) rgb_matrix_set_color(led, 176, 50, 0);
            }
        }
        return false;
    }

    // Twenty short cyan pulses at 2 Hz, then five longer amber pulses at
    // 1 Hz. Derive every phase from elapsed time so slow scans cannot drift.
    const bool slow = age >= FIT_MS - 5000;
    const bool lit  = slow ? (age % 1000 < 450) : (age % 500 < 160);
    if (!lit) {
        rgb_matrix_set_color_all(0, 0, 2);
        return false;
    }

    // All 108 LEDs share the same pulse envelope. Indices 0..14 run from
    // Esc through the mic and show one brighter light per remaining second.
    // Direct color calls bypass effect flags. Returning false here prevents
    // Keychron's status indicators from painting over the completed frame.
    const uint8_t seconds = FIT_SECONDS - age / 1000;
    if (slow) {
        rgb_matrix_set_color_all(138, 42, 2);
        rgb_matrix_set_color(triangle, 184, 76, 4);
        for (uint8_t i = 0; i < FIT_SECONDS; ++i) {
            if (i < seconds) rgb_matrix_set_color(i, 184, 76, 4);
            else rgb_matrix_set_color(i, 23, 5, 0);
        }
    } else {
        rgb_matrix_set_color_all(8, 88, 120);
        rgb_matrix_set_color(triangle, 64, 148, 178);
        for (uint8_t i = 0; i < FIT_SECONDS; ++i) {
            if (i < seconds) rgb_matrix_set_color(i, 12, 156, 120);
            else rgb_matrix_set_color(i, 2, 14, 22);
        }
    }
    return false;
}
