// SPDX-License-Identifier: GPL-2.0-or-later
// Final filter in pre_process_record_user. Consumes both edges of Circle.
// The circle key above the numpad is the transport toggle on every layer.
if (record->event.key.row != 0 || record->event.key.col != 17) {
    return true;
}

if (!record->event.pressed) {
    connection_switch_pending = true;
}
return false;
