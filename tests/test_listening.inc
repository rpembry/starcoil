// SPDX-License-Identifier: GPL-2.0-or-later
// Synthetic VIA packets only. No device, audio, credentials or desktop.
static void listen_exchange(uint8_t op, uint8_t input, uint8_t expected) {
    uint8_t data[32] = {op, 0, 0x73, 'S', 'C', 1, input};
    const uint8_t reply[32] = {op, 0, 0x73, 'S', 'C', 1, expected, 0xAC};
    via_custom_value_command_kb(data, sizeof data);
    assert(!memcmp(data, reply, sizeof reply));
}
static void get_listen(uint8_t wanted) { listen_exchange(8, 0, wanted); }
static void set_listen(uint8_t value) { listen_exchange(7, value, value); }

static void malformed(uint8_t *data, uint8_t length) {
    uint8_t before[sizeof listening];
    memcpy(before, &listening, sizeof listening);
    via_custom_value_command_kb(data, length);
    if (length) assert(data[0] == 0xFF);
    assert(!memcmp(before, &listening, sizeof listening));
}

static void test_listen_packets(void) {
    get_listen(0);
    tick(100);
    set_listen(1);
    tick(600);
    via_custom_value_command_kb(NULL, 32);
    for (unsigned op = 7; op <= 8; ++op) {
        uint8_t valid[32] = {op, 0, 0x73, 'S', 'C', 1, 0};
        for (int n = 0; n < 256; ++n) {
            if (n == 32) continue;
            uint8_t data[256] = {0};
            memcpy(data, valid, 32);
            malformed(data, n);
            if (!n) assert(data[0] == op);
        }
        for (int i = 0; i < 32; ++i) {
            for (int b = 0; b < 256; ++b) {
                if (b == valid[i] || (!i && (b == 7 || b == 8)) ||
                    (op == 7 && i == 6 && b <= 4)) continue;
                uint8_t data[32];
                memcpy(data, valid, sizeof data);
                data[i] = b;
                malformed(data, sizeof data);
            }
        }
    }
    tick(1899); get_listen(1);
    tick(1900); get_listen(4);
    tick(2500); get_listen(0);
    // A GET after a delayed scan reports the effective state without mutating it.
    set_listen(3);
    now += 1800;
    get_listen(4);
    now += 600;
    get_listen(0);
    tick(now);
    assert(listening.mode == 0);
}

static void check_listen_color(uint8_t status, uint8_t peak) {
    if (status == 1) assert(rgb(106, peak/16, peak, peak*3/8));
    if (status == 2) assert(rgb(106, peak/6, peak*5/8, peak));
    if (status == 3) assert(rgb(106, peak*7/8, peak/24, peak));
}

static void test_listen_breathing(void) {
    const uint32_t start = UINT32_MAX - 888;
    brightness = 200;
    for (uint8_t status = 1; status <= 3; ++status) {
        uint8_t prior = 180;
        int primary = status == 1 ? 1 : 2;
        tick(start);
        set_listen(status);
        for (unsigned t = 0; t <= 4800; ++t) {
            tick(start + t);
            if (t % 700 == 0) set_listen(status);
            get_listen(status);
            rgb_matrix_set_color_all(1,2,3);
            assert(rgb_matrix_indicators_user());
            uint8_t v = pwm[106][primary];
            assert(v >= 54 && v <= 180);
            if (t % 2400 == 0) assert(v == 180);
            if (t % 2400 == 1200) assert(v == 54);
            if (t % 2400 < 1200 && t % 2400) assert(v <= prior);
            if (t % 2400 > 1200) assert(v >= prior);
            check_listen_color(status,v);
            prior = v;
            for (int i = 0; i < 108; ++i) if (i != 106) assert(rgb(i,1,2,3));
        }
        set_listen(0);
        // Pixel Rain might omit this pixel entirely. A one-time erase is needed.
        tick(now + 1);
        assert(rgb(106,0,0,0));
        rgb_matrix_set_color(106,41,42,43);
        tick(now + 1);
        assert(rgb_matrix_indicators_user() && rgb(106,41,42,43));
    }
}

static void test_listen_loss(bool explicit_error) {
    uint32_t start = UINT32_MAX - 100;
    brightness = 110;
    tick(start);
    set_listen(2);
    tick(start + 800);
    set_listen(2);
    tick(start + 2599);
    get_listen(2);
    if (explicit_error) set_listen(4);
    const uint32_t warning = explicit_error ? now : now + 1;
    int flashes = 0, red_ms = 0;
    bool last_red = false;
    for (int i = 0; i < 600; ++i) {
        tick(warning + i);
        get_listen(4);
        if (i == 175) set_listen(4); // duplicate must not prolong the warning
        assert(rgb_matrix_indicators_user());
        const bool red = rgb(106,110,0,0);
        assert(red == (i < 150 || (i >= 300 && i < 450)));
        if (!red) assert(rgb(106,0,0,0));
        if (red && !last_red) ++flashes;
        if (red) ++red_ms;
        last_red = red;
    }
    assert(flashes == 2 && red_ms == 300);
    tick(warning + 600);
    get_listen(0);
    assert(rgb(106,0,0,0));
    set_listen(4);
    tick(now + 50);
    set_listen(3);
    assert(rgb_matrix_indicators_user());
    check_listen_color(3,110); // an active report replaces a warning immediately
    set_listen(0);
    tick(now + 2500);
    assert(rgb(106,0,0,0));
    get_listen(0);
}

static void test_listen_held(void) {
    tick(10);
    set_listen(0);
    brightness = 143;
    mat[5] |= 1u << 18;
    rgb_matrix_set_color_all(7,8,9);
    assert(rgb_matrix_indicators_user() && rgb(106,7,8,9));
    set_listen(1);
    for (int ms = 0; ms < 5300; ms += 10) {
        tick(10 + ms);
        if (!(ms % 500)) set_listen(1);
        assert(rgb_matrix_indicators_user());
        check_listen_color(1,214);
    }
    brightness = 255;
    assert(rgb_matrix_indicators_user());
    check_listen_color(1,216);
    set_listen(2);
    assert(rgb_matrix_indicators_user());
    check_listen_color(2,180);
    set_listen(3);
    assert(rgb_matrix_indicators_user());
    check_listen_color(3,180);
    set_listen(0);
    tick(now + 1);
    assert(rgb(106,0,0,0));
    mat[5] &= ~(1u << 18);
}

static void test_listen_priority(void) {
    mode = TRANSPORT_P2P4;
    brightness = 95;
    tick(30);
    set_listen(1);
    tap(5,18,true);
    assert(rgb_matrix_indicators_user());
    check_listen_color(1,95);
    tap(1,19,true);
    assert(rgb_matrix_indicators_user() && rgb(38,71,83,95));
    check_listen_color(1,95);
    tap(0,18,false);
    assert(fitting && !rgb_matrix_indicators_user() && rgb(106,8,88,120));
    for (int t = 1; t < 15000; ++t) {
        tick(30+t);
        if (t % 600 == 0) set_listen(3);
        assert(fitting && !rgb_matrix_indicators_user());
        bool lit = t < 10000 ? t % 500 < 160 : t % 1000 < 450;
        if (!lit) assert(rgb(106,0,0,2));
        else if (t < 10000) assert(rgb(106,8,88,120));
        else assert(rgb(106,138,42,2));
    }
    tick(15030);
    assert(!fitting && rgb_matrix_indicators_user() && pwm[106][0] > pwm[106][1]);
    tap(0,18,false);
    tick(30030); // The lease expired under Triangle.
    get_listen(0);
    assert(!fitting && rgb_matrix_indicators_user() && rgb(106,0,0,0));
}

static void test_listening(void) {
    assert(g_led_config.matrix_co[5][18] == 106);
    const uint32_t resets = sleep_resets;
    const uint8_t old_effect = rgb_mode;
    test_listen_packets();
    for (int link = 1; link <= 4; link *= 2) {
        mode = link;
        test_listen_breathing();
        test_listen_loss(false);
        test_listen_loss(true);
        for (int reason = 0; reason < 4; ++reason) {
            enabled = reason != 0;
            brightness = reason == 1 ? 0 : 100;
            battery_low = reason == 2;
            empty = reason == 3;
            rgb_matrix_set_color_all(7,8,9);
            set_listen(1);
            tick(now + 1);
            assert(rgb_matrix_indicators_user());
            if (reason >= 2 && link == 1) assert(pwm[106][1] >= 99 && pwm[106][1] <= 100);
            else assert(rgb(106,7,8,9));
            assert(enabled == (reason != 0) && brightness == (reason == 1 ? 0 : 100));
            set_listen(0);
            tick(now + 1);
        }
        enabled = true;
        battery_low = empty = false;
        brightness = 1;
        set_listen(1);
        tick(now + 1200);
        assert(rgb_matrix_indicators_user() && rgb(106,0,1,0));
        enabled = false;
        tick(now + 1);
        assert(!enabled && rgb(106,0,0,0));
        enabled = true;
        set_listen(0);
        tick(now + 1);
        assert(rgb_mode == old_effect && sleep_resets == resets);
    }
    test_listen_held();
    test_listen_priority();
    puts("PASS listening: 32-byte VIA validation, 3 colors, wrap, heartbeat, double red, "
         "power, sparse RGB cleanup, glints and Triangle priority.");
}
