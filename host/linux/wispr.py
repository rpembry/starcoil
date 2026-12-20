# SPDX-License-Identifier: MIT
"""Use the already running Wispr Flow instance. Never redirect to a replacement."""
import os
import socket
from time import monotonic

from gi.repository import Gio, GLib

APP = 'ai.wispr.Flow'
PATH = '/ai/wispr/Flow'
INTERFACE = APP + '.Dictation'
DBUS = 'org.freedesktop.DBus'
FLAGS = Gio.DBusCallFlags.NO_AUTO_START


class Flow:
    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.owner, = self.bus.call_sync(
            DBUS, '/org/freedesktop/DBus', DBUS, 'GetNameOwner',
            GLib.Variant('(s)', (APP,)), GLib.VariantType.new('(s)'), FLAGS, 600, None
        ).unpack()

    def active(self):
        value, = self.bus.call_sync(
            self.owner, PATH, DBUS + '.Properties', 'Get',
            GLib.Variant('(ss)', (INTERFACE, 'Dictating')),
            GLib.VariantType.new('(v)'), FLAGS, 600, None
        ).unpack()
        return value

    def command(self, name):
        if name not in ('Start', 'Stop', 'Cancel'):
            raise ValueError('Unexpected Wispr action')
        self.bus.call_sync(self.owner, PATH, INTERFACE, name, None,
                           GLib.VariantType.new('()'), FLAGS, 1500, None)


class Session:
    """A single push-to-start draft. Never toggle, replay, or take another session."""
    def __init__(self, focused, show, focus, editor_blank, shortcut, *, writing=False):
        self.focused, self.show, self.focus = focused, show, focus
        self.blank = editor_blank
        self.shortcut = shortcut
        self.light_mode = 3 if writing else 2
        self.next_hint = 0.0
        self.hint_owner = None
        self.close_after = None
        self.cancelled = False
        self.flow = None
        self.owned = False
        self.closed = False
        self.phase = 'opening'
        self.deadline = monotonic() + 2
        self.last = monotonic()
        self.since = None
        self.show('Waiting for the note editor…')
        GLib.timeout_add(80, self.tick)

    def light_hint(self, clear=False):
        """Label this draft, never declare dictation active. No audio or note data."""
        now = monotonic()
        if not self.flow or (not clear and now < self.next_hint):
            return
        if clear and self.hint_owner is None:
            return
        self.next_hint = now + .4
        owner = self.hint_owner if clear else self.flow.owner
        self.hint_owner = None if clear else owner
        runtime = os.environ.get("XDG_RUNTIME_DIR")
        if not runtime:
            return
        try:
            data = f"{owner} {0 if clear else self.light_mode}".encode("ascii")
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
                sock.setblocking(False)
                sock.sendto(data, os.path.join(runtime, "starcoil-talk.sock"))
        except (OSError, UnicodeError):
            pass  # Optional indicator failures must never block drafting or cancellation.

    def blocked(self):
        return self.phase != 'review'

    def review(self, message):
        self.light_hint(clear=True)
        self.phase = 'review'
        self.owned = False
        self.show(message)

    def finish(self, cancel=False):
        if not self.owned:
            return True
        try:
            if self.flow.active():
                self.flow.command('Cancel' if cancel else 'Stop')
        except GLib.Error:
            self.show('Cannot confirm Wispr stopped. Check the Flow bar before continuing.')
            self.phase = 'unknown'
            return False
        self.phase = 'ending'
        self.cancelled = cancel
        self.deadline = monotonic() + 3
        self.show('Checking Wispr…' if cancel else 'Waiting for the transcript. Keep this note focused.')
        return True

    def close(self, close_after):
        if self.owned:
            if self.phase == 'ending' and not self.cancelled:
                self.show('Waiting for Wispr to stop. Keep the note focused.')
                return False
            if self.phase != 'ending' and self.finish(cancel=True):
                self.close_after = close_after
            return False
        self.light_hint(clear=True)
        self.closed = True
        return True

    def activate(self):
        now = monotonic()
        elapsed, self.last = now - self.last, now
        if self.closed or elapsed < .6:
            return
        if self.phase in ('starting','recording') and self.owned:
            self.finish(cancel=not self.focused())
        elif self.phase == 'unknown':
            self.finish(cancel=True)
        elif self.phase == 'review':
            self.focus()
            self.show('Review this note and save or discard it before starting another.')

    def tick(self):
        if self.closed or self.phase in ('review', 'saving'):
            return False
        now = monotonic()
        try:
            if self.phase == 'opening':
                if now >= self.deadline or not self.blank():
                    self.review('No recording started. Use Mic to dictate into this draft.')
                    return False
                if not self.focused():
                    self.since = None
                elif self.since is None:
                    self.since = now
                elif now - self.since >= .2:
                    self.flow = Flow()
                    if self.flow.active():
                        self.review('Wispr is already in use. Finish that dictation first.')
                        return False
                    if self.focused() and self.blank():
                        self.phase = 'starting'
                        self.deadline = now + 3
                        self.show('Starting Wispr…')
                        self.light_hint()
                        self.flow.command('Start')
                        self.owned = True
                return True
            if self.phase == 'unknown':
                if not self.flow.active():
                    self.review('Wispr stopped. Review the note.')
                    return False
                return True
            active = self.flow.active()
            if active and self.owned:
                self.light_hint()
            if self.phase == 'ending':
                if not active:
                    self.review('Recording cancelled. No note saved.' if self.cancelled
                                else 'Review the transcript before saving. Keep this window focused.')
                    if self.close_after is not None:
                        GLib.idle_add(self.close_after)
                elif now >= self.deadline:
                    self.phase = 'unknown'
                    self.show('Check the Flow bar. Wispr may still be recording. Press Esc to cancel.')
            elif active:
                if not self.focused():
                    self.finish(cancel=True)
                elif self.phase == 'starting':
                    self.phase = 'recording'
                    self.show(f'Listening · Tap {self.shortcut} again to stop. Keep this note focused.')
            elif self.phase == 'recording':
                self.review('Wispr stopped. Review any text that arrives before saving.')
            elif now >= self.deadline:
                self.review('Wispr did not confirm recording. Check Flow or use Mic.')
        except GLib.Error:
            self.review('Check the Flow bar before continuing. Cannot verify Wispr. Nothing saved.')
        return self.phase != 'review'
