#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline tests. Derive the matrix from the pinned board definition."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import ROOT, KEYMAP

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path,help="A generated QMK source directory")
    args=parser.parse_args()
    src=args.source.resolve()
    data=(src/KEYMAP.parents[1]/"rgb.c").read_text().split("led_config_t g_led_config = {")[1]
    matrix=data.split("Key Matrix to RGB Index")[1].split("},\n    {")[0]
    cells=[255 if entry=="__" else int(entry) for entry in re.findall(r"\b(?:__|\d+)\b",matrix)]
    if len(cells)!=120 or sorted(e for e in cells if e!=255)!=list(range(108)):
        raise RuntimeError("Unexpected LED matrix")
    with tempfile.TemporaryDirectory() as workdir:
        work=Path(workdir)
        (work/"led_map.bin").write_bytes(bytes(cells))
        subprocess.run([os.environ.get("CC","cc"),"-std=c11","-O2","-Wall","-Wextra","-Werror",
                        "-Wno-unused-parameter","-fsanitize=undefined,bounds","-fsanitize-undefined-trap-on-error",
                        "-I",str(src/KEYMAP),ROOT/"tests/hooks.c","-o",work/"hooks"],check=True)
        subprocess.run([work/"hooks"],cwd=work,check=True)
    subprocess.run([sys.executable,"-IB",ROOT/"via/test_verify.py"],check=True)
    subprocess.run([sys.executable,"-IB",ROOT/"via/test_boot_chord.py"],check=True)
    subprocess.run([sys.executable,"-IB",ROOT/"via/boot_chord.py","--elf",
                    src/".build/keychron_k10_max_ansi_rgb_via.elf"],check=True)

if __name__=="__main__":
    main()
