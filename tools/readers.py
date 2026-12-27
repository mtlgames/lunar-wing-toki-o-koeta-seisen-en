"""Where a MIPS program reads an address range: independent of english.references, which the build patches with.

A reader is a data word holding an address, or an instruction (addiu, ori, load, store) whose base register can hold
a lui-built value on some path to it. Paths are followed backwards through branches and jumps, so a lui far away or
in another block's delay slot is found; a call ends a path for the registers it may overwrite. Addresses passed in
registers between functions, or built from $gp, are not seen.
"""
import struct

LOADS, STORES = set(range(32, 39)), set(range(40, 47))
WRITES_RT = set(range(8, 16)) | LOADS
CALLER_SAVED = set(range(1, 16)) | {24, 25, 31}
LIMIT = 2000  # instructions looked at per use


def signed(imm):
    return imm - ((imm & 0x8000) << 1)


class Program:
    def __init__(self, data, base):
        """data: a PS-X program or overlay; base: the address of file offset 0."""
        self.base = base
        self.words = struct.unpack(f"<{len(data) // 4}I", data[:len(data) // 4 * 4])
        self.jumps = {}  # target index: delay slot indexes that continue there
        for i, w in enumerate(self.words):
            op, rt = w >> 26, w >> 16 & 31
            if op in (4, 5, 6, 7) or op == 1 and rt in (0, 1):
                self.jumps.setdefault(i + 1 + signed(w & 0xffff), []).append(i + 1)
            elif op == 2:
                target = ((base + i * 4 + 4) & 0xf0000000 | (w & 0x3ffffff) << 2) - base
                self.jumps.setdefault(target // 4, []).append(i + 1)

    def op(self, i):
        """(kind of the control transfer at index i): "j" never falls through, "call" returns, else None."""
        if not 0 <= i < len(self.words):
            return None
        w = self.words[i]
        op, fn = w >> 26, w & 63
        if op == 2 or op == 0 and fn == 8 or op == 4 and w >> 16 & 0x3ff == 0:
            return "j"
        if op == 3 or op == 0 and fn == 9:
            return "call"
        return None

    def before(self, k, reg):
        """Instructions that can run just before index k and leave reg for it."""
        out = list(self.jumps.get(k, ()))
        kind = self.op(k - 2)
        if k and kind != "j" and not (kind == "call" and reg in CALLER_SAVED):
            out.append(k - 1)
        return out

    def values(self, i, reg, depth=0):
        """The lui-built values reg can hold when index i runs."""
        found, seen, todo = set(), set(), self.before(i, reg)
        while todo and len(seen) < LIMIT:
            j = todo.pop()
            if j in seen or not 0 <= j < len(self.words):
                continue
            seen.add(j)
            w = self.words[j]
            op, rs, rt, rd = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31
            if op == 15 and rt == reg:
                found.add((w & 0xffff) << 16)
            elif op in (9, 13) and rt == reg:
                if depth < 3 and rs:
                    imm = w & 0xffff
                    found |= {v | imm if op == 13 else v + signed(imm) for v in self.values(j, rs, depth + 1)}
            elif not (op in WRITES_RT and rt == reg or op == 0 and rd == reg and w & 63 not in (8, 17, 19, 24, 25, 26, 27)):
                todo += self.before(j, reg)
        return found

    def target(self, i):
        """The addresses instruction i can address."""
        w = self.words[i]
        op, rs, imm = w >> 26, w >> 21 & 31, w & 0xffff
        if op not in {9, 13} | LOADS | STORES or rs in (0, 28, 29):
            return set()
        return {v | imm if op == 13 else v + signed(imm) for v in self.values(i, rs)}

    def readers(self, ranges):
        """[("word" | "ins", file offset, address)] of everything that reads inside one of ranges [(lo, hi)]."""
        inside = lambda a: any(lo <= a < hi for lo, hi in ranges)
        out = [("word", i * 4, w) for i, w in enumerate(self.words) if inside(w)]
        for i in range(len(self.words)):
            out += [("ins", i * 4, t) for t in self.target(i) if inside(t)]
        return out
