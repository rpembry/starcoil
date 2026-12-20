#!/usr/bin/python3 -IB
# SPDX-License-Identifier: MIT
"""Isolated Quick Notes test provider. Never connects to the desktop session."""
import os
from pathlib import Path
import re


home = Path.home().resolve()
address = os.environ.get("DBUS_SESSION_BUS_ADDRESS", "")
if not (home.parent == Path("/tmp") and home.name.startswith("quick-note-")
        and os.environ.get("WAYLAND_DISPLAY") == "quick-qa"
        and re.fullmatch(r"unix:path=/tmp/[^,;/]+(?:,guid=[a-fA-F0-9]+)?", address)):
    raise SystemExit("Use only under Quick Notes headless.py")

from gi.repository import Gio, GLib

NAME = "ai.wispr.Flow"
PATH = "/ai/wispr/Flow"
IFACE = NAME + ".Dictation"
node = Gio.DBusNodeInfo.new_for_xml(f"""
<node>
  <interface name="{IFACE}">
    <method name="Start"/>
    <method name="Stop"/>
    <method name="Cancel"/>
    <property name="Dictating" type="b" access="read"/>
  </interface>
</node>""")
dictating = (home / "busy").exists()


def read_state(*_):
    return GLib.Variant("b", dictating)


def handle(bus, _sender, _path, _interface, method, _args, invocation):
    global dictating
    with (home / "events").open("a", encoding="ascii") as events:
        events.write(method + "\n")
    active = method == "Start"
    if active != dictating:
        dictating = active
        bus.emit_signal(None, PATH, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                        GLib.Variant("(sa{sv}as)", (IFACE, {"Dictating": read_state()}, [])))
    invocation.return_value(GLib.Variant("()", ()))


bus = Gio.bus_get_sync(Gio.BusType.SESSION)
bus.register_object(PATH, node.interfaces[0], handle, read_state, None)
result, = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                        "org.freedesktop.DBus", "RequestName",
                        GLib.Variant("(su)", (NAME, int(Gio.BusNameOwnerFlags.DO_NOT_QUEUE))),
                        GLib.VariantType.new("(u)"), Gio.DBusCallFlags.NO_AUTO_START,
                        1000, None).unpack()
if result != 1:
    raise SystemExit("Test service name is already taken")
(home / "ready-wispr").touch()
GLib.MainLoop().run()
