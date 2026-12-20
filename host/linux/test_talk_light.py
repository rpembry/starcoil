#!/usr/bin/python3 -IB
# SPDX-License-Identifier: MIT
"""Offline indicator tests. Fake HID, synthetic time and a disposable D-Bus session."""
from contextlib import nullcontext
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import talk_light as light


class Policy(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.w = light.Watcher(self.calls.append)
        self.on = (':1.33', True)
        self.off = (':1.33', False)
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, XDG_RUNTIME_DIR=tmp))
        self.path = Path(tmp)/'starcoil-talk.sock'
        self.sock = self.enterContext(light.hint_socket())
        self.client = self.enterContext(socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM))

    def hint(self, data, now):
        self.client.sendto(data, str(self.path))
        self.w.hints(self.sock, now)

    def test_ordinary_dictation_repeated_start_refresh_stop(self):
        for start in (1, 3, 5):
            for offset in (0, 0.125, 0.25, 0.375, 0.5, 0.625):
                self.w.step(self.on, start + offset)
            self.w.step(self.off, start + 0.75)
            self.w.step(self.off, start + 1.0)
        self.assertEqual(self.calls, [1, 1, 0] * 3)

    def test_hints_never_initiate_listening(self):
        self.hint(b':1.33 2', 0)
        for state in [None, self.off, self.off]:
            self.w.step(state, 0.1)
        self.assertEqual(self.calls, [])
        self.w.step(self.on, 0.2)
        self.hint(b':1.33 2', 0.6)
        self.w.step(self.on, 1.3)
        self.w.step(self.off, 1.4)
        self.w.step(self.on, 1.5)
        self.assertEqual(self.calls, [2, 2, 0, 1])

    def test_writing_hint_expiry_and_clear(self):
        self.hint(b':1.33 3', 0)
        self.w.step(self.on, 0)
        self.w.step(self.on, 1.19)
        self.w.step(self.on, 1.2)
        self.hint(b':1.33 3', 1.3)
        self.w.step(self.on, 1.3)
        self.hint(b':1.33 0', 1.35)
        self.w.step(self.on, 1.35)
        self.w.step(self.off, 1.4)
        self.assertEqual(self.calls, [3, 3, 1, 3, 1, 0])

    def test_owner_and_malformed_messages(self):
        self.hint(b':1.33 2', 0)
        self.w.step((':1.34', True), 0)
        self.hint(b':1.34 3', 0.1)
        for data in [b':1.33 0', b'\xff', b'service 2', b'\0 3', b':1.34 2\n',
                     b':1.34 0 1', b':1.34 4', b':1.34 1', b':1.34 2' + bytes(500)]:
            self.hint(data, 0.1)
        self.w.step((':1.34', True), 0.2)
        self.assertEqual(self.calls, [1, 3])

    def test_lost_once_then_recover(self):
        self.hint(b':1.33 3', 0)
        for tick, state in enumerate([self.on, None, None, self.off, self.on, self.off, None]):
            self.w.step(state, tick/8)
        self.assertEqual(self.calls, [3, 4, 1, 0])

    def test_disconnected_or_locked_does_not_spin(self):
        sender = Mock(side_effect=[BlockingIOError(), OSError(), 1, 0])
        watcher = light.Watcher(sender)
        for tick in range(9):
            watcher.step(self.on, tick/8)
        watcher.step(self.off, 1.125)
        self.assertEqual([c.args for c in sender.call_args_list], [(1,), (1,), (1,), (0,)])

    def test_private_socket_and_no_takeover(self):
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        with self.assertRaises(OSError), light.hint_socket():
            self.fail()
        self.hint(b':1.33 2', 0)
        self.w.step(self.on, 0)
        self.assertEqual(self.calls, [2])

    def test_stale_and_unsafe_runtime(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, XDG_RUNTIME_DIR=tmp):
            path = Path(tmp)/'starcoil-talk.sock'
            with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as old:
                old.bind(str(path))
            with light.hint_socket():
                self.assertTrue(path.is_socket())
            self.assertFalse(path.exists())
            path.touch()
            with self.assertRaises(OSError), light.hint_socket():
                self.fail()
            self.assertTrue(path.is_file())
            path.unlink()
            os.chmod(tmp, 0o755)
            with self.assertRaises(OSError), light.hint_socket():
                self.fail()


def ack(command, mode):
    return bytes([command, 0, 0x73, 0x53, 0x43, 1, mode, 0xac]) + bytes(24)


class Hardware(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(light, 'board', side_effect=lambda: nullcontext(19)))
        self.write = self.enterContext(patch.object(light.os, 'write', return_value=33))
        self.read = self.enterContext(patch.object(light.os, 'read'))
        self.select = self.enterContext(patch.object(light.select, 'select', return_value=([19],[],[])))

    def test_reports_and_acknowledgements(self):
        self.read.side_effect = [ack(8, 2)]
        self.assertEqual(light.get_mode(), 2)
        for mode in range(5):
            self.read.side_effect = [ack(8, 0), ack(7, mode)]
            self.assertEqual(light.set_mode(mode), mode)
        get = b'\x00\x08\x00\x73SC\x01' + bytes(26)
        expected = [get]
        for mode in range(5):
            expected += [get, b'\x00\x07\x00\x73SC\x01' + bytes([mode]) + bytes(25)]
        self.assertEqual([c.args for c in self.write.call_args_list], [(19, v) for v in expected])

    def test_no_set_on_unknown_device(self):
        for reply in [bytes(32), ack(7, 0), ack(8, 5), ack(8, 0)[:7],
                      ack(8, 0)[:-1]+b'x', ack(8, 0).replace(b'SC',b'XX')]:
            self.write.reset_mock()
            self.read.return_value = reply
            self.select.side_effect = [([19], [], []), ([], [], [])]
            with self.assertRaises(OSError):
                light.set_mode(3)
            self.assertEqual(self.write.call_count, 1)

    def test_wrong_set_echo_and_short_write(self):
        self.read.side_effect = [ack(8, 1), ack(7, 2)]
        self.select.side_effect = [([19], [], []), ([19], [], []), ([], [], [])]
        with self.assertRaises(OSError):
            light.set_mode(1)
        self.write.return_value = 32
        with self.assertRaises(OSError):
            light.get_mode()

    def test_bad_modes_rejected_before_io(self):
        for mode in (-1, 5, 0x55, True, None, '1'):
            with self.assertRaises(ValueError):
                light.set_mode(mode)
        self.write.assert_not_called()


class Integration(unittest.TestCase):
    def test_private_dbus(self):
        with tempfile.TemporaryDirectory(prefix='quick-note-', dir='/tmp') as home:
            subprocess.run(['dbus-run-session', '--', sys.executable, '-IB', __file__, '--isolated'],
                env=dict(HOME=home, PATH='/usr/bin:/bin', WAYLAND_DISPLAY='quick-qa', LANG='C.UTF-8'),
                check=True, timeout=10)


def isolated():
    home = Path.home()
    if not (home.parent == Path('/tmp') and home.name.startswith('quick-note-')
            and os.environ.get('DBUS_SESSION_BUS_ADDRESS','').startswith('unix:path=/tmp/')
            and os.environ.get('WAYLAND_DISPLAY') == 'quick-qa'):
        raise SystemExit('Expected disposable session')
    from wispr import Flow
    bus = light.Gio.bus_get_sync(light.Gio.BusType.SESSION)
    assert light.sample(bus) is None
    events = []
    watcher = light.Watcher(events.append)
    proc = subprocess.Popen([sys.executable, '-IB', HERE/'mock_wispr.py'])
    try:
        for _ in range(100):
            if (home/'ready-wispr').exists():
                break
            time.sleep(.02)
        flow = Flow()
        assert light.sample(bus) == (flow.owner, False)
        for i, command in enumerate(('Start', 'Stop', 'Start', 'Cancel', 'Start')):
            flow.command(command)
            watcher.step(light.sample(bus), i)
    finally:
        proc.terminate()
        proc.wait(timeout=2)
    watcher.step(light.sample(bus), 6)
    assert events == [1, 0, 1, 0, 1, 4]
    assert (home/'events').read_text().splitlines() == ['Start','Stop','Start','Cancel','Start']


if __name__ == '__main__':
    if sys.argv[1:] == ['--isolated']:
        isolated()
    else:
        unittest.main()
