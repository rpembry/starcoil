# SPDX-License-Identifier: MIT
"""Synthetic, offline regression tests. Run with python3 -IB test_verify.py."""
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify as v


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = json.loads(v.PROFILE.read_text())
        self.patch, self.payload = v.compile_profile(self.profile)

    def test_profile(self):
        self.assertEqual(len(self.patch), 88)
        for layer in range(4):
            codes = {(r, c): self.patch.get(v.cell(layer, r, c))
                     for r in range(6) for c in range(20)}
            self.assertEqual(codes[5, 18], (0x016E, 0x0D11)[layer % 2])
            self.assertEqual(codes[1, 19], (0x050D, 0x0D0E)[layer % 2])
            self.assertEqual(codes[0, 15], codes[3, 0])
            self.assertEqual(codes[3, 0], (0x016E, 0x0039)[layer % 2])
            self.assertEqual(codes[2, 18], (0x7708, 0x012C)[layer % 2])
            self.assertEqual(codes[0, 14], (0x46, 1)[layer % 2])
            self.assertEqual(codes[3, 14], (0x0712, 0x0709)[layer % 2])
            self.assertEqual(codes[3, 15], (0x0705, 0x0057)[layer % 2])
            self.assertEqual(codes[2, 3], (0x0008, 0x0D08)[layer % 2])
            self.assertEqual(codes[3, 2], (0x16, 0x0516)[layer % 2])
            self.assertEqual(codes[4, 7], (0x11, 1)[layer % 2])
            self.assertEqual(codes[0, 16], (0x6D, 0x7820, 0x7821, 0x7820)[layer])
            for pos in v.RESERVED:
                self.assertIsNone(codes[pos])

    def test_recall_chords(self):
        for layer in (0, 2):
            cloud = self.patch[v.cell(layer, 1, 19)]
            local = self.patch[v.cell(layer + 1, 1, 19)]
            self.assertEqual(cloud, v.code("Ctrl+Alt+J", 8))
            self.assertEqual(local, v.code("Ctrl+Alt+GUI+K", 8))
            self.assertNotEqual(local & 0xFF, cloud & 0xFF)
            self.assertNotEqual(local & ~(v.MOD["GUI"] << 8), cloud)
            self.assertEqual(local | (v.MOD["Shift"] << 8),
                             v.code("Ctrl+Alt+GUI+Shift+K", 8))

    def test_profile_without_recall(self):
        # The preceding 21-position profile can still be checked independently.
        self.profile["bindings"] = [row for row in self.profile["bindings"]
                                    if row[0] != "Keypad *"]
        previous, payload = v.compile_profile(self.profile)
        self.assertEqual(len(previous), 84)
        self.assertEqual(payload, self.payload)
        removed = {v.cell(layer, 1, 19) for layer in range(4)}
        self.assertEqual(previous, {i: code for i, code in self.patch.items() if i not in removed})

    def test_delay_between_released_chords(self):
        ctrl_space = bytes.fromhex("01 02 e0 01 01 2c 01 03 e0")
        gui_d = bytes.fromhex("01 02 e3 01 01 07 01 03 e3")
        self.assertEqual(self.payload, ctrl_space + b"\x01\x041000|" + gui_d + b"\x00")
        self.profile["sequence"]["slot"] = 11
        patch, payload = v.compile_profile(self.profile)
        self.assertEqual([k for k in patch if patch[k] == 0x770B], [58, 298])
        self.assertEqual(payload, self.payload)

    def test_invalid_sequences(self):
        for events in ([["up", "GUI"]], [["down", "Ctrl"]],
                       [["down", "GUI"], ["wait_ms", 1], ["up", "GUI"]],
                       [["wait_ms", 10000]], [["text", "example"]]):
            with self.assertRaises(ValueError):
                v.encode(events)

    def test_invalid_positions(self):
        bad = self.profile["bindings"][0].copy()
        self.profile["bindings"].append(bad)
        bad[0] = "Another"
        for bad[1], bad[2] in ((0, 14), (0, 19), (3, 13), (2, -1), (6, 0)):
            with self.assertRaises(ValueError):
                v.compile_profile(self.profile)

    def test_compare(self):
        base = [0] * v.TOTAL
        actual = list(base)
        for i, value in self.patch.items():
            actual[i] = value
        for pos in v.RESERVED:
            for layer in range(4):
                actual[v.cell(layer, *pos)] = 0xFFFF
        self.assertEqual(v.compare(self.patch, actual), 88)
        self.assertEqual(v.compare(self.patch, actual, base), 472)
        actual[0] = 0xFFFF
        with self.assertRaisesRegex(ValueError, "^1 mismatches at L0 R0 C0$"):
            v.compare(self.patch, actual, base)
        actual[v.cell(1, 2, 3)] = 0xFFFF
        with self.assertRaisesRegex(ValueError, "^1 mismatches at L1 R2 C3$"):
            v.compare(self.patch, actual)

    def test_read_elf(self):
        # Synthetic linked ARM image with one object inside a data section.
        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.elf"
            image = bytearray(1280)
            image[:6] = b"\x7fELF\x01\x01"
            struct.pack_into("<HH", image, 16, 2, 40)
            struct.pack_into("<I", image, 32, 52)
            struct.pack_into("<HH", image, 46, 40, 4)
            def section(n, kind, start, offset, size, link=0, stride=0):
                struct.pack_into("<10I", image, 52 + n * 40, 0, kind, 0, start,
                                 offset, size, link, 0, 1, stride)
            section(1, 1, 0x8000, 300, 970)
            section(2, 2, 0, 220, 32, 3, 16)
            section(3, 3, 0, 260, 9)
            image[260:269] = b"\x00keymaps\x00"
            struct.pack_into("<IIIBBH", image, 236, 1, 0x800A, 960, 17, 0, 1)
            struct.pack_into("<480H", image, 310, *range(480))
            path.write_bytes(image)
            self.assertEqual(v.defaults(path), tuple(range(480)))
            path.write_bytes(image[:400])
            with self.assertRaises(ValueError):
                v.defaults(path)

    def test_input_format(self):
        with TemporaryDirectory() as folder:
            f = Path(folder) / "map.json"
            raw = struct.pack(">480H", *range(480)).hex()
            f.write_text(json.dumps({"keymap": raw}))
            self.assertEqual(v.parse_map(f), tuple(range(480)))
            for values in ({"keymap": raw[:-4]}, {"keymap": raw, "macros": []}, {}):
                f.write_text(json.dumps(values))
                with self.assertRaises(ValueError):
                    v.parse_map(f)
            with self.assertRaises(ValueError):
                v.defaults(f)


if __name__ == "__main__":
    unittest.main()
