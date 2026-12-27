"""Where the story script lives: BIN/SC.ALL and the scene table in BIN/VISUAL.EXE (docs/re/text.md)."""
import struct

BLOCK = 0x19000          # SC.ALL is 16 of these; the game loads one at a time
SCENE_TABLE = 0x80040A44  # (name pointer, block, scene id) * 460


def exe_base(exe):
    """RAM address of file offset 0 of a PS-X EXE."""
    return struct.unpack_from('<I', exe, 0x18)[0] - 0x800


def scene_table(exe):
    """[(name without its '%' terminator, block, id)] from VISUAL.EXE."""
    base, out, addr = exe_base(exe), [], SCENE_TABLE
    while True:
        ptr, block, ident = struct.unpack_from('<III', exe, addr - base)
        if not base < ptr < base + len(exe):
            return out
        start = ptr - base
        out.append((exe[start:exe.index(b'\0', start)].rstrip(b'%'), block, ident))
        addr += 12


def blocks(sc):
    return [sc[i:i + BLOCK] for i in range(0, len(sc), BLOCK)]
