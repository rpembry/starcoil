#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Plan a temporary Fn+Triangle mapping offline. No device access or flashing."""
import argparse
from dataclasses import dataclass, field
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify import TOTAL, cell, defaults, require

BOOT = 0x7C00  # QK_BOOT in the pinned Keychron tree
SLOTS = (cell(1, 0, 18), cell(3, 0, 18))
TRIANGLE = (0x69, 1, 1, 1)  # F14, transparent, transparent, transparent
FN = (0x5221, 1, 0x5223, 1)  # MO(1) and MO(3) on their respective bases


def checked(values):
    values = tuple(values)
    require(len(values) == TOTAL and all(type(x) is int and 0 <= x <= 65535 for x in values),
            "Expected four layers of 6 x 20 unsigned 16-bit keycodes")
    return values


@dataclass(frozen=True)
class Plan:
    original: tuple = field(repr=False)

    def __post_init__(self):
        keys = checked(self.original)
        for row, col, want in ((0, 18, TRIANGLE), (5, 12, FN)):
            require(tuple(keys[cell(layer, row, col)] for layer in range(4)) == want,
                    "Unexpected Fn or Triangle binding. Inspect the original map first.")
        object.__setattr__(self, "original", keys)

    def armed(self, current):
        """Return the expected readback only if the second map matches the first."""
        require(checked(current) == self.original, "Map changed before arming")
        result = list(self.original)
        for slot in SLOTS:
            result[slot] = BOOT
        return tuple(result)

    def restore_cells(self, current):
        """Return only the cells still armed, even after a one-layer interruption."""
        keys = checked(current)
        changes = []
        for index, (was, now) in enumerate(zip(self.original, keys)):
            if was == now:
                continue
            require(index in SLOTS and now == BOOT, "Unexpected keymap change. Stop and inspect.")
            changes.append((index, was))
        return tuple(changes)


def example():
    keys = [0] * TOTAL
    for layer in range(4):
        keys[cell(layer, 0, 18)] = TRIANGLE[layer]
        keys[cell(layer, 5, 12)] = FN[layer]
    return tuple(keys)


def demo(keys):
    plan = Plan(keys)
    armed = plan.armed(keys)
    print("Offline rehearsal only. No USB access.")
    print("1   Save 480 assignments. Compare a second read before making changes.")
    print("2   Mac Fn and Windows Fn   ·   row 0, column 18   ·   KC_TRNS → QK_BOOT")
    print("3   Physical step in a real update   ·   hold Fn, tap △, release both.")
    print("4   The host verifies DFU on the same USB port, updates and checks readback.")
    restored = list(armed)
    for index, value in plan.restore_cells(armed):
        restored[index] = value
    require(tuple(restored) == plan.original, "Restoration failed")
    print("5   Restore both Fn cells. All 480 simulated assignments match.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elf", type=Path, help="Use compiled defaults from the generic QMK build")
    args = parser.parse_args()
    try:
        demo(defaults(args.elf) if args.elf else example())
    except (OSError, ValueError, IndexError) as exc:
        sys.exit(str(exc) if isinstance(exc, ValueError) else "Cannot read ELF")
