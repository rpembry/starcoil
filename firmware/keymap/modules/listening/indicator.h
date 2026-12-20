// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

// A host reports dictation state. No audio, key events or persistence here.
enum {
    LISTEN_IDLE, LISTEN_REGULAR, LISTEN_NOTE, LISTEN_WRITING, LISTEN_ERROR,
    LISTEN_LEASE_MS = 1800, LISTEN_ERROR_MS = 600, LISTEN_PERIOD_MS = 2400
};

static struct {
    uint32_t started, refreshed;
    uint8_t  mode;
    bool     painted;
} listening;

// Pure query: a GET cannot prolong the lease. Unsigned subtraction handles wrap.
static uint8_t listen_current(uint32_t now_ms) {
    if (listening.mode == LISTEN_IDLE) return LISTEN_IDLE;
    const uint32_t age = now_ms - listening.refreshed;
    const uint32_t lease = listening.mode == LISTEN_ERROR ? 0 : LISTEN_LEASE_MS;
    if (age < lease) return listening.mode;
    return age - lease < LISTEN_ERROR_MS ? LISTEN_ERROR : LISTEN_IDLE;
}

static bool listen_request(const uint8_t *data, uint8_t length) {
    if (length != 32 || (data[0] != 0x07 && data[0] != 0x08) ||
        data[1] != 0 || data[2] != 0x73 || data[3] != 'S' || data[4] != 'C' ||
        data[5] != 1 || data[6] > LISTEN_ERROR || (data[0] == 0x08 && data[6])) return false;
    for (uint8_t i = 7; i < length; ++i) {
        if (data[i]) return false;
    }
    return true;
}

// VIA calls this weak extension point only after its standard handlers. VIA
// owns the reply. Reject unrelated channels, SAVE, wrong versions and padding.
void via_custom_value_command_kb(uint8_t *data, uint8_t length) {
    if (!data || !length) return;
    if (!listen_request(data, length)) {
        data[0] = 0xFF; // id_unhandled
        return;
    }
    const uint32_t now_ms = timer_read32();
    const uint8_t current = listen_current(now_ms);
    if (data[0] == 0x07) {
        const uint8_t next = data[6];
        // Heartbeats preserve the breathing phase. A duplicate error must
        // not stretch one short warning into a steady stream of flashes.
        if (current != next) listening.started = now_ms;
        if (current != LISTEN_ERROR || next != LISTEN_ERROR) {
            listening.mode = next;
            listening.refreshed = now_ms;
        }
    }
    data[6] = listen_current(now_ms);
    data[7] = 0xAC;
}

// Wide 0 shares no status LEDs with Keychron. Use its physical position,
// independent of the user's active VIA layer, Num Lock or keyboard transport.
static uint8_t listen_led(void) {
    return g_led_config.matrix_co[5][18];
}

static bool listen_visible(void) {
    return !fitting && rgb_matrix_is_enabled() && rgb_matrix_get_val() &&
           fit_lighting_allowed() && listen_led() < RGB_MATRIX_LED_COUNT;
}

static void listen_task(void) {
    if (listening.mode == LISTEN_IDLE && !listening.painted) return;
    if (listen_current(timer_read32()) == LISTEN_IDLE) listening.mode = LISTEN_IDLE;
    if (!listening.painted || (listening.mode != LISTEN_IDLE && listen_visible())) return;
    // Pixel Rain can skip this LED for many frames. Erase the last overlay
    // once, without restarting the effect or altering other pixels. During
    // a fitting pause the countdown owns all LEDs and clears them on exit.
    if (!fitting && listen_led() < RGB_MATRIX_LED_COUNT) rgb_matrix_set_color(listen_led(), 0, 0, 0);
    listening.painted = false;
}

// Smoothstep on a folded 0..256 ramp. Start at peak for immediate feedback,
// then breathe with a nonzero floor. No floating point or lookup table.
static uint8_t listen_value(uint32_t elapsed, uint8_t peak) {
    uint32_t phase = elapsed % LISTEN_PERIOD_MS;
    const uint32_t half = LISTEN_PERIOD_MS / 2;
    uint32_t x = (phase < half ? half - phase : phase - half) * 256 / half;
    uint32_t smooth = (x * x * (768 - 2 * x)) >> 16;
    uint32_t floor_val = (3 * peak + 9) / 10;
    return floor_val + (((peak - floor_val) * smooth) >> 8);
}

static void listen_render(void) {
    if (listening.mode == LISTEN_IDLE) return;
    const uint32_t now_ms = timer_read32();
    const uint8_t state = listen_current(now_ms);
    if (state == LISTEN_IDLE || !listen_visible()) return;
    const uint8_t led = listen_led();
    uint8_t peak = rgb_matrix_get_val();
    if (peak > 180) peak = 180;
    if (state == LISTEN_ERROR) {
        const uint32_t delay_ms = listening.mode == LISTEN_ERROR ? 0 : LISTEN_LEASE_MS;
        const uint32_t age = now_ms - listening.refreshed - delay_ms;
        const bool on = age < 150 || (age >= 300 && age < 450);
        rgb_matrix_set_color(led, on ? peak : 0, 0, 0);
    } else {
        const uint8_t v = listen_value(now_ms - listening.started, peak);
        if (state == LISTEN_REGULAR) {
            // A fingertip covers the legend during push-to-talk. Keep the
            // visible edge bright and steady while the switch is down.
            // A press without a live host confirmation never lights green.
            uint8_t green = v;
            if (matrix_is_on(5, 18)) green = peak < 144 ? peak * 3 / 2 : 216;
            rgb_matrix_set_color(led, green / 16, green, green * 3 / 8);
        }
        if (state == LISTEN_NOTE) rgb_matrix_set_color(led, v / 6, v * 5 / 8, v);
        if (state == LISTEN_WRITING) rgb_matrix_set_color(led, v * 7 / 8, v / 24, v); // violet
    }
    listening.painted = true;
}
