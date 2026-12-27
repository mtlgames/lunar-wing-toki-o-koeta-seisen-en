"""Write tools/debug/scenes.tsv, the scene list scene_states.py regen proves (needs work/disc/tree).

    python -X utf8 tools/debug/gen_scenes.py

Story scenes come from VISUAL.EXE's scene table, flow steps from SLPM's table (docs/re/disc.md §Game flow), the
rest are the names warp.lua knows. The flag column is unused (warp.lua logs its own proof) but the format wants one.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TREE = ROOT / "work/disc/tree"
OUT = ROOT / "tools/debug/scenes.tsv"

VISUAL_BASE, SCENE_TABLE = 0x8001F800, 0x80040A40   # 12-byte entries (id, name pointer, block), id 500 ends
SLPM_BASE, FLOW_TABLE = 0x80010800, 0x80017DAC      # 2-byte entries (kind, parameter), kind 99 ends
EPISODE_STEPS = (0x01, 0x2C, 0x55, 0x7D, 0x9D)

# name -> frames to the proof shot
EXTRA = {
    "title": 1900, "title_menu": 2300, "load": 3400, "prologue": 3600, "save": 3300, "world_list": 2200,
    "ship": 3000, "shop": 1400, "shop_list": 4600, "battle_form": 3000, "battle_equip": 2400,
    "battle_command": 5000, "battle_orb": 5300, "battle_item": 5500, "epilogue": 3000,
    "ssmovie0": 3000, "ssmovie1": 4350, "fntout": 1500,
}


SLOW = {"v_97": 3000}    # #SS_90 shows no line of its own: it reloads VISUAL.EXE into the next scene


def story_scenes():
    """[(id, name)] of every table entry whose script exists in SC.ALL."""
    exe = (TREE / "BIN/VISUAL.EXE").read_bytes()
    script = (TREE / "BIN/SC.ALL").read_bytes()
    out = []
    for i in range(1, 1000):    # entry 0 repeats scene #SS_01
        at = SCENE_TABLE - VISUAL_BASE + 12 * i
        sid, = struct.unpack_from("<h", exe, at)
        if sid == 500:
            return out
        ptr, = struct.unpack_from("<I", exe, at + 4)
        name = exe[ptr - VISUAL_BASE:exe.index(b"%", ptr - VISUAL_BASE)]
        if name + b"\r\n" in script or name + b"%" in script:
            out.append((sid, name.decode("ascii")))
    sys.exit("scene table has no end marker")


def flow_steps():
    """[(step, kind)] for the steps a story scene doesn't cover: map, special, battle, episode card."""
    exe = (TREE / "SLPM_867.77").read_bytes()
    out = []
    for step in range(0x200):
        kind = exe[FLOW_TABLE - SLPM_BASE + 2 * step]
        if kind == 99:
            return out
        if kind != 2 or step in EPISODE_STEPS:
            out.append((step, kind))
    sys.exit("flow table has no end marker")


def main():
    rows = [("# scene", "flag (unused)", "frames")]
    rows += [(f"v_{sid}", "800105ae=0", SLOW.get(f"v_{sid}", 1500)) for sid, _ in story_scenes()]
    for step, kind in flow_steps():
        frames = 1200 if step in EPISODE_STEPS else {0: 1600, 1: 1500, 3: 5000}[kind]
        rows.append((f"s_{step:x}", "800105ae=0", frames))
    rows += [(name, "800105ae=0", frames) for name, frames in EXTRA.items()]
    OUT.write_text("".join("\t".join(map(str, r)) + "\n" for r in rows), encoding="utf-8", newline="\n")
    print(f"{len(rows) - 1} scenes -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
