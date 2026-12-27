"""The phase 7 check: build the English disc and exit 0 only when it holds exactly what it should.

    python -X utf8 tools/check_build.py

- check.py:     dump hash, tests, script lint (control codes of every entry)
- build.py:     text, graphics and movies into build/lunar_wing_en.cue
- files:        only the text programs and the redrawn pictures and movies differ from the dump
- programs:     bytes change only in string fields, their pointers, the hooks and the element tag's x
- story:        SC.ALL keeps every command in order; the only new ones are the extra pages' #K + #T0000
- polish:       docs/polish.md has no open note
- tour.py:      the disc boots and the grid scenes are reached with the text in RAM intact
"""
import struct
import subprocess
import sys
from pathlib import Path

import english
import iso
import textmap

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom/Lunar Wing - Toki o Koeta Seisen (Japan).bin"
BUILT = ROOT / "build/lunar_wing_en.bin"
PROGRAMS = ("BIN/BATTLE.EXE", "BIN/MCARD.EXE", "BIN/VISUAL.EXE")
TEXT = {*PROGRAMS, "BIN/SC.ALL", "SLPM_867.77"}
# tools/gfx.py, staffroll.py, opening.py; their own checks (check_translation.py) look inside them.
PICTURES = {"BIN/BGALL.TIM", "BIN/BG_128.TIM", "BIN/BG_129.TIM", "BIN/BG_134.TIM", "DATA/PACKAGE/COMMON.PAC",
            "DATA/PACKAGE/EVENT.PAC", "DATA/PACKAGE/FIELD.PAC", "DATA/TIM/SHIPBG/S_PARTS.TIM",
            "DATA/TIM/WORLD/W_PARTS.TIM", "XA/STAFFEND.STR", "XA/LUNA_OP.STR"}
HOOKS = {"BIN/VISUAL.EXE": (0x29a98, 0x263c8), "BIN/MCARD.EXE": (0x230c4, 0x232f4),
         "BIN/BATTLE.EXE": (0x460b8, 0x464fc, 0x45a74)}  # RAM addresses - 0x8001f800 is the file offset


def run(*args):
    print(f"== {' '.join(args)}", flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode == 0


def allowed(path, data):
    """File offsets the English may change in a program."""
    ranges = []
    for disc_file, e in english.entries():
        if disc_file != path:
            continue
        off, box = e["off"], e["box"]
        size = english.FIXED.get(box, e.get("cap", 0))
        ranges.append((off, off + max(size, 16 if box in ("item", "unit") else 0, len(textmap.encode(e))) + 1))
        base = struct.unpack_from("<I", data, 0x18)[0] - 0x800
        for _, at in english.references(data, base + off) + [("addiu", o) for o in english.FAR.get(e["id"], [])]:
            ranges.append((at, at + 4))
    ranges += [(pc - 0x1f800, pc - 0x1f800 + 4) for pc in HOOKS[path]]
    if path == "BIN/BATTLE.EXE":
        ranges.append((english.ELEMENT_X, english.ELEMENT_X + 4))
    return {i for a, b in ranges for i in range(a, b)}


def programs(built):
    bad = []
    for path in PROGRAMS:
        old, new = (textmap.TREE / path).read_bytes(), built.read(path)
        if len(old) != len(new):
            bad.append(f"{path}: size changed")
            continue
        may = allowed(path, old)
        stray = [i for i in range(len(old)) if old[i] != new[i] and i not in may]
        if stray:
            bad.append(f"{path}: {len(stray)} bytes changed outside text, first at {stray[0]:#x}")
    path = textmap.program_path("SLPM")
    old, new = (textmap.TREE / path).read_bytes(), built.read(path)
    stray = [i for i in range(len(old)) if old[i] != new[i] and not 0x1c <= i < 0x20]
    if stray or len(new) <= len(old):
        bad.append(f"{path}: the original program changed at {stray[:4]}")
    return bad


def commands(block):
    """(command lines, number of lines ending in #K, pages) of a story block."""
    lines = block.rstrip(b"\0").split(b"\r\n")
    found = [x[:2] if x[:2] in (b"#N", b"#L") else x for x in lines
             if (x.startswith((b"#", b"//")) or not x) and x != b"#T0000"]
    # "#K" alone on its line is a command and also counted below
    return [x for x in found if x != b"#K"], sum(x.endswith(b"#K") for x in lines), lines.count(b"#T0000")


def story(built):
    old, new = (textmap.TREE / "BIN/SC.ALL").read_bytes(), built.read("BIN/SC.ALL")
    if len(old) != len(new):
        return ["SC.ALL: size changed"]
    bad = []
    for n in range(len(old) // textmap.BLOCK):
        a = commands(old[n * textmap.BLOCK:(n + 1) * textmap.BLOCK])
        b = commands(new[n * textmap.BLOCK:(n + 1) * textmap.BLOCK])
        if a[0] != b[0] or a[1] + b[2] - a[2] != b[1]:
            bad.append(f"SC.ALL block {n}: commands differ")
    return bad


def disc():
    old, new = iso.Image(ORIGINAL), iso.Image(BUILT)
    if old.files.keys() != new.files.keys():
        return ["the file list changed"]
    changed = {p for p in old.files if old.sectors(p) != new.sectors(p)}
    bad = [f"changed and should not be: {sorted(changed - TEXT - PICTURES)}"] if changed - TEXT - PICTURES else []
    bad += [f"did not change: {sorted((TEXT | PICTURES) - changed)}"] if (TEXT | PICTURES) - changed else []
    return bad + programs(new) + story(new)


def main():
    if not (run("tools/check.py") and run("tools/build.py")):
        return 1
    bad = disc()
    polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8")
    if "- [ ]" in polish:
        bad.append(f"docs/polish.md: {polish.count('- [ ]')} open notes")
    print("disc: " + ("\n  ".join(["FAILED", *bad]) if bad else "ok"), flush=True)
    return 0 if not bad and run("tools/tour.py") else 1


if __name__ == "__main__":
    sys.exit(main())
