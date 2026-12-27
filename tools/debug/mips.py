"""Inspect the PS-X EXEs. Example: python tools/debug/mips.py VISUAL 2633c 26440 or VISUAL call 2633c."""
import struct
import sys
from pathlib import Path

import capstone

sys.path.append(str(Path(__file__).resolve().parents[1]))
from textmap import TREE, program_path


def disasm(name, *args):
    data = (TREE / program_path(name)).read_bytes()
    base = struct.unpack_from("<I", data, 24)[0] - 2048
    if args[0] == "call":
        for addr in args[1:]:
            target = int(addr, 16) & 0x0fffffff
            print(addr, " ".join(f"{base+i:08x}" for i in range(2048, len(data), 4)
                                 if struct.unpack_from("<I", data, i)[0] in
                                 (0x0c000000 + target // 4, 0x08000000 + target // 4)))
        return
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32)
    md.skipdata = True
    start, end = (int(x, 16) | 0x80000000 for x in args)
    for pc, _, op, operands in md.disasm_lite(data[start-base:end-base], start):
        print(f"{pc & 0xffffff:05x} {op} {operands}".replace("$", ""))


if __name__ == "__main__":
    disasm(*sys.argv[1:])
