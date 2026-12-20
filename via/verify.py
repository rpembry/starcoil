#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check a K10 Max ANSI RGB VIA profile entirely offline. No HID or flash I/O."""
import argparse
import json
from pathlib import Path
import struct
import sys

ROWS, COLS, LAYERS = 6, 20, 4
TOTAL = ROWS * COLS * LAYERS
RESERVED = ((0, 19), (3, 13))
PROFILE = Path(__file__).with_name("profile.json")
MOD = {"Ctrl": 1, "Shift": 2, "Alt": 4, "GUI": 8}
KEY = {chr(65 + n): n + 4 for n in range(26)}
KEY.update({k: 0x1E + n for n, k in enumerate("1234567890")})
KEY.update({f"F{k}": 0x68 + k - 13 for k in range(13, 25)})
KEY.update(Space=0x2C, CapsLock=0x39, Print=0x46, NumLock=0x53,
           KPDivide=0x54, KPPlus=0x57)
SPECIAL = {"Transparent": 1, "RGB toggle": 0x7820, "RGB next": 0x7821}


def require(value, message):
    if not value:
        raise ValueError(message)


def cell(layer, row, col):
    return (layer * ROWS + row) * COLS + col


def code(chord, slot):
    if chord == "Sequence":
        return 0x7700 + slot
    if chord in SPECIAL:
        return SPECIAL[chord]
    *mods, base = chord.split("+")
    require(base in KEY and len(set(mods)) == len(mods) and set(mods) <= MOD.keys(),
            "Unexpected key or modifier")
    return (sum(MOD[m] for m in mods) << 8) | KEY[base]


def encode(events):
    """Build one zero-terminated QMK Send String sequence from discrete events."""
    result = bytearray()
    held = set()
    for op, key in events:
        if op == "wait_ms":
            require(not held and type(key) is int and 1 <= key <= 9999,
                    "Use a 1–9999 ms wait with all modifiers released")
            result += bytes((1, 4)) + f"{key}|".encode("ascii")
        elif op == "tap":
            require(key in KEY, "Tap must be one basic HID usage")
            result += bytes((1, 1, KEY[key]))
        else:
            require(op in ("down", "up") and key in MOD and
                    (key in held) == (op == "up"), "Unbalanced modifier event")
            # Left Control, Shift, Alt and GUI are usages E0 through E3.
            result += bytes((1, 2 if op == "down" else 3, 0xDF + MOD[key].bit_length()))
            if op == "down":
                held.add(key)
            else:
                held.remove(key)
    require(result and not held, "Empty sequence or unreleased modifier")
    return bytes(result) + b"\x00"


def compile_profile(profile):
    require(profile["board"] == "Keychron K10 Max ANSI RGB" and
            profile["layers"] == ["Mac", "Mac Fn", "Windows", "Windows Fn"] and
            profile["reserved"] == [list(p) for p in RESERVED], "Wrong profile layout")
    slot = profile["sequence"]["slot"]
    require(type(slot) is int and 0 <= slot < 16, "Use a zero-based macro slot from 0 to 15")
    patch = {}
    names = set()
    for name, row, col, *layers in profile["bindings"]:
        require(name and name not in names and len(layers) == LAYERS, "Bad binding row")
        names.add(name)
        require(type(row) is type(col) is int and 0 <= row < ROWS and 0 <= col < COLS
                and (row, col) not in RESERVED and cell(0, row, col) not in patch,
                "Duplicate, invalid or reserved matrix position")
        for layer, chord in enumerate(layers):
            patch[cell(layer, row, col)] = code(chord, slot)
    refs = {i for i, value in patch.items() if value == 0x7700 + slot}
    require(refs == {cell(l, 2, 18) for l in (0, 2)}, "Assign the sequence to keypad 8 only")
    return patch, encode(profile["sequence"]["events"])


def defaults(path):
    """Locate only the keymaps object in an unstripped ARM ELF32 QMK build."""
    with path.open("rb") as f:
        def read(offset, count):
            f.seek(offset)
            block = f.read(count)
            require(len(block) == count, "Truncated ELF")
            return block

        header = read(0, 52)
        require(header[:6] == b"\x7fELF\x01\x01" and
                struct.unpack_from("<HH", header, 16) == (2, 40),
                "Use a linked little-endian ARM ELF32")
        start = struct.unpack_from("<I", header, 32)[0]
        width, count = struct.unpack_from("<HH", header, 46)
        require(width == 40 and count > 0, "Missing ELF section headers")
        sections = [struct.unpack("<10I", read(start + i * width, width)) for i in range(count)]
        symbols = []
        for section in sections:
            if section[1] != 2:  # SHT_SYMTAB
                continue
            strings = sections[section[6]]
            require(section[9] == 16 and strings[1] == 3, "Invalid symbol table")
            for i in range(0, section[5], 16):
                name, address, size, info, _, index = struct.unpack("<IIIBBH", read(section[4] + i, 16))
                if size != TOTAL * 2 or info & 15 != 1 or name + 8 > strings[5]:
                    continue
                if read(strings[4] + name, 8) != b"keymaps\x00":
                    continue
                data = sections[index]
                offset = address - data[3]
                require(data[1] == 1 and 0 <= offset <= data[5] - size, "Invalid keymap object")
                symbols.append(struct.unpack(f"<{TOTAL}H", read(data[4] + offset, size)))
    require(len(symbols) == 1, "Expected one 960-byte keymaps symbol")
    return symbols[0]


def parse_map(path):
    """Allow only a map-only JSON export. Never print assignments from the input."""
    obj = json.loads(path.read_text(encoding="utf-8"))
    require(isinstance(obj, dict) and "keymap" in obj and
            set(obj) <= {"keymap", "firmware", "layout", "transport"},
            "Supply only a sanitized map, never a backup or macro file")
    value = obj["keymap"]
    require(isinstance(value, str) and len(value) == TOTAL * 4, "Expected 480 keycodes")
    return struct.unpack(f">{TOTAL}H", bytes.fromhex(value))


def compare(patch, actual, baseline=None):
    expected = {}
    if baseline is not None:
        expected.update(enumerate(baseline))
        for layer in range(LAYERS):
            for row, col in RESERVED:
                del expected[cell(layer, row, col)]
    expected.update(patch)
    failed = [divmod(i, COLS) for i, value in expected.items() if value != actual[i]]
    if failed:
        positions = ", ".join(f"L{rc // ROWS} R{rc % ROWS} C{col}" for rc, col in failed)
        raise ValueError(f"{len(failed)} mismatches at {positions}")
    return len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map", type=Path, help="sanitized JSON with keymap hex, big-endian")
    parser.add_argument("--elf", type=Path, help="unstripped QMK ELF to include unchanged cells")
    parser.add_argument("--codes", action="store_true", help="print only example assignments and sequence")
    args = parser.parse_args()
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    patch, sequence = compile_profile(profile)
    if args.codes:
        for name, row, col, *_ in profile["bindings"]:
            values = [f"0x{patch[cell(l, row, col)]:04X}" for l in range(LAYERS)]
            print(f"{name:12} R{row} C{col:02}   " + "  ".join(values))
        print("Example slot", profile["sequence"]["slot"], sequence.hex(" "))
    print(f"Profile OK. {len(patch)} cells, one {len(sequence)}-byte control sequence.")
    baseline = defaults(args.elf) if args.elf else None
    if baseline is not None:
        diff = [i for i in patch if patch[i] != baseline[i]]
        print(f"{len(diff)} changes across {len({i % (ROWS * COLS) for i in diff})} positions vs ELF.")
    if args.map:
        count = compare(patch, parse_map(args.map), baseline)
        print(f"Matched {count} map cells. Reserved positions and stored macro contents excluded.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, struct.error) as exc:
        sys.exit(str(exc) if isinstance(exc, ValueError) else "Cannot read profile, map or ELF")
