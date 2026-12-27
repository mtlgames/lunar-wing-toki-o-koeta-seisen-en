"""PS1 STR movie frames (bitstream version 3): read, decode, re-encode single luma blocks, write back.

    python -X utf8 tools/mdec.py info work/disc/tree/XA/STAFFEND.STR            frame count, sizes
    python -X utf8 tools/mdec.py png work/disc/tree/XA/STAFFEND.STR 400 out.png  decode one frame
    python -X utf8 tools/mdec.py selftest work/disc/tree/XA/STAFFEND.STR 400     parse and assemble: same bytes

After the version 2 codec of the sibling repo favorite-dear-junpaku-no-yogensha-en (tools/mdec.py, MIT).
- Sector as dumpsxiso extracts it, 2336 bytes: 8-byte subheader, 2048 user bytes, EDC/ECC (mkpsxiso makes those again).
  A video sector's user data = 0x20-byte chunk header + 2016 bytes of the frame.
- Chunk header: u32 0x80010160, u16 chunk no, u16 chunk count, u32 frame no, u32 frame size, u16 width, u16 height,
  then a copy of the frame header's 8 bytes, u32 0.
- Frame header: u16 MDEC code count / 2 rounded up to 32, u16 0x3800, u16 qscale, u16 version.
- Bitstream: u16 words, most significant bit first. Macroblocks column by column, blocks Cr, Cb, Y0..Y3. Version 3 block:
  DC as the difference from the last block of the same component (Cr, Cb, Y each have their own), in units of 4:
  a size code (MPEG-1 tables) and that many bits; then AC codes (MPEG-1 table B.14, "10" ends the block, escape
  000001 + 6-bit run + 10-bit level). A 10-bit end code and zero bits to a 32-bit boundary close the frame.
"""
import struct
import sys

import numpy as np

SECTOR, SUB, USER, CHUNK_HDR = 2336, 8, 2048, 0x20
CHUNK_DATA = USER - CHUNK_HDR
MAGIC = b"\x60\x01\x01\x80"

# code bits without the sign, run, level
_VLC = """11 0 1|011 1 1|0100 0 2|0101 2 1|00101 0 3|00111 3 1|00110 4 1|000110 1 2|000111 5 1|000101 6 1|
000100 7 1|0000110 0 4|0000100 2 2|0000111 8 1|0000101 9 1|00100110 0 5|00100001 0 6|00100101 1 3|00100100 3 2|
00100111 10 1|00100011 11 1|00100010 12 1|00100000 13 1|0000001010 0 7|0000001100 1 4|0000001011 2 3|
0000001111 4 2|0000001001 5 2|0000001110 14 1|0000001101 15 1|0000001000 16 1|000000011101 0 8|000000011000 0 9|
000000010011 0 10|000000010000 0 11|000000011011 1 5|000000010100 2 4|000000011100 3 3|000000010010 4 3|
000000011110 6 2|000000010101 7 2|000000010001 8 2|000000011111 17 1|000000011010 18 1|000000011001 19 1|
000000010111 20 1|000000010110 21 1|0000000011010 0 12|0000000011001 0 13|0000000011000 0 14|0000000010111 0 15|
0000000010110 1 6|0000000010101 1 7|0000000010100 2 5|0000000010011 3 4|0000000010010 5 3|0000000010001 9 2|
0000000010000 10 2|0000000011111 22 1|0000000011110 23 1|0000000011101 24 1|0000000011100 25 1|
0000000011011 26 1|00000000011111 0 16|00000000011110 0 17|00000000011101 0 18|00000000011100 0 19|
00000000011011 0 20|00000000011010 0 21|00000000011001 0 22|00000000011000 0 23|00000000010111 0 24|
00000000010110 0 25|00000000010101 0 26|00000000010100 0 27|00000000010011 0 28|00000000010010 0 29|
00000000010001 0 30|00000000010000 0 31|000000000011000 0 32|000000000010111 0 33|000000000010110 0 34|
000000000010101 0 35|000000000010100 0 36|000000000010011 0 37|000000000010010 0 38|000000000010001 0 39|
000000000010000 0 40|000000000011111 1 8|000000000011110 1 9|000000000011101 1 10|000000000011100 1 11|
000000000011011 1 12|000000000011010 1 13|000000000011001 1 14|0000000000010011 1 15|0000000000010010 1 16|
0000000000010001 1 17|0000000000010000 1 18|0000000000010100 6 3|0000000000011010 11 2|0000000000011001 12 2|
0000000000011000 13 2|0000000000010111 14 2|0000000000010110 15 2|0000000000010101 16 2|0000000000011111 27 1|
0000000000011110 28 1|0000000000011101 29 1|0000000000011100 30 1|0000000000011011 31 1"""
DEC, ENC = {}, {}
for _item in _VLC.replace("\n", "").split("|"):
    _code, _run, _level = _item.split()
    DEC[_code] = (int(_run), int(_level))
    ENC[(int(_run), int(_level))] = _code
EOB, ESC = "10", "000001"
CHROMA = ["00", "01", "10", "110", "1110", "11110", "111110", "1111110", "11111110"]
LUMA = ["100", "00", "01", "101", "110", "1110", "11110", "111110", "1111110"]
SIZES = [{code: size for size, code in enumerate(t)} for t in (CHROMA, LUMA)]

ZIGZAG = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7,
          14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46,
          53, 60, 61, 54, 47, 55, 62, 63]
QMAT = [8, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26,
        27, 29, 34, 37, 40, 22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38, 46,
        56, 69, 27, 29, 35, 38, 46, 56, 69, 83]   # MPEG-1 intra matrix, raster order
SCALE = np.array([QMAT[j] / 8 for j in ZIGZAG])   # by zigzag index
_n = np.arange(8)
DCT = np.sqrt(2 / 8) * np.cos((2 * _n[None, :] + 1) * _n[:, None] * np.pi / 16)
DCT[0] /= np.sqrt(2)   # orthonormal: F = DCT @ x @ DCT.T, F[0, 0] = 8 * mean


def frames(data):
    """{frame no: {"sectors": [sector index ..], "w", "h", "size"}}"""
    out = {}
    for i in range(len(data) // SECTOR):
        u = data[i * SECTOR + SUB:i * SECTOR + SUB + CHUNK_HDR]
        if u[:4] == MAGIC:
            no, count, frame, size, w, h = struct.unpack_from("<HHIIHH", u, 4)
            f = out.setdefault(frame, {"sectors": [None] * count, "w": w, "h": h, "size": size})
            f["sectors"][no] = i
    return out


def frame_data(data, f):
    return b"".join(data[i * SECTOR + SUB + CHUNK_HDR:i * SECTOR + SUB + USER] for i in f["sectors"])


def capacity(f):
    return len(f["sectors"]) * CHUNK_DATA


def put_frame(buf, f, raw):
    """Write frame bytes into the frame's own sectors of the bytearray `buf`."""
    assert len(raw) <= capacity(f), f"frame too big: {len(raw)} > {capacity(f)}"
    body = raw + bytes(capacity(f) - len(raw))
    for k, i in enumerate(f["sectors"]):
        o = i * SECTOR + SUB
        struct.pack_into("<I", buf, o + 0x0C, len(raw))
        buf[o + 0x14:o + 0x1C] = raw[:8]
        buf[o + CHUNK_HDR:o + USER] = body[k * CHUNK_DATA:(k + 1) * CHUNK_DATA]


def parse(raw, w, h):
    """Frame bytes -> (qscale, end code bits, [(dc, AC bits, [(zigzag index, level)])]), blocks in stream order."""
    _, magic, q, version = struct.unpack_from("<HHHH", raw)
    assert magic == 0x3800 and version == 3, (hex(magic), version)
    words = np.frombuffer(raw[8:len(raw) & ~1], dtype="<u2").astype(">u2")
    bits = "".join(map(str, np.unpackbits(np.frombuffer(words.tobytes(), dtype=np.uint8))))
    pos, blocks, last = 0, [], [0, 0, 0]
    for k in range(((w + 15) // 16) * ((h + 15) // 16) * 6):
        part = min(k % 6, 2)
        table = SIZES[part == 2]
        n = 2
        while bits[pos:pos + n] not in table:
            n += 1
            assert n < 9, f"bad DC size at bit {pos}"
        size = table[bits[pos:pos + n]]
        pos += n
        if size:
            v = int(bits[pos:pos + size], 2)
            last[part] += 4 * (v if bits[pos] == "1" else v - (1 << size) + 1)
            pos += size
        start, i, levels = pos, 0, []
        while not bits.startswith(EOB, pos):
            if bits.startswith(ESC, pos):
                run, level = int(bits[pos + 6:pos + 12], 2), int(bits[pos + 12:pos + 22], 2)
                level -= (level & 0x200) << 1
                pos += 22
            else:
                n = 2
                while bits[pos:pos + n] not in DEC:
                    n += 1
                    assert n < 17, f"bad AC code at bit {pos}"
                run, level = DEC[bits[pos:pos + n]]
                pos += n + 1
                if bits[pos - 1] == "1":
                    level = -level
            i += run + 1
            assert i < 64, f"run past the block at bit {pos}"
            levels.append((i, level))
        pos += 2
        blocks.append((last[part], bits[start:pos], levels))
    return q, bits[pos:pos + 10], blocks


def ac_bits(levels):
    out, last = [], 0
    for i, level in levels:
        run, last = i - last - 1, i
        code = ENC.get((run, abs(level)))
        out.append(code + ("1" if level < 0 else "0") if code else ESC + format(run, "06b") + format(level & 0x3FF, "010b"))
    return "".join(out) + EOB


def assemble(q, end, blocks):
    """The reverse of parse(): frame bytes with their header."""
    out, last = [], [0, 0, 0]
    for k, (dc, ac, _) in enumerate(blocks):
        part = min(k % 6, 2)
        step, last[part] = (dc - last[part]) // 4, dc
        size = abs(step).bit_length()
        out.append((LUMA if part == 2 else CHROMA)[size])
        if size:
            out.append(format(step if step > 0 else step + (1 << size) - 1, f"0{size}b"))
        out.append(ac)
    bits = "".join(out) + end
    bits += "0" * (-len(bits) % 32)
    words = np.packbits(np.frombuffer(bits.encode(), dtype=np.uint8) - 48).view(">u2").astype("<u2")
    codes = sum(len(levels) + 2 for _, _, levels in blocks)
    return struct.pack("<HHHH", ((codes + 1) // 2 + 31) & ~31, 0x3800, q, 3) + words.tobytes()


def order(w, h):
    """Macroblocks in stream order: [(mx, my)]."""
    return [(x, y) for x in range((w + 15) // 16) for y in range((h + 15) // 16)]


def decode(blocks, q, w, h):
    """Blocks -> planes Y, Cb, Cr centred on 0, whole macroblocks, chroma at half size."""
    c = np.zeros((len(blocks), 64))
    for k, (dc, _, levels) in enumerate(blocks):
        c[k, 0] = 2 * dc
        for i, level in levels:
            c[k, ZIGZAG[i]] = level * q * SCALE[i]
    px = DCT.T @ c.reshape(-1, 8, 8) @ DCT
    cols, rows = (w + 15) // 16, (h + 15) // 16
    Y, Cb, Cr = np.zeros((rows * 16, cols * 16)), np.zeros((rows * 8, cols * 8)), np.zeros((rows * 8, cols * 8))
    for k, (mx, my) in enumerate(order(w, h)):
        Cr[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8] = px[k * 6]
        Cb[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8] = px[k * 6 + 1]
        Y[my * 16:my * 16 + 16, mx * 16:mx * 16 + 16] = np.block([[px[k * 6 + 2], px[k * 6 + 3]], [px[k * 6 + 4], px[k * 6 + 5]]])
    return Y, Cb, Cr


def quantise(px, q, drop=0):
    """Centred 8x8 samples -> (dc, AC bits, levels), without the AC levels of size `drop` and below."""
    c = (DCT @ px @ DCT.T).reshape(64)
    dc = int(np.clip(round(c[0] / 8) * 4, -512, 508))
    levels = [(i, v) for i in range(1, 64)
              if abs(v := int(np.clip(round(c[ZIGZAG[i]] / (q * SCALE[i])), -511, 511))) > drop]
    return dc, ac_bits(levels), levels


def replace_luma(blocks, Y, changed, q, w, h, drop=0):
    """Blocks with the 8x8 luma blocks marked in changed[row, column] encoded again from Y; all others keep their bits."""
    out = list(blocks)
    for k, (mx, my) in enumerate(order(w, h)):
        for n in range(4):
            row, col = my * 2 + n // 2, mx * 2 + n % 2
            if changed[row, col]:
                out[k * 6 + 2 + n] = quantise(Y[row * 8:row * 8 + 8, col * 8:col * 8 + 8], q, drop)
    return out


def replace_chroma(blocks, Cb, Cr, changed, q, w, h, drop=0):
    """The same for colour: both 8x8 chroma blocks of the macroblocks marked in changed[row, column]."""
    out = list(blocks)
    for k, (mx, my) in enumerate(order(w, h)):
        if changed[my, mx]:
            for n, plane in enumerate((Cr, Cb)):
                out[k * 6 + n] = quantise(plane[my * 8:my * 8 + 8, mx * 8:mx * 8 + 8], q, drop)
    return out


def rgb(planes):
    Y, Cb, Cr = planes
    cb, cr = Cb.repeat(2, 0).repeat(2, 1), Cr.repeat(2, 0).repeat(2, 1)
    y = Y + 128
    return np.clip(np.round(np.stack([y + 1.402 * cr, y - 0.344136 * cb - 0.714136 * cr, y + 1.772 * cb], -1)), 0, 255).astype(np.uint8)


def main(argv):
    command, path = argv[0], argv[1]
    with open(path, "rb") as f:
        data = f.read()
    all_frames = frames(data)
    if command == "info":
        f = all_frames[1]
        print(f"{len(all_frames)} frames of {f['w']}x{f['h']}, largest {max(f['size'] for f in all_frames.values())} bytes")
        return 0
    f = all_frames[int(argv[2])]
    raw = frame_data(data, f)
    q, end, blocks = parse(raw, f["w"], f["h"])
    if command == "png":
        from PIL import Image
        Image.fromarray(rgb(decode(blocks, q, f["w"], f["h"]))).save(argv[3])
        return 0
    again = assemble(q, end, [(dc, ac_bits(levels), levels) for dc, _, levels in blocks])
    same = raw.startswith(again)
    print(f"{len(blocks)} blocks, end code {end}, {f['size']} -> {len(again)} bytes, {'same' if same else 'DIFFERENT'}")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
