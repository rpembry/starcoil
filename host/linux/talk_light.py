#!/usr/bin/python3 -IB
# SPDX-License-Identifier: MIT
"""Show Wispr's Dictating flag on the K10 Max wide zero over USB.

Only the dedicated, volatile indicator channel is used. A note editor may
hint which color to use. A hint alone can never turn on a listening light.
"""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import select
import signal
import socket
import stat
from threading import Event
import time

from gi.repository import Gio, GLib

APP = 'ai.wispr.Flow'
DBUS = 'org.freedesktop.DBus'
POLL = 0.125
REFRESH = 0.5
HINT_LIFETIME = 1.2
IDLE, DICTATION, NOTE, WRITING, LOST = range(5)
GET, SET = 0x08, 0x07
CHANNEL = b'\x00\x73SC\x01'
SYS = Path('/sys/class/hidraw')


def sample(bus):
    """Resolve the current Flow process, then ask only that process for a boolean."""
    try:
        owner, = bus.call_sync(
            DBUS, '/org/freedesktop/DBus', DBUS, 'GetNameOwner',
            GLib.Variant('(s)', (APP,)), GLib.VariantType.new('(s)'),
            Gio.DBusCallFlags.NO_AUTO_START, 180, None).unpack()
        active, = bus.call_sync(
            owner, '/ai/wispr/Flow', DBUS + '.Properties', 'Get',
            GLib.Variant('(ss)', (APP + '.Dictation', 'Dictating')),
            GLib.VariantType.new('(v)'), Gio.DBusCallFlags.NO_AUTO_START, 180, None).unpack()
        if type(active) is bool:
            return owner, active
    except GLib.Error:
        pass
    return None  # Unknown is distinct from a confirmed stop.


def discover():
    matches = []
    for node in SYS.glob('hidraw*'):
        info = (node/'device/uevent').read_text().splitlines()
        if ('HID_ID=0003:00003434:00000AA0' in info and
                'HID_NAME=Keychron Keychron K10 Max' in info and
                (node/'device/report_descriptor').read_bytes().startswith(
                    bytes.fromhex('0660ff0961a101'))):
            matches.append(node)
    if len(matches) != 1:
        raise OSError('No unique K10 Max ANSI RGB control interface')
    return matches[0]


@contextmanager
def board():
    # Give other VIA tools access between heartbeats. Never wait on their lock.
    node = discover()
    fd = os.open(Path('/dev')/node.name, os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        dev = os.fstat(fd).st_rdev
        if (node/'dev').read_text().strip() != f'{os.major(dev)}:{os.minor(dev)}':
            raise OSError('Device changed')
        yield fd
    finally:
        os.close(fd)


def exchange(fd, mode=None):
    if mode is not None and (type(mode) is not int or not IDLE <= mode <= LOST):
        raise ValueError('Invalid indicator mode')
    prefix = bytes([GET if mode is None else SET]) + CHANNEL
    packet = (prefix + bytes([mode or 0])).ljust(32, b'\0')
    if os.write(fd, b'\0' + packet) != 33:
        raise OSError('Incomplete HID report')
    deadline = time.monotonic() + 0.1
    while (remaining := deadline - time.monotonic()) > 0:
        if not select.select([fd], [], [], remaining)[0]:
            break
        data = os.read(fd, 64)
        if (len(data) == 32 and data.startswith(prefix) and data[6] <= LOST
                and data[7:] == b'\xac' + bytes(24)
                and (mode is None or data[6] == mode)):
            return data[6]
    raise OSError('Missing indicator acknowledgement')


def get_mode():
    """Read the indicator mode without renewing its lease."""
    with board() as fd:
        return exchange(fd)


def set_mode(mode):
    """No writes to an incompatible board. Require the matching GET acknowledgement."""
    if type(mode) is not int or not IDLE <= mode <= LOST:
        raise ValueError('Invalid indicator mode')
    with board() as fd:
        exchange(fd)
        return exchange(fd, mode)


@contextmanager
def hint_socket():
    directory = Path(os.environ['XDG_RUNTIME_DIR'])
    st = directory.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise OSError('Private runtime directory required')
    path = directory/'starcoil-talk.sock'
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
        sock.setblocking(False)
        try:
            old = path.lstat()
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISSOCK(old.st_mode) or old.st_uid != os.getuid():
                raise OSError('Unexpected runtime file')
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as probe:
                try:
                    probe.connect(str(path))
                except ConnectionRefusedError:
                    if os.path.samestat(old, path.lstat()):
                        path.unlink()
                else:
                    raise OSError('Watcher already running')
        mask = os.umask(0o177)
        try:
            sock.bind(str(path))
        finally:
            os.umask(mask)
        own = path.lstat()
        try:
            yield sock
        finally:
            try:
                if os.path.samestat(own, path.lstat()):
                    path.unlink()
            except FileNotFoundError:
                pass


class Watcher:
    def __init__(self, send=set_mode):
        self.send = send
        self.hint = None
        self.mode = IDLE
        self.renew_at = 0

    def hints(self, sock, now):
        # Bound work per poll even if another process misbehaves.
        for _ in range(32):
            try:
                data = sock.recv(258)
            except BlockingIOError:
                return
            if len(data) > 257 or not data.isascii() or b'\0' in data:
                continue
            owner, _, mode = data.decode('ascii').partition(' ')
            if not Gio.dbus_is_unique_name(owner):
                continue
            if mode in ('2', '3'):
                self.hint = (owner, int(mode), now + HINT_LIFETIME)
            elif mode == '0' and self.hint and self.hint[0] == owner:
                self.hint = None

    def step(self, state, now):
        previous = self.mode
        if self.hint and now >= self.hint[2]:
            self.hint = None
        if state is None or not state[1]:
            if previous == IDLE:
                return
            self.hint = None
            self.mode = IDLE
            send = LOST if state is None else IDLE
        else:
            self.mode = self.hint[1] if self.hint and self.hint[0] == state[0] else DICTATION
            if previous == self.mode and now < self.renew_at:
                return
            self.renew_at = now + REFRESH
            send = self.mode
        try:
            self.send(send)
        except OSError:
            # A busy/disconnected device gets another chance on the next
            # heartbeat. If a clear is lost the firmware's 1.8 s lease expires.
            pass


def main():
    stop = Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    watcher = Watcher()
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    with hint_socket() as sock:
        try:
            while not stop.is_set() and not bus.is_closed():
                start = time.monotonic()
                state = sample(bus)
                now = time.clock_gettime(time.CLOCK_BOOTTIME)
                watcher.hints(sock, now)
                watcher.step(state, now)
                stop.wait(max(0, POLL - (time.monotonic() - start)))
        finally:
            watcher.step(None, time.clock_gettime(time.CLOCK_BOOTTIME))
    return 0 if stop.is_set() else 1


if __name__ == '__main__':
    raise SystemExit(main())
