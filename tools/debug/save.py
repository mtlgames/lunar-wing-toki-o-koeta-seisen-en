"""Edit a game-written memory card: the save is the main program's state struct (docs/re/disc.md §Save data).

    python -X utf8 tools/debug/save.py BASE.mcd OUT.mcd step=0x2a money=999999 [u8:0x14a=1] [u16:0x1aa=6]
    python -X utf8 tools/debug/save.py BASE.mcd            # print the known fields

Offsets given as u8:/u16:/u32: are offsets into the state struct (RAM 0x80010400 + offset). No checksum: an edited
block loads as it is (tools/debug/scene_states check, --sav-cases).
"""
import sys
from pathlib import Path

BLOCK, FRAME = 8192, 128
STATE_AT, STATE_LEN = 0x200, 0x300
FIELDS = {"step": (0x1AE, 2), "money": (0x198, 4)}


def find_save(card):
    """Byte offset of the game's first save block."""
    for slot in range(1, 16):
        entry = card[FRAME * slot:FRAME * slot + 32]
        if entry[0] == 0x51 and entry[10:22] == b"BISLPM-86777":
            return BLOCK * slot
    sys.exit("no SLPM-86777 save on this card: save once in the game (tools/debug/warp.lua SCENE='save')")


def patch(card, edits):
    at = find_save(card) + STATE_AT
    for edit in edits:
        key, value = edit.split("=", 1)
        if key in FIELDS:
            off, size = FIELDS[key]
        else:
            kind, off = key.split(":")
            off, size = int(off, 0), {"u8": 1, "u16": 2, "u32": 4}[kind]
        if off + size > STATE_LEN:
            sys.exit(f"{edit}: past the {STATE_LEN:#x}-byte state")
        card[at + off:at + off + size] = int(value, 0).to_bytes(size, "little")


def main(argv):
    card = bytearray(Path(argv[0]).read_bytes())
    if len(argv) == 1:
        at = find_save(card) + STATE_AT
        for name, (off, size) in FIELDS.items():
            print(name, int.from_bytes(card[at + off:at + off + size], "little"))
        return
    patch(card, argv[2:])
    Path(argv[1]).parent.mkdir(parents=True, exist_ok=True)
    Path(argv[1]).write_bytes(card)


if __name__ == "__main__":
    main(sys.argv[1:])
