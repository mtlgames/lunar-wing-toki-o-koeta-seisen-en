"""PS1 TIM images: find, decode, and sweep the disc tree into contact sheets.

    python -X utf8 tools/tim.py sweep [--tree work/disc/tree] [--out work/sweep]

sweep writes one sheet set per source file plus index.tsv (source, name, offset, size, bpp).
PAC entries are decoded by name; every other file is scanned for TIM headers.
"""
import argparse
import glob
import hashlib
import os
import struct

from PIL import Image, ImageDraw

BG_SLOT = 0x3C800


def pac_entries(data):
    """(name, offset, size) for every entry of a .PAC archive."""
    count = struct.unpack_from('<I', data, 12)[0]
    for i in range(count):
        name, size, _sectors, start, _pad = struct.unpack_from('<16sIIII', data, 0x20 + i * 0x20)
        yield name.split(b'\0')[0].decode('ascii'), start * 0x800, size


def parse(data, off=0):
    """Parse the TIM at off. Returns a dict, or None when the header is not a plausible TIM."""
    if off + 20 > len(data) or data[off:off + 4] != b'\x10\0\0\0':
        return None
    flags = struct.unpack_from('<I', data, off + 4)[0]
    if flags not in (0, 1, 2, 3, 8, 9):
        return None
    mode, pos, clut = flags & 7, off + 8, None
    if flags & 8:
        size, _x, _y, w, h = struct.unpack_from('<IHHHH', data, pos)
        if not w or not h or w > 1024 or h > 512 or size != 12 + w * h * 2:
            return None
        clut = [struct.unpack_from('<%dH' % w, data, pos + 12 + row * w * 2) for row in range(h)]
        pos += size
    if pos + 12 > len(data):
        return None
    size, x, y, w, h = struct.unpack_from('<IHHHH', data, pos)
    if not w or not h or w > 1024 or h > 512 or size != 12 + w * h * 2 or pos + size > len(data):
        return None
    bpp = (4, 8, 16, 24)[mode]
    return {'bpp': bpp, 'x': x, 'y': y, 'width': w * 16 // bpp, 'height': h, 'stride': w * 2,
            'clut': clut, 'pixels': data[pos + 12:pos + size], 'end': pos + size}


def rgb(c):
    return ((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31)


def to_image(tim, palette=0):
    """RGB image of a parsed TIM, drawn with one CLUT row."""
    w, h, bpp, pix, stride = tim['width'], tim['height'], tim['bpp'], tim['pixels'], tim['stride']
    out = bytearray()
    colours = None
    if bpp <= 8:
        table = [v for row in tim['clut'] for v in row] if tim['clut'] else []
        n = 1 << bpp
        table = table[palette * n:(palette + 1) * n] or [i * 0x7fff // (n - 1) for i in range(n)]
        colours = [bytes(rgb(c)) for c in table] + [b'\0\0\0'] * (n - len(table))
    for row in range(h):
        line = pix[row * stride:(row + 1) * stride]
        if bpp == 4:
            for i in range(w):
                out += colours[line[i // 2] >> (4 * (i & 1)) & 15]
        elif bpp == 8:
            for i in range(w):
                out += colours[line[i]]
        elif bpp == 16:
            for i in range(w):
                out += bytes(rgb(line[i * 2] | line[i * 2 + 1] << 8))
        else:
            out += line[:w * 3].ljust(w * 3, b'\0')
    return Image.frombytes('RGB', (w, h), bytes(out))


def find(data):
    """(offset, tim) for every TIM header on a 4-byte boundary, skipping over each match."""
    off = 0
    while True:
        off = data.find(b'\x10\0\0\0', off)
        if off < 0:
            return
        tim = parse(data, off) if off % 4 == 0 else None
        if tim:
            yield off, tim
            off = tim['end']
        else:
            off += 1


def sheets(items, out, stem, width=1280, height=1600):
    """Pack labelled images into pages at 1:1."""
    page, x, y, row_h, n, pages = None, 0, 0, 0, 0, []

    def flush():
        nonlocal page, n
        if page is not None:
            path = os.path.join(out, f'{stem}_{n:02d}.png')
            page.crop((0, 0, width, min(height, y + row_h))).save(path)
            pages.append(path)
            page, n = None, n + 1

    for label, im in items:
        if im.width > width or im.height + 12 > height:
            im = im.crop((0, 0, min(im.width, width), min(im.height, height - 12)))
        cw, ch = max(im.width, len(label) * 6) + 6, im.height + 14
        if page is not None and x + cw > width:
            x, y, row_h = 0, y + row_h, 0
        if page is not None and y + ch > height:
            flush()
        if page is None:
            page, x, y, row_h = Image.new('RGB', (width, height), (96, 0, 96)), 0, 0, 0
        ImageDraw.Draw(page).text((x, y), label, fill=(255, 255, 0))
        page.paste(im, (x, y + 12))
        x, row_h = x + cw, max(row_h, ch)
    flush()
    return pages


def sweep(tree, out):
    os.makedirs(out, exist_ok=True)
    index, seen = ['source\tname\toffset\tsize\tbpp\tsheet_stem'], {}
    for path in sorted(glob.glob(os.path.join(tree, '**', '*'), recursive=True)):
        if not os.path.isfile(path) or path.upper().endswith(('.XA', '.STR', '.VB', '.VH', '.SEQ')):
            continue
        rel = os.path.relpath(path, tree).replace(os.sep, '/')
        data = open(path, 'rb').read()
        if rel.upper().endswith('.PAC'):
            found = [(name, off, parse(data, off)) for name, off, _ in pac_entries(data) if name.endswith('.tim')]
        elif rel.upper().endswith('BGALL.TIM'):
            # fixed slots; each slot's tail holds stale bytes that look like another TIM
            found = [(str(i), off, parse(data, off)) for i, off in enumerate(range(0, len(data), BG_SLOT))]
        else:
            found = [(str(i), off, tim) for i, (off, tim) in enumerate(find(data))]
        stem = rel.replace('/', '_').replace('.', '_')
        items = []
        for name, off, tim in found:
            if tim is None:
                index.append(f'{rel}\t{name}\t0x{off:x}\t-\t-\tnot a TIM')
                continue
            key = hashlib.sha1(tim['pixels']).hexdigest()
            index.append(f'{rel}\t{name}\t0x{off:x}\t{tim["width"]}x{tim["height"]}\t{tim["bpp"]}\t{seen.get(key, stem)}')
            if key not in seen:
                seen[key] = stem
                items.append((f'{name}@{off:x}', to_image(tim)))
        if items:
            print(rel, len(found), 'images,', len(items), 'new,', len(sheets(items, out, stem)), 'sheets')
    open(os.path.join(out, 'index.tsv'), 'w', encoding='utf-8').write('\n'.join(index) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['sweep'])
    ap.add_argument('--tree', default='work/disc/tree')
    ap.add_argument('--out', default='work/sweep')
    args = ap.parse_args()
    sweep(args.tree, args.out)
