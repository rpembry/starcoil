// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

// Preserve the existing K10 Max VIA layout across compatible firmware rebuilds.
// Confirmed previous firmware date via Keychron GET_FIRMWARE_VERSION. Bump this
// date only with an explicit migration for incompatible EEPROM layout changes.
#define VIA_EEPROM_LAYOUT_DATE "2026-11-19"
