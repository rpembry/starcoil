// SPDX-License-Identifier: GPL-2.0-or-later
// End of housekeeping_task_user, after the input guard has run.
if (!connection_switch_pending) {
    return;
}
connection_switch_pending = false;

// Transport changes clear HID reports. Run them after processing the key event.
if (get_transport() == TRANSPORT_USB) {
    set_transport(TRANSPORT_P2P4);
} else if (get_transport() == TRANSPORT_P2P4 && usb_power_connected() &&
           (USB_DRIVER.state == USB_ACTIVE || USB_DRIVER.state == USB_SUSPENDED)) {
    set_transport(TRANSPORT_USB);
}
