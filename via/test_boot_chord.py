# SPDX-License-Identifier: MIT
"""Exercise the temporary binding entirely in memory."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boot_chord as b


class BootChord(unittest.TestCase):
    def setUp(self):
        self.keys = list(b.example())
        self.keys[479] = 0x1234  # Unrelated customization
        self.plan = b.Plan(self.keys)
        self.armed = self.plan.armed(self.keys)

    def test_only_two_fn_cells(self):
        diff = {i: k for i, k in enumerate(self.armed) if self.keys[i] != k}
        self.assertEqual(diff, {138: 0x7C00, 378: 0x7C00})

    def test_restore_on_return_timeout_or_partial_write(self):
        for pending in ((), (138,), (378,), (138, 378)):
            with self.subTest(pending=pending):
                current = self.keys.copy()
                for i in pending:
                    current[i] = self.armed[i]
                edits = self.plan.restore_cells(current)
                self.assertEqual(edits, tuple((i, 1) for i in pending))
                for i, code in edits:
                    current[i] = code
                self.assertEqual(current, self.keys)
                self.assertFalse(self.plan.restore_cells(current))

    def test_snapshot_is_immutable_and_drift_stops_arm(self):
        self.keys[479] = 0
        self.assertEqual(self.plan.original[479], 0x1234)
        with self.assertRaises(ValueError):
            self.plan.armed(self.keys)

    def test_conflicts_stop_restore(self):
        for i in (138, 378, 18, 258, 479):
            changed = list(self.armed)
            changed[i] = 0x1235
            with self.assertRaises(ValueError):
                self.plan.restore_cells(changed)

    def test_reject_unknown_or_already_armed_layout(self):
        for i in (18, 138, 258, 378, 112, 352):
            changed = self.keys.copy()
            changed[i] = b.BOOT
            with self.assertRaises(ValueError):
                b.Plan(changed)

    def test_bad_readbacks(self):
        for bad in (self.keys[:-1], self.keys + [0], self.keys[:-1] + [-1],
                    self.keys[:-1] + [65536], self.keys[:-1] + [True]):
            with self.assertRaises(ValueError):
                self.plan.restore_cells(bad)


if __name__ == "__main__":
    unittest.main()
