"""Redraw the Japanese graphics text (docs/re/graphics.md G1-G10) in English, from gfx/text.tsv.

    python -X utf8 tools/gfx.py [--out build/gfx]     draw everything, write original|English sheets as PNG
    python -X utf8 tools/gfx.py --check               the same, then fail on a missing text, ink outside its box,
                                                      or a file whose size or TIM headers changed

edits() returns {disc path: bytes} for build.pack(). Everything is drawn into the original files with their own
palettes, from open-licence fonts in fonts/ (docs/fonts.md). The movies are
tools/staffroll.py (G11) and tools/opening.py (G12).
"""
import argparse
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import letters
import tim

TREE = ROOT / "work/disc/tree"
FONTS = ROOT / "fonts"
SANS, ROUND, SERIF = "LiberationSans-Bold.ttf", "LilitaOne-Regular.ttf", "Cinzel-wght.ttf"
problems = []


def texts():
    rows = [line.split("\t") for line in (ROOT / "gfx/text.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    assert all(len(r) == 3 for r in rows), "gfx/text.tsv: every row has 3 columns"
    return {r[0]: r[2].split("/") for r in rows}


class Tim:
    """A TIM inside a file's bytearray: read and write palette indexes in place."""

    def __init__(self, data, off, row=0):
        t = tim.parse(data, off)
        self.data, self.bpp, self.w, self.h, self.stride = data, t["bpp"], t["width"], t["height"], t["stride"]
        self.base = t["end"] - t["stride"] * t["height"]
        n = 1 << self.bpp
        flat = [v for r in t["clut"] for v in r][row * n:(row + 1) * n]
        self.clut = flat + [0] * (n - len(flat))
        self.colours = np.array([tim.rgb(c) for c in self.clut], float)

    def index(self):
        raw = np.frombuffer(self.data, np.uint8, self.stride * self.h, self.base).reshape(self.h, self.stride)
        if self.bpp == 8:
            return raw[:, :self.w].copy()
        out = np.empty((self.h, self.stride * 2), np.uint8)
        out[:, 0::2], out[:, 1::2] = raw & 15, raw >> 4
        return out[:, :self.w]

    def store(self, idx):
        if self.bpp == 4:
            idx = idx[:, 0::2] | idx[:, 1::2] << 4
        rows = idx.astype(np.uint8)
        for y in range(self.h):
            at = self.base + y * self.stride
            self.data[at:at + rows.shape[1]] = rows[y].tobytes()

    def nearest(self, rgb, usable):
        """Palette index nearest to each colour, from the usable indexes."""
        usable = np.array(sorted(usable))
        flat, back = np.unique(rgb.reshape(-1, 3).round().astype(np.int32), axis=0, return_inverse=True)
        weight = np.array([2, 4, 3])
        best = [usable[int((((self.colours[usable] - c) ** 2) * weight).sum(1).argmin())] for c in flat]
        return np.array(best, np.uint8)[back.reshape(-1)].reshape(rgb.shape[:2])

    def rgb(self, idx):
        return self.colours[idx]


def font(name, size):
    f = ImageFont.truetype(str(FONTS / name), size)
    if name == SERIF:
        f.set_variation_by_axes([600])
    return f


def ink(line, name, size, xscale=1.0, shear=0.0, track=0.0):
    """Coverage (0..1) of one line, cropped left and right, full font height. Drawn at 4x and shrunk."""
    f = font(name, size * 4)
    asc, desc = f.getmetrics()
    width = int(f.getlength(line) + track * 4 * len(line)) + 64
    im = Image.new("L", (width, asc + desc), 0)
    d, x = ImageDraw.Draw(im), 32.0
    if track:
        for ch in line:
            d.text((x, 0), ch, font=f, fill=255)
            x += f.getlength(ch) + track * 4
    else:
        d.text((x, 0), line, font=f, fill=255)
    if shear:
        im = im.transform((width + int(shear * im.height) + 8, im.height), Image.AFFINE,
                          (1, shear, -shear * im.height, 0, 1, 0), Image.BICUBIC)
    im = im.resize((max(1, round(im.width * xscale / 4)), im.height // 4), Image.BOX)
    a = np.asarray(im, float) / 255
    cols = np.nonzero(a.max(0) > 0.08)[0]
    return a[:, cols[0]:cols[-1] + 1]


def fit(line, width, name, size, xscale=1.0, smallest=0.72, what="", **kw):
    """ink() squeezed (never below smallest) until it is at most width wide."""
    a = ink(line, name, size, xscale, **kw)
    if a.shape[1] > width:
        a = ink(line, name, size, xscale * width / a.shape[1] * 0.995, **kw)
        if xscale * width / ink(line, name, size, xscale, **kw).shape[1] < smallest * xscale:
            problems.append(f"{what or line}: squeezed below {smallest}")
    return a[:, :width]


def place(shape, a, x, y):
    """Coverage a pasted at x, y into an empty layer of the given shape; clipped ink is a problem."""
    out = np.zeros(shape)
    y0, x0 = max(0, -y), max(0, -x)
    part = a[y0:shape[0] - y, x0:shape[1] - x]
    if a.sum() - part.sum() > 0.5:
        problems.append(f"ink outside the picture at {x},{y}")
    out[y + y0:y + y0 + part.shape[0], x + x0:x + x0 + part.shape[1]] = part
    return out


def grow(mask, n):
    im = Image.fromarray((mask * 255).astype(np.uint8))
    for _ in range(n):
        im = im.filter(ImageFilter.MaxFilter(3))
    return np.asarray(im) > 0


def blend(base, colour, cover):
    return base * (1 - cover[..., None]) + np.array(colour, float) * cover[..., None]


def visible_rows(a):
    rows = np.nonzero(a.max(1) > 0.1)[0]
    return rows[0], rows[-1] + 1


# --- narration screens (G1, G2) ------------------------------------------------------------------------------------

def heal(rgb, hole):
    """Fill the hole with the mean of its known neighbours, ring by ring."""
    rgb, hole = rgb.copy(), hole.copy()
    while hole.any():
        known = np.pad((~hole).astype(float), 1)
        total, count = np.zeros_like(rgb), np.zeros(hole.shape)
        padded = np.pad(rgb * (~hole)[..., None], ((1, 1), (1, 1), (0, 0)))
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                total += padded[dy:dy + hole.shape[0], dx:dx + hole.shape[1]]
                count += known[dy:dy + hole.shape[0], dx:dx + hole.shape[1]]
        ready = hole & (count > 0)
        rgb[ready] = total[ready] / count[ready][:, None]
        hole &= ~ready
    return rgb


def clean_backgrounds(pages, logo):
    """The pictures without their text. 128 and 129 share one picture, 130 and 131 the same one with the ship; the
    title screen has it too, clear of text outside its logo. The text sits elsewhere on each page, so a covered
    pixel comes from the first source that shows it, and heal() fills the few that none does."""
    y, x = np.mgrid[:480, :512]
    clear = ~(((y >= 90) & (y < 314) & (x >= 150) & (x < 334)) | ((y >= 100) & (y < 272) & (x >= 24) & (x < 494)) |
              ((y > 425) & (x < 190)))
    radius = np.hypot(1.25 * x - 128, y - 20)  # the planet's edge is at 269; its bright rim starts about 190
    rim = (radius > 190) & (radius < 268)
    void = (radius > 269) & (np.hypot((x - 396) / 62, (y - 352) / 81) > 1.06)
    sky = np.where(logo.max(2, keepdims=True) <= 9, 0, logo)
    outline = Image.new("1", (512, 480))  # roughly round the ship
    ImageDraw.Draw(outline).polygon([(203, 26), (234, 26), (242, 88), (262, 82), (324, 92), (330, 160), (442, 160), (442, 228),
                                     (342, 272), (364, 335), (332, 460), (182, 460), (162, 335), (90, 338), (90, 290),
                                     (158, 252), (170, 92), (200, 82)], fill=1)
    ship = np.asarray(outline)

    def blur(a):
        weights = np.exp(-(np.arange(-12, 13) / 5.0) ** 2 / 2)
        for axis in (0, 1):
            wide = np.pad(a, [(12, 12) if i == axis else (0, 0) for i in range(3)], mode="edge")
            a = sum(w * np.take(wide, range(i, i + a.shape[axis]), axis) for i, w in enumerate(weights)) / weights.sum()
        return a

    def merge(first, second, others, region):
        """Per pixel the candidate nearest to the blurred picture of what both pages agree on; none near: a hole."""
        agree = ((np.abs(first - second).max(2) <= 12) & region).astype(float)
        lettered = grow(first.min(2) >= 215, 4) & grow(second.min(2) >= 215, 4)
        # outline on outline, letter on letter: weak evidence, except for white on the planet's rim
        agree[lettered & (first.max(2) < 16)] *= 0.12
        bright = rim & (region if region is not True else ~ship)
        agree[lettered & bright & (first.max(2) < 40)] *= 0.02
        agree[lettered & (first.min(2) > 150) & ~bright] *= 0.06
        for _ in range(3):  # drop what the surroundings contradict, and look again
            total = blur(np.dstack([first * agree[..., None], agree]))
            guess = total[..., :3] / np.maximum(total[..., 3:], 1e-3)
            agree *= np.abs(first - guess).max(2) < 90
        best, far = first, np.abs(first - guess).sum(2)
        for picture, usable in [(second, True)] + others:
            d = np.where(usable, np.abs(picture - guess).sum(2), 1e9)
            best = np.where((d < far)[..., None], picture, best)
            far = np.minimum(far, d)
        doubt = lettered & (best.max(2) < 16) & (far > 45)
        hole = (far > 110) & lettered | (far > 260) | doubt
        return np.where(hole[..., None], 0.5 * guess + 0.5 * heal(best, hole), best)

    space = merge(pages[128], pages[129], [(sky, clear), (pages[130], ~ship), (pages[131], ~ship)], radius < 269)
    night = np.minimum(pages[128], pages[129])
    letters_there = grow(pages[128].min(2) >= 150, 2) & grow(pages[129].min(2) >= 150, 2)
    night[letters_there & (radius > 277)] = 0
    night[night.max(2) > 70 + np.clip(277 - radius, 0, 8) * 18] = 0  # both pages have a letter there; keep the glow
    space = np.where(void[..., None], night, space)
    space = np.where(clear[..., None], sky, space)
    flight = merge(pages[130], pages[131], [(space, ~ship)], True)
    flight = np.where(ship[..., None], flight, space)
    return {128: space, 129: space, 130: flight, 131: flight, 132: flight, 133: flight}


def narration(files, en, sheets, clean):
    path = "BIN/BGALL.TIM"
    data = files.setdefault(path, bytearray((TREE / path).read_bytes()))
    art = {n: Tim(data, n * tim.BG_SLOT) for n in range(128, 134)}
    before = {n: t.rgb(t.index()) for n, t in art.items()}
    for n, t in art.items():
        lines = en[f"nar.{min(n, 131)}"]
        step = 22 if len(lines) > 12 else 24
        top = (480 - step * len(lines)) // 2 - (6 if n < 131 else 0)
        cover = np.zeros((480, 512))
        for i, line in enumerate(lines):
            if not line:
                continue
            a = fit(line, 484, SANS, 17, 0.86, what=f"nar.{n}")
            cover = np.maximum(cover, place(cover.shape, a, (512 - a.shape[1]) // 2, top + i * step))
        edge = np.asarray(Image.fromarray((grow(cover > 0.3, 2) * 255).astype(np.uint8))
                          .filter(ImageFilter.GaussianBlur(0.7)), float) / 255
        rgb = blend(blend(clean[n], (0, 0, 0), edge), (255, 255, 255), cover)
        usable = [i for i, c in enumerate(t.clut) if c]
        idx = t.index()
        changed = np.abs(rgb - before[n]).max(2) > 0.5
        idx[changed] = t.nearest(rgb, usable)[changed]
        t.store(idx)
        sheets.append((f"nar_{n}", before[n], t.rgb(idx)))
    for n in (128, 129):  # single-file copies of the same two slots
        path = f"BIN/BG_{n}.TIM"
        size = (TREE / path).stat().st_size
        whole = bytearray((TREE / path).read_bytes())
        copy, slot = Tim(whole, 0), art[n]
        assert copy.clut == slot.clut
        copy.store(slot.index())
        assert len(whole) == size
        files[path] = whole


# --- title screen (G3, G4) -----------------------------------------------------------------------------------------

def title_overlay(rgb, back, en):
    """The title picture with the two small Japanese lines gone and the English subtitle in their place."""
    h, w, _ = rgb.shape
    y, x = np.mgrid[:h, :w]
    radius = np.sqrt(((x - 255) / 75) ** 2 + ((y - 200) / 97.5) ** 2)
    sub = (y >= 233) & (y < 275) & (x >= 158) & (x < 352)
    kana = (y >= 108) & (y < 141) & (x >= 316) & (x < 474)
    logo = (y >= 134) & (y < 243) & (x > 30) & (x < 480)
    known = ~(sub | kana | logo)
    # Inside the ring the picture is greyed: one linear colour map, learnt from the inside the letters leave free.
    # The ring itself is light added on top: per radius, the mean of what is left over dark background.
    out = rgb.copy()
    inside = radius < 0.9
    grey, *_ = np.linalg.lstsq(back[known & inside], rgb[known & inside] - 8, rcond=None)
    model = np.where(inside[..., None], back.dot(grey) + 8, back)
    bins = np.clip((radius * 60).astype(int), 0, 95)
    dark = known & (y > 201) & (back.max(2) < 30)
    light = np.array([rgb[dark & (np.abs(bins - b) <= 1)].mean(0) - 8 if 46 <= b < 84 else np.zeros(3) for b in range(96)])
    light = np.maximum(light - np.minimum(light[46], light[83]), 0)
    model = np.clip(model + (255 - model) / 255 * light[bins], 8, 255)
    # Only the letters and their glow give way, with soft edges, so the logo's own glow and the ring stay as they are.
    strange = np.abs(rgb - model).max(2)
    name = grow(kana & (strange > 40) & (rgb[..., 2] > 110) & ((y < 134) | (x < 330)), 2) & kana
    name |= kana & (y < 137) & (x > 335)
    for tail in (344, 390, 414, 452):  # strokes that reach down into the logo's glow
        name |= (np.abs(x - tail) <= 4) & (y >= 136) & (y < 140)
    top = np.where((x > 290) & (x < 328), 235, 231)  # the W's points hang lower
    line = np.clip(np.minimum.reduce([y - top, 276 - y, x - 158, 352 - x]) / 4.0, 0, 1) * (y >= 232)
    soft = np.asarray(Image.fromarray((name * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1)), float) / 255
    alpha = np.maximum(np.where(name, 1, soft * kana), line)[..., None]
    out = rgb * (1 - alpha) + model * alpha
    a = fit(en["title.sub"][0].upper(), 214, SERIF, 17, 0.84, what="title.sub", track=1.2)
    r0, r1 = visible_rows(a)
    cover = place((h, w), a, 260 - a.shape[1] // 2, 254 - (r0 + r1) // 2)
    im = Image.fromarray((grow(cover > 0.25, 1) * 255).astype(np.uint8))
    halo = np.asarray(im.filter(ImageFilter.GaussianBlur(4)), float) / 255
    glow = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)), float) / 255
    out = blend(out, (0, 60, 130), np.clip(halo * 1.5, 0, 0.85))
    out = blend(out, (20, 130, 235), np.clip(glow * 1.0, 0, 0.9))
    return blend(out, (255, 255, 255), cover)


def tiles(data, off, columns, count):
    """title.tim, se_logo.tim: 4bpp 16x16 tiles, each with its own 16 colours. Tile n is in texture page n >> 8, column
    by column; its colours are row n & 255 of colour block n >> 8. Yields (its box in the picture, colour offset,
    [offsets of 16 rows])."""
    size, _, _, cw, _ = struct.unpack_from("<IHHHH", data, off + 8)
    second = off + 8 + size
    w = struct.unpack_from("<IHHHH", data, second)[3]
    for n in range(count):
        page, r = n >> 8, n & 255
        tx, ty = page * 16 + r // 16, r % 16
        box = np.s_[n // columns * 16:n // columns * 16 + 16, n % columns * 16:n % columns * 16 + 16]
        yield box, off + 20 + (r * cw + page * 16) * 2, [second + 12 + ((ty * 16 + y) * w + tx * 4) * 2 for y in range(16)]


def read_tiles(data, off, columns=32, count=960):
    out = np.zeros((count // columns * 16, columns * 16, 3))
    for box, clut, rows in tiles(data, off, columns, count):
        pal = np.array([tim.rgb(v) for v in struct.unpack_from("<16H", data, clut)], float)
        raw = np.array([list(data[r:r + 8]) for r in rows])
        idx = np.empty((16, 16), int)
        idx[:, 0::2], idx[:, 1::2] = raw & 15, raw >> 4
        out[box] = pal[idx]
    return out


def write_tiles(data, off, before, after, columns=32, count=960):
    """Store the tiles that differ between the pictures before and after."""
    for box, clut, rows in tiles(data, off, columns, count):
        if np.abs(after[box] - before[box]).max() < 1:
            continue
        words, idx = quantise(after[box])
        struct.pack_into("<16H", data, clut, *words)
        for r, line in zip(rows, idx):
            data[r:r + 8] = (line[0::2] | line[1::2] << 4).astype(np.uint8).tobytes()


def quantise(tile):
    """16 colours for one 16x16 tile: median cut in Pillow, then BGR555 (never 0, which is transparent)."""
    im = Image.fromarray(tile.round().clip(0, 255).astype(np.uint8), "RGB").quantize(16, Image.MEDIANCUT, kmeans=3, dither=0)
    pal = (im.getpalette() + [0] * 48)[:48]
    five = [min(31, (v * 31 + 127) // 255) for v in pal]
    words = [five[i] | five[i + 1] << 5 | five[i + 2] << 10 for i in range(0, 48, 3)]
    return [v or 0x0421 for v in words], np.asarray(im)


def title(files, en, sheets, back):
    path = "DATA/PACKAGE/EVENT.PAC"
    data = files.setdefault(path, bytearray((TREE / path).read_bytes()))
    entries = {name: o for name, o, _ in tim.pac_entries(data)}
    off = entries["title.tim"]
    before = read_tiles(data, off)
    write_tiles(data, off, before, title_overlay(before, back, en))
    sheets.append(("title_event", before, read_tiles(data, off)))

    off, size = entries["se_logo.tim"], (20, 300)  # 320x240
    before = read_tiles(data, off, *size)
    after = before.copy()
    after[166:196, 104:216] = before[0, 0]
    name, rest = en["logo.takara"]
    parts = ink(name, SANS, 20), ink(rest, SANS, 12)
    x = 160 - (parts[0].shape[1] + 5 + parts[1].shape[1]) // 2
    cover = place(before.shape[:2], parts[0], x, 169) + place(before.shape[:2], parts[1], x + parts[0].shape[1] + 5, 176)
    write_tiles(data, off, before, blend(after, (255, 255, 255), cover), *size)
    sheets.append(("se_logo", before, read_tiles(data, off, *size)))

    path = "BIN/BG_134.TIM"
    data = files[path] = bytearray((TREE / path).read_bytes())
    t = Tim(data, 0)
    old = t.rgb(t.index())
    new = title_overlay(old, back, en)
    idx, changed = t.index(), np.abs(new - old).max(2) > 1
    idx[changed] = t.nearest(new, [i for i, c in enumerate(t.clut) if c])[changed]
    t.store(idx)
    sheets.append(("title_bg134", old, t.rgb(idx)))


# --- small pixel labels (G5-G7) ------------------------------------------------------------------------------------

def pixels(text, gap=1):
    """The project's five-dot alphabet, proportional: a 0/1 array 9 rows high (row 6 is the baseline)."""
    cols = []
    for ch in text:
        rows = bytes.fromhex(letters.ROWS[ord(ch) - 32]).ljust(9, b"\0")
        g = np.array([[r >> (4 - x) & 1 for x in range(5)] for r in rows])
        used = np.nonzero(g.max(0))[0]
        g = g[:, used[0]:used[-1] + 1] if len(used) else np.zeros((9, 2), int)
        cols += [g, np.zeros((9, gap), int)]
    return np.concatenate(cols[:-1], 1)


def label(idx, text, box, colour, shadow=None, centre=False):
    """Clear box (x, y, w, h) to index 0 and draw text in it, first pixel row at y."""
    x, y, w, h = box
    g = pixels(text)
    if g.shape[1] + (shadow is not None) > w or h < 9:
        problems.append(f"label {text!r}: {g.shape[1]} wide, box {w}")
    idx[y:y + h, x:x + w] = 0
    x += (w - g.shape[1]) // 2 if centre else 0
    for dy, dx in ((1, 1), (0, 1), (1, 0)) if shadow is not None else ():
        part = idx[y + dy:y + dy + 9, x + dx:x + dx + g.shape[1]]
        part[g > 0] = shadow
    idx[y:y + 9, x:x + g.shape[1]][g > 0] = colour


def common(files, en, sheets):
    path = "DATA/PACKAGE/COMMON.PAC"
    data = files.setdefault(path, bytearray((TREE / path).read_bytes()))
    at = {name: o for name, o, _ in tim.pac_entries(data)}

    t = Tim(data, at["common.tim"], 6)
    idx = t.index()
    old = t.rgb(idx)
    for i in range(7):  # 10 rows a name; the line at x 47 belongs to the window
        label(idx, en[f"common.{i}"][0], (1, 120 + 10 * i, 44, 10), 4, 1, centre=True)
    t.store(idx)
    sheets.append(("common", old, t.rgb(idx)))

    t = Tim(data, at["fm_parts.tim"], 1)
    idx = t.index()
    old = t.rgb(idx)
    for i in range(6):  # icon in columns 0-15
        label(idx, en[f"form.{i}"][0], (17, 43 + 11 * i, 48, 10), 13)
    label(idx, en["form.6"][0], (88, 43, 66, 10), 13)
    idx[147:167, 98:206] = 0
    a = fit(en["form.7"][0], 104, SANS, 14, 0.9, what="form.7", shear=0.25)
    cover = place(idx.shape, a, 100, 149)
    ramp = np.clip((cover * 15).round(), 0, 15).astype(np.uint8)  # palette 3 is a black to white ramp
    idx[ramp > 0] = ramp[ramp > 0]
    t.store(idx)
    sheets.append(("fm_parts", old, t.rgb(idx)))

    t = Tim(data, at["units.tim"], 3)
    idx = t.index()
    old = t.rgb(idx)
    idx[98, 17:77] = 0  # one kanji starts a row higher
    for i in range(3):
        label(idx, en[f"units.{i}"][0], (17, 99 + 13 * i, 60, 11), 13)
    t.store(idx)
    sheets.append(("units", old, t.rgb(idx)))


# --- mission cards (G8) --------------------------------------------------------------------------------------------

def cards(files, en, sheets):
    path = "DATA/PACKAGE/FIELD.PAC"
    data = files.setdefault(path, bytearray((TREE / path).read_bytes()))
    for name, off, _ in list(tim.pac_entries(data)):
        if not name.startswith("title"):
            continue
        t = Tim(data, off)
        old = t.rgb(t.index())
        first, *rest = en["card." + name[5:7]]
        cover = np.zeros((t.h, t.w))
        for i, line in enumerate([first] + rest):
            a = fit(line, 142, SANS, 14, 0.92, what=name, shear=0.22)
            x = 1 if i == 0 else 143 - a.shape[1] - (8 if i < len(rest) and a.shape[1] < 120 else 0)
            cover = np.maximum(cover, place(cover.shape, a, x, i * 16))
        t.store(np.clip((cover * 15.4).round(), 0, 15).astype(np.uint8))  # index 0 clear, 1-15 dark to white
        sheets.append((name, old, t.rgb(t.index())))


# --- menu buttons (G9, G10) ----------------------------------------------------------------------------------------

def button(t, idx, box, line, size, what):
    """Blank a button to its own flat colour and draw white letters with the original's drop shadow."""
    x, y, w, h = box
    part = idx[y:y + h, x:x + w]
    ground = np.bincount(part.reshape(-1)).argmax()
    part[:] = ground
    if not line:
        return
    a = fit(line, w - 6, ROUND, size, what=what)
    r0, r1 = visible_rows(ink("Hd", ROUND, size))
    cover = place((h, w), a, (w - a.shape[1]) // 2 - 1, (h - (r1 - r0)) // 2 - r0)
    shade = np.zeros_like(cover)
    shade[2:, 1:] = cover[:-2, :-1]
    rgb = blend(np.broadcast_to(t.colours[ground], (h, w, 3)), (24, 30, 26), shade)
    rgb = blend(rgb, (255, 255, 255), cover)
    drawn = np.maximum(cover, shade) > 0.06
    part[drawn] = t.nearest(rgb, [i for i, c in enumerate(t.clut) if c])[drawn]


def days(t, idx, line, keep):
    """目的地まで .. 日: one English line on top; the game draws the number below it."""
    ground = np.bincount(idx.reshape(-1)).argmax()
    slash = idx[30:62, 48:74].copy() if keep else None
    idx[:] = ground
    if keep:
        idx[30:62, 48:74] = slash
    a = fit(line, 132, SANS, 18, 0.9, what="days")
    cover = place(idx.shape, a, 4, 2)
    shade = np.zeros_like(cover)
    shade[1:, 1:] = cover[:-1, :-1]
    rgb = blend(np.broadcast_to(t.colours[ground], idx.shape + (3,)), (32, 98, 32), shade)
    rgb = blend(rgb, (197, 238, 189), cover)
    drawn = np.maximum(cover, shade) > 0.06
    idx[drawn] = t.nearest(rgb, [i for i, c in enumerate(t.clut) if c])[drawn]


def buttons(files, en, sheets):
    def each(path, jobs):
        data = files[path] = bytearray((TREE / path).read_bytes())
        found = [off for off, _ in tim.find(bytes(data))]
        for n, draw in jobs.items():
            t = Tim(data, found[n])
            idx = t.index()
            old = t.rgb(idx)
            draw(t, idx)
            t.store(idx)
            sheets.append((f"{Path(path).stem}_{n:02d}", old, t.rgb(idx)))

    def column(prefix, count, top):
        def draw(t, idx):
            for i in range(count):
                button(t, idx, (13, top + 28 * i, 142, 22), en[f"{prefix}.{i}"][0], 18, f"{prefix}.{i}")
        return draw

    def menu(t, idx):
        for i, y in enumerate((13, 53, 93)):
            button(t, idx, (15, y, 117, 30), en[f"menu.{i}"][0], 25, f"menu.{i}")

    def single(key):
        return lambda t, idx: button(t, idx, (0, 0, t.w, t.h), en[key][0], 18, key)

    def ship(key):
        def draw(t, idx):
            idx[:] = 0 if t.clut[2] else 2
            for line, size, y, x in zip(en[key], (13, 22), (3, 20), (6, None)):
                a = fit(line, 184, SANS, size, 0.95, what=key)
                cover = place(idx.shape, a, x if x is not None else 186 - a.shape[1], y)
                idx[grow(cover > 0.45, 1)] = 0
                idx[cover > 0.45] = 1
        return draw

    each("DATA/TIM/WORLD/W_PARTS.TIM", {
        0: menu, 4: column("place.4", 7, 13), 5: column("place.5", 7, 13), 6: column("place.6", 7, 13),
        7: column("place.7", 6, 13), 12: lambda t, idx: days(t, idx, en["days.w"][0], False)})
    each("DATA/TIM/SHIPBG/S_PARTS.TIM", {
        1: column("room.1", 7, 13), 2: column("room.2", 7, 13), 3: column("room.3", 3, 13),
        5: single("room.5"), 6: single("room.6"), 9: lambda t, idx: days(t, idx, en["days.s"][0], True),
        17: ship("ship.17"), 18: ship("ship.18")})


# --- all ------------------------------------------------------------------------------------------------------------

def draw():
    """({disc path: bytes}, [(name, original, English)])."""
    files, sheets, en = {}, [], texts()
    data = (TREE / "BIN/BGALL.TIM").read_bytes()
    pages = {n: Tim(data, n * tim.BG_SLOT) for n in (128, 129, 130, 131)}
    pac = (TREE / "DATA/PACKAGE/EVENT.PAC").read_bytes()
    logo = read_tiles(pac, {name: o for name, o, _ in tim.pac_entries(pac)}["title.tim"])
    clean = clean_backgrounds({n: t.rgb(t.index()) for n, t in pages.items()}, logo)
    narration(files, en, sheets, clean)
    title(files, en, sheets, clean[128])
    common(files, en, sheets)
    cards(files, en, sheets)
    buttons(files, en, sheets)
    return {p: bytes(d) for p, d in files.items()}, sheets


def edits():
    return draw()[0]


def headers(data):
    return [(off, t["bpp"], t["width"], t["height"], t["x"], t["y"]) for off, t in tim.find(data)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "build/gfx")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    files, sheets = draw()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, old, new in sheets:
        if np.array_equal(old, new):
            problems.append(f"{name}: nothing changed")
        h, w, _ = old.shape
        pair = np.full((h, w * 2 + 8, 3), (96, 0, 96), np.uint8)
        pair[:, :w], pair[:, w + 8:] = old, new
        Image.fromarray(pair).save(args.out / f"{name}.png")
    for path, data in files.items():
        old = (TREE / path).read_bytes()
        if len(old) != len(data):
            problems.append(f"{path}: size changed")
        if path != "DATA/PACKAGE/EVENT.PAC" and headers(old) != headers(data):
            problems.append(f"{path}: TIM headers changed")
    print(f"{len(sheets)} pictures in {len(files)} files, sheets in {args.out}")
    for p in dict.fromkeys(problems):
        print(" ", p)
    return 1 if args.check and problems else 0


if __name__ == "__main__":
    sys.exit(main())
