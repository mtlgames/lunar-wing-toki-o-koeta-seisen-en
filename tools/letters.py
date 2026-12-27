"""Original five-dot Latin alphabet. One hex byte per row, MSB of five on the left."""
import struct
import subprocess

import textmap

ROWS = """
00000000000000 04040404040004 0a0a0a00000000 0a0a1f0a1f0a0a
040f140e051e04 19190204081313 0c12140c15120d 04040400000000
02040808080402 08040202020408 0004150e150400 0004041f040400
0000000000040408 0000001f000000 00000000000004 01010204081010
0e11131519110e 040c040404040e 0e11010204081f 1e01010e01011e
02060a121f0202 1f10101e01011e 0608101e11110e 1f010204080808
0e11110e11110e 0e11110f01020c 00000400000400 0000040000040408
01020408040201 00001f001f0000 10080402040810 0e110102040004
0e11171517100e 0e11111f111111 1e11111e11111e 0f10101010100f
1e11111111111e 1f10101e10101f 1f10101e101010 0f10101711110f
1111111f111111 0e04040404040e 0702020202120c 11121418141211
1010101010101f 111b1515111111 11191515131111 0e11111111110e
1e11111e101010 0e11111115120d 1e11111e141211 0f10100e01011e
1f040404040404 1111111111110e 111111110a0a04 1111111515150a
11110a040a1111 11110a04040404 1f01020408101f 0e08080808080e
10100804020101 0e02020202020e 040a1100000000 0000000000001f
08040000000000 00000e010f110f 10101e1111111e 00000f1010100f
01010f1111110f 00000e111f100e 0304040e040404 00000f1111110f010e
10101e11111111 04000c0404040e 02000602020202120c 10101214181412
0c04040404040e 00001a15151515 00001e11111111 00000e1111110e
00001e1111111e1010 00000f1111110f0101 00001619101010 00000f100e011e
08081e08080906 0000111111110f 00001111110a04 0000111115150a
0000110a040a11 0000111111110f010e 00001f0204081f 03040408040403
04040404040404 18040402040418 00000915020000
""".split()


def broad(row):
    """Add weight on the right of a stroke, leaving at least one pixel of counter."""
    ink = row << 3
    return ink | ((ink >> 1) & ~(ink << 1))


# Two narrow letters in one cell (fitter.SHARED), drawn in ASCII slots English never uses (tests/test_english.py).
# 16-byte unit and item names longer than 16 letters use them.
SLOTS = dict(zip("@^_`{|", ("ll", "li", "il", "ni", "l ", "ri")))
LIGATURES = {
    "ll": "0a0a0a0a0a0a0a",
    "li": "0a080a0a0a0a0a",
    "il": "0a020a0a0a0a0a",
    "ni": "01001915151515",
    "l ": "10101010101010",
    "ri": "02001a12121212",
}


def font(small):
    assert len(ROWS) == 95
    data = bytearray()
    rows_by_slot = list(ROWS)
    for slot, pair in SLOTS.items():
        rows_by_slot[ord(slot) - 32] = LIGATURES[pair]
    for glyph in rows_by_slot:
        rows = bytes.fromhex(glyph).ljust(9, b"\0")
        assert max(rows) < 32 and len(rows) == 9
        if small:
            out = bytes(int(f"{x:05b}"[::-1], 2) for x in rows)
        else:
            out = bytes(broad(rows[i]) for i in (0, 0, 1, 2, 2, 3, 3, 4, 5, 5, 6, 6, 7, 8))
        data.extend((b"\0" + out).ljust(16, b"\0"))
    return data


# Strings that no longer fit their place in a program live here, after the code and fonts (docs/re/markers.md).
STRINGS = 0x8001d000
STRINGS_END = 0x8001e800


def install(files, strings=b""):
    """Add the pair hooks and fonts to the programs in files. strings: moved text, loaded at STRINGS."""
    assert len(strings) <= STRINGS_END - STRINGS
    root = textmap.ROOT
    subprocess.run([root / "tools/armips/armips.exe", "tools/asm/pairs.asm", "-erroronwarning"],
                   cwd=root, check=True)
    code = (root / "work/disc/pairs.bin").read_bytes()
    assert len(code) <= 0x200
    # SLPM zeroes BSS up to 8001ba60. The next program starts at 80020000.
    path = textmap.program_path("SLPM")
    data = bytearray((textmap.TREE / path).read_bytes())
    assert len(data) == 0x9000
    data.extend(bytes((STRINGS_END if strings else STRINGS) - 0x80019800))
    struct.pack_into("<I", data, 0x1c, len(data) - 0x800)
    for addr, blob in [(0x1c000, code), (0x1c200, font(False)), (0x1c800, font(True)),
                       (STRINGS & 0xfffff, strings)]:
        off = addr - 0x10800
        data[off:off+len(blob)] = blob
    files[path] = data

    def hook(prog, pc, before, after):
        buf = files[textmap.program_path(prog)]
        off = pc - 0x1f800
        assert struct.unpack_from("<I", buf, off)[0] == before
        struct.pack_into("<I", buf, off, after)

    def jal(pc):
        return 0x0c000000 + pc // 4

    hook("VISUAL", 0x29a98, jal(0x2a044), jal(0x1c000))
    # The first two passes duplicate one pixel to each side. That fills
    # the counters on m, W, # and %. Keep only the final unshifted pass.
    hook("VISUAL", 0x263c8, 0x00003021, 0x08000000 + 0x264c0 // 4)
    for pc in (0x230c4, 0x232f4):
        hook("MCARD", pc, jal(0x28854), jal(0x1c020))
    # MCARD's second renderer emboldens: it draws the letter again one pixel to the right, which fills m, M and W.
    # Skip that pass, and pull the shadow's shifted passes from two pixels to one, as its other renderer has them.
    hook("MCARD", 0x23430, 0x02a09021, 0x08000000 + 0x2348c // 4)
    for pc in (0x23348, 0x23404):
        hook("MCARD", pc, 0x00108082, 0x00108042)
    for pc in (0x460b8, 0x464fc):  # draw and measure must both accept 81..fe
        hook("BATTLE", pc, 0x2c42001f, 0x2c42007e)
    hook("BATTLE", 0x45a74, jal(0x4572c), jal(0x1c040))
