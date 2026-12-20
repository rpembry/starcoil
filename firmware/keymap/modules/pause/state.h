// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

// The K10 Max ANSI's triangle is (0,18); Fn is (5,12). This physical shortcut
// leaves all four VIA layers alone. Hold Fn first to use the original F14.
enum { FIT_SECONDS = 15, FIT_MS = 1000 * FIT_SECONDS, FIT_RELEASE_MS = 25, GLINT_MS = 260 };

static bool     fitting, backlight_was_off;
static uint32_t fit_started, last_contact, glint_started;
static uint8_t  glint_led = NO_LED;
static uint8_t  saved_brightness, saved_mode;
