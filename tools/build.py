#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Assemble in a new directory from pinned Git objects. Never open a keyboard."""
import argparse
import datetime
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = "666862cb8123b64a6b96718d739c6203ad99031f"
KEYMAP = Path("keyboards/keychron/k10_max/ansi/rgb/keymaps/via")
NAME = "keychron_k10_max_ansi_rgb_via"
TARGET = "keychron/k10_max/ansi/rgb:via"

def git(src, *args):
    return subprocess.check_output(["git", "-C", src, *args], text=True).strip()

def export(src, ref, dst):
    dst.mkdir(parents=True, exist_ok=True)
    paths=[]
    if ref==BASE:
        # Restrict a partial clone to this target and the build system.
        paths="builddefs data docs drivers layouts lib platforms quantum tmk_core util keyboards/keychron/common keyboards/keychron/k10_max".split()
        for prefix in ("","keyboards/","keyboards/keychron/"):
            for line in git(src,"ls-tree",ref+":"+prefix).splitlines():
                meta,name=line.split("\t",1)
                if " blob " in meta:
                    paths.append(prefix+name)
    with subprocess.Popen(["git","-C",src,"archive",ref,"--",*paths],stdout=subprocess.PIPE) as proc:
        subprocess.run(["tar","-xf","-","-C",dst],stdin=proc.stdout,check=True)
        if proc.wait():
            raise RuntimeError("Cannot extract "+ref)

def prepare(repo, work, stamp=None):
    if git(repo,"rev-parse",BASE+"^{commit}")!=BASE:
        raise RuntimeError("Missing pinned Keychron commit")
    work.mkdir(parents=True,mode=0o700,exist_ok=False)
    src=work/"source"
    export(repo,BASE,src)
    for entry in git(repo,"ls-tree","-r",BASE).splitlines():
        if not entry.startswith("160000 commit "):
            continue
        meta,path=entry.split("\t",1)
        export(repo/path,meta.split()[-1],src/path)
    assemble(src)
    if stamp:
        pin_stamp(src,stamp)
    return src

def assemble(src):
    patch=ROOT/"firmware/modules/via-layout/quantum-via.patch"
    subprocess.run(["git","apply","--no-index","--whitespace=error",patch],cwd=src,check=True)
    shutil.copytree(ROOT/"firmware/keymap",src/KEYMAP,dirs_exist_ok=True)

def pin_stamp(src,stamp):
    # QMK at this revision embeds the local wall clock even under SKIP_GIT.
    # Pin the generator input only in this new build tree, never edit a binary.
    fmt="%Y-%m-%d-%H:%M:%S"
    if datetime.datetime.strptime(stamp,fmt).strftime(fmt)!=stamp:
        raise ValueError("Expected YYYY-MM-DD-HH:MM:SS")
    version=src/"lib/python/qmk/cli/generate/version_h.py"
    original=version.read_text()
    old="current_time = strftime(TIME_FMT)"
    if original.count(old)!=1:
        raise RuntimeError("Unexpected QMK version generator")
    version.write_text(original.replace(old,"current_time = "+repr(stamp)))

def compile_qmk(src, jobs):
    home=src.parent/"home"
    home.mkdir(exist_ok=True)
    env=dict(os.environ,QMK_HOME=str(src),HOME=str(home),QMK_USERSPACE="",
             PYTHONDONTWRITEBYTECODE="1",LC_ALL="C.UTF-8")
    subprocess.run(["make","-j"+str(jobs),TARGET,"SKIP_GIT=yes","QMK_USERSPACE="],
                   cwd=src,env=env,check=True)
    fw=src/".build"/(NAME+".bin")
    print(hashlib.sha256(fw.read_bytes()).hexdigest(),fw)
    return fw

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout",type=Path,help="Keychron QMK with submodules")
    parser.add_argument("output",type=Path,help="A new private build folder")
    parser.add_argument("--stamp",help="Fixed version stamp for reproduction only")
    parser.add_argument("--jobs",type=int,default=6)
    args=parser.parse_args()
    os.umask(0o077)
    if args.jobs<1:
        parser.error("jobs must be positive")
    compile_qmk(prepare(args.checkout.resolve(),args.output.resolve(),args.stamp),args.jobs)

if __name__=="__main__":
    main()
