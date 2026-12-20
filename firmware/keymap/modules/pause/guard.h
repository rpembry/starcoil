// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

// The debounced matrix alone can miss a press in the last few milliseconds.
extern matrix_row_t raw_matrix[MATRIX_ROWS];

static bool fit_any_down(bool include_raw) {
    for (uint8_t row = 0; row < MATRIX_ROWS; ++row) {
        if (matrix_get_row(row) || (include_raw && raw_matrix[row])) return true;
    }
    return false;
}

static bool fit_chord_active(void) {
    if (matrix_is_on(5, 12) || layer_state_is(MAC_FN) || layer_state_is(WIN_FN)) return true;
#ifndef NO_ACTION_ONESHOT
    if (get_oneshot_mods() || get_oneshot_locked_mods()) return true;
#endif
    return get_mods() || get_weak_mods();
}

// QMK invokes this once per changed scan BEFORE action_exec. Discard both
// edges of every switch (including Circle, VIA macros and Keychron controls)
// while QMK continues tracking the physical matrix. Never strand a previous
// press by swallowing its release. Catch simultaneous presses on entry too.
bool should_process_keypress(void) {
    static bool previously_down, triangle_down;
    const bool  was_idle = !previously_down;
    const bool  triangle = matrix_is_on(0, 18);
    const bool  pressed  = triangle && !triangle_down;
    triangle_down        = triangle;
    previously_down      = fit_any_down(false);
    // A fresh debounced tap restarts the same countdown, even with a cap
    // held down. Preserve the lighting saved on entry and swallow both edges.
    if (fitting && pressed) {
        fit_started = last_contact = timer_read32();
    } else if (!fitting && was_idle && pressed && !fit_chord_active()) {
        fit_started = last_contact = timer_read32();
        fitting                    = true;
        glint_led                  = NO_LED;
        backlight_was_off          = !rgb_matrix_is_enabled();
        saved_brightness           = rgb_matrix_get_val();
        saved_mode                 = rgb_matrix_get_mode();
        fit_keep_lighting();
    }
    return !fitting && is_keyboard_master();
}

// Housekeeping follows the complete scan, even when no keys change. Wait for
// both matrices to be clear before allowing the NEXT scan to send anything.
static void fit_task(void) {
    if (glint_led != NO_LED && timer_elapsed32(glint_started) >= GLINT_MS) glint_led = NO_LED;
    if (!fitting) return;
    lpm_timer_reset();
    fit_keep_lighting();
    if (fit_any_down(true)) {
        last_contact = timer_read32();
        return;
    }
    if (timer_elapsed32(fit_started) >= FIT_MS && timer_elapsed32(last_contact) >= FIT_RELEASE_MS) {
        fitting = false;
        // Erase the overlay before sparse effects such as Pixel Rain resume.
        rgb_matrix_set_color_all(0, 0, 0);
        if (rgb_matrix_is_enabled() && saved_mode && rgb_matrix_get_mode() != saved_mode) rgb_matrix_mode_noeeprom(saved_mode);
        if (backlight_was_off && rgb_matrix_is_enabled()) {
            rgb_matrix_sethsv_noeeprom(rgb_matrix_get_hue(), rgb_matrix_get_sat(), saved_brightness);
            rgb_matrix_disable_noeeprom();
        }
    }
}
