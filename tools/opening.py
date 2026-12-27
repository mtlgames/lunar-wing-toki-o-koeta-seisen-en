"""Put the English title into the opening movie XA/LUNA_OP.STR (docs/re/graphics.md G12).

    python -X utf8 tools/opening.py [--check] [--frames 71 120 188]    build/gfx/opening.str and opening.png: original |
                                                                       English for the named frames

The logo shows two Japanese lines: the reading of LUNAR WING above it (removed, D9) and the subtitle below it (gfx/text.tsv,
title.sub). Frames of the title, 1-based:
- 71-78    bubbles and stars pass in front of the logo, which is fading in
- 79-184   the logo stands still; it reaches full brightness at 109
- 185-191  it flies at the viewer: every layer grows, with light trails; the subtitle is out of the picture from 189 on,
           of the upper line only the trail is left in 191
The ground is black, so a cleaned frame needs only black, the ring's arc under the subtitle and the ring's outer glow.
Only the blocks that change are encoded again; every other bit of the movie, and its sound, stays the original.
"""
import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx
import mdec

DISC_PATH = "XA/LUNA_OP.STR"
MOVIE = ROOT / "work/disc/tree" / DISC_PATH
OUT = ROOT / "build/gfx"
W, H = 320, 240
FIRST, STILL, FULL, FLY, LAST = 71, 79, 109, 185, 191
HELD = range(124, 184, 5)  # full brightness: their mean is the still picture
BLACK = np.array([0.0, 1.5, 0.0])
RING = {0: (160.0, 121.8, 47.8), 185: (157.3, 123.6, 51.6), 186: (152.0, 127.4, 60.5), 187: (147.9, 130.3, 67.2),
        188: (143.7, 133.2, 74.3), 189: (134.0, 139.9, 89.0), 190: (126.9, 144.9, 98.8), 191: (119.6, 150.4, 109.2)}
# Subtitle: scale, centre, outline of the old letters with their glow and trails (0 = the still picture)
SUB = {0: (1.0, 158.5, 150.5, [(97, 142), (218, 142), (218, 163), (97, 163)]),
       185: (1.11, 154.5, 156.0, [(87, 148), (221, 148), (221, 170), (87, 170)]),
       186: (1.374, 145.0, 172.5, [(63, 163), (225, 163), (225, 189), (63, 189)]),
       187: (1.82, 131.0, 197.7, [(24, 182), (178, 182), (186, 186), (206, 186), (212, 182), (234, 182), (234, 219), (24, 219)]),
       188: (2.145, 121.0, 216.0, [(0, 192), (104, 192), (112, 198), (170, 199), (240, 199), (240, 239), (0, 239)])}
# Upper line: the box that holds it; the last rows touch the logo's glow in the still picture and in 185
KANA = {0: (197, 84, 299, 101), 185: (196, 84, 311, 102), 186: (198, 84, 320, 102), 187: (200, 80, 320, 107),
        188: (198, 78, 320, 108), 189: (196, 70, 320, 124), 190: (196, 56, 320, 142), 191: (218, 72, 320, 200)}
MARK = {186: (91, 101), 187: (91, 107), 188: (91, 108), 189: (99, 121)}  # rows where it crosses the ring
VANISH = (160, 118)  # the trails run towards this point


def picture(raw):
    q, _, blocks = mdec.parse(raw, W, H)
    return mdec.rgb(mdec.decode(blocks, q, W, H)).astype(float)


def screen(under, light):
    """Light added on top of a picture."""
    return 255 - (255 - under) * (255 - light) / 255


def polar(n):
    cx, cy, r = RING[n]
    y, x = np.mgrid[:H, :W]
    return np.hypot(x - cx, y - cy) / r, np.degrees(np.arctan2(y - cy, x - cx))


def ring(n, rgb, low, high):
    """The ring as rgb shows it between two angles (0 = right, 90 = down), drawn all the way round."""
    rho, angle = polar(n)
    window = (angle > low) & (angle < high)
    steps = np.arange(0.78, 1.3, 0.02)
    mean = [np.median(rgb[window & (np.abs(rho - s) < 0.02)], 0) for s in steps]
    # the old subtitle's glow reaches the ring from inside: the ring's own glow ends at 0.8
    mean = [BLACK + (m - BLACK) * np.clip((s - 0.8) / 0.06, 0, 1) for m, s in zip(mean, steps)]
    return np.stack([np.interp(rho, steps, [m[c] for m in mean], left=BLACK[c], right=BLACK[c]) for c in range(3)], -1)


def soften(mask, radius):
    im = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    return (np.asarray(im, float) / 255)[..., None]


def outline(points):
    im = Image.new("1", (W, H))
    ImageDraw.Draw(im).polygon(points, fill=1)
    return np.asarray(im)


def without_strokes(rgb, high, wide):
    """The picture without bright marks smaller than the window (a morphological opening)."""
    pads = (high // 2, high // 2), (wide // 2, wide // 2), (0, 0)
    for pick in (np.min, np.max):
        big = np.pad(rgb, pads, mode="edge")
        rgb = pick([big[i:i + H, j:j + W] for i in range(high) for j in range(wide)], 0)
    return rgb


def without_kana(n, rgb):
    x0, y0, x1, y1 = KANA[n]
    y, x = np.mgrid[:H, :W]
    rho, _ = polar(n)
    box = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
    glow = ring(n, rgb, -64, -48)
    if n in (0, 185):  # thin strokes over the top of the logo's glow
        glow = np.where((y >= y1 - 5)[..., None], np.maximum(glow, without_strokes(rgb, 1, 11)), glow)
    if n == 190:  # the first letter's foot stands in the blue light of the logo, which fades in from here downwards
        foot = (x >= 222) & (y >= y1) & (y < 153)
        light = BLACK + (rgb[153][None] - BLACK) * ((y - y1 + 1) / (154 - y1))[..., None]
        rgb = np.where((foot & (rho > 1.0))[..., None], np.maximum(light, glow), rgb)
    share = box.astype(float)
    if n == 191:  # its trail runs into the logo's light, which fades in downwards
        share = share * np.clip((y1 - y) / 45, 0, 1)
    share = share * np.clip((np.abs(rho - 0.93) - 0.085) / 0.02, 0, 1)  # the ring's body lies in front
    out = rgb + share[..., None] * (glow - rgb)
    if n in MARK:  # where the first letter touches the ring: the ring from just above
        top, bottom = MARK[n]
        _, cy, r = RING[n]
        up = -np.degrees(np.arcsin(min(1, (cy - top) / (r * 0.95))))
        part = (x > RING[n][0]) & (y >= top) & (y < bottom) & (rho > 0.8) & (rho < 1.15)
        out = out + soften(part, 0.8) * (ring(n, rgb, up - 11, up - 2) - out)
    return out


def without_sub(n, rgb, still):
    """still: the cleaned still picture, None while making it."""
    _, _, _, points = SUB[n]
    if still is None:
        fill = ring(0, rgb, 62, 118)
    else:  # the same arc from the still picture, grown
        (cx, cy, r), (sx, sy, sr) = RING[n], RING[0]
        k = sr / r
        fill = np.stack([np.asarray(Image.fromarray(still[..., c].astype(np.float32)).transform(
            (W, H), Image.AFFINE, (k, 0, sx - cx * k, 0, k, sy - cy * k), Image.BILINEAR)) for c in range(3)], -1)
        _, angle = polar(n)
        rho = polar(n)[0]
        near = (rho > 0.8) & (rho < 1.2) & (angle > 26) & (angle < 154)
        fill = np.where(near[..., None], fill, BLACK)
    hole = outline(points)
    # what sticks out at the top is grey, the logo beside it blue-green or white
    y, _ = np.mgrid[:H, :W]
    top = points[0][1]
    grey = (rgb.max(2) - rgb.min(2) < 0.3 * rgb.max(2)) & (rgb.max(2) < 215) & (rgb.max(2) > 12)
    hole = hole | grey & (y >= top - (8 if n else 3)) & (y < top + 12)
    share = soften(hole, 0.8)
    return rgb + share * (fill - rgb)


def subtitle(n):
    """The English line as light (0-255) on black, with the original's soft white glow and, in flight, its trails."""
    scale, cx, cy, _ = SUB[n]
    a = gfx.ink(gfx.texts()["title.sub"][0].upper(), gfx.SERIF, 13.5 * scale, 0.92, track=0.7 * scale)
    r0, r1 = gfx.visible_rows(a)
    a = a[r0:r1]
    wide = np.zeros((H * 3, W * 3))  # it grows past the edges of the picture
    y, x = H + round(cy) - a.shape[0] // 2, W + round(cx) - a.shape[1] // 2
    wide[y:y + a.shape[0], x:x + a.shape[1]] = a
    im = Image.fromarray((wide.clip(0, 1) * 255).astype(np.uint8))
    glow = np.asarray(im.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2.2 * scale)), float) / 255
    cover = np.maximum(wide, glow * 0.45)
    if scale > 1:
        length = 0.045 * (scale - 1)
        for i in range(1, 13):
            k = 1 / (1 - length * i / 12)
            vx, vy = VANISH[0] + W, VANISH[1] + H
            far = im.transform(im.size, Image.AFFINE, (k, 0, vx - vx * k, 0, k, vy - vy * k), Image.BILINEAR)
            cover = np.maximum(cover, np.asarray(far, float) / 255 * 0.6 * (1 - i / 13))
    return cover[H:H * 2, W:W * 2, None] * np.array([252.0, 255.0, 250.0])


def tone(shown, still):
    """How a frame of the fade shows each brightness of the still picture: one curve per colour, from the logo."""
    logo = np.s_[101:141, 24:300]
    knots = np.array([0, 8, 24, 48, 80, 112, 144, 176, 208, 232, 250])
    curves = []
    for c in range(3):
        a, b = still[logo][..., c].ravel(), shown[logo][..., c].ravel()
        at = [(k, np.median(b[np.abs(a - k) <= 8])) for k in knots if (np.abs(a - k) <= 8).sum() >= 12]
        curves.append(tuple(zip(*at)))
    return lambda rgb: np.stack([np.interp(rgb[..., c], *curves[c]) for c in range(3)], -1)


def stills(data, frames):
    """(the still title picture, the same in English, the tone curve of the first frame without stars)"""
    old = np.mean([picture(mdec.frame_data(data, frames[n])) for n in HELD], 0)
    clean = without_sub(0, without_kana(0, old), None)
    return old, clean, screen(clean, subtitle(0)), picture(mdec.frame_data(data, frames[STILL]))


def redraw(n, rgb, still):
    old, clean, new, dim = still
    if n >= FLY:
        out = without_kana(n, rgb)
        return screen(without_sub(n, out, clean), subtitle(n)) if n in SUB else out
    changed = np.abs(new - old).max(2) > 3
    if n >= STILL:
        shown = tone(rgb, old)
        share = soften(gfx.grow(changed, 1), 0.7)
        return rgb + share * (shown(new) - rgb)
    shown = tone(dim, old)  # bubbles and stars are light in front: what they leave visible of the logo changes
    a, b = (shown(p) * (1 - 0.0162 * (STILL - n) / 0.514) for p in (old, new))
    seen = np.clip((255 - rgb) / (255 - a), 0, 1).min(2, keepdims=True)
    out = rgb + seen * (b - a)
    if n == 72:  # here the glow is added to the subtitle and its letters are burnt out to white: fill them
        lines = shown(old) - shown(clean)
        rows = np.zeros((H, W), bool)
        rows[142:159, 97:164] = True
        disc = (rgb.min(2) > 240) & (lines.max(2) < 45)
        ink = rows & ~disc & gfx.grow(lines.max(2) > 70, 1)
        out = np.where((rows & ~disc)[..., None], rgb - 0.6 * lines, rgb)
        near = np.s_[136:164, 90:172]
        out[near] = gfx.heal(out[near], ink[near])
        out = out + 0.6 * (shown(new) - shown(clean))
    # the upper line's strokes are thin and what lies behind them is smooth
    x0, y0, x1, y1 = KANA[0]
    part = np.s_[y0:y1, x0:x1]
    line = gfx.grow(np.abs(clean - old).max(2) > 3, 1)[part][..., None]
    out[part] = np.where(line, without_strokes(rgb, 5, 5)[part], out[part])
    return out


def ycc(rgb):
    y = rgb @ np.array([0.299, 0.587, 0.114])
    return y, (rgb[..., 2] - y) / 1.772, (rgb[..., 0] - y) / 1.402


def encode(job):
    """(frame number, its bytes, the stills) -> (number, new bytes, preview, finest detail dropped)."""
    n, raw, still = job
    q, end, blocks = mdec.parse(raw, W, H)
    planes = mdec.decode(blocks, q, W, H)
    rgb = mdec.rgb(planes).astype(float)
    dy, dcb, dcr = ycc(redraw(n, rgb, still).clip(0, 255) - rgb)
    dcb, dcr = (d.reshape(H // 2, 2, W // 2, 2).mean((1, 3)) for d in (dcb, dcr))
    luma = np.abs(dy).reshape(H // 8, 8, W // 8, 8).max((1, 3)) >= 1.5
    chroma = np.maximum(np.abs(dcb), np.abs(dcr)).reshape(H // 16, 8, W // 16, 8).max((1, 3)) >= 1.5
    Y, Cb, Cr = (np.clip(p + d, -128, 127) for p, d in zip(planes, (dy, dcb, dcr)))
    for drop in range(8):  # the finest detail goes first when a frame is too big for its sectors
        made = mdec.replace_chroma(mdec.replace_luma(blocks, Y, luma, q, W, H, drop), Cb, Cr, chroma, q, W, H, drop)
        new = mdec.assemble(q, end, made)
        if len(new) <= len(raw):
            return n, new, np.concatenate([rgb, mdec.rgb(mdec.decode(made, q, W, H))], 1).astype(np.uint8), drop
    raise ValueError(f"frame {n}: {len(new)} bytes do not fit")


def build(only=None):
    """(movie bytes, {frame: original | English}, {frame: detail dropped})"""
    data = bytearray(MOVIE.read_bytes())
    frames = mdec.frames(data)
    still = stills(data, frames)
    jobs = [(n, mdec.frame_data(data, frames[n]), still) for n in only or range(FIRST, LAST + 1)]
    pictures, drops = {}, {}
    with ProcessPoolExecutor(6) as pool:
        for n, raw, pair, drop in pool.map(encode, jobs):
            mdec.put_frame(data, frames[n], raw)
            pictures[n], drops[n] = pair, drop
    return bytes(data), pictures, drops


def likeness(rgb, line):
    """How strongly a picture shows a line of text: its edges against those of the line alone (1 = as in the still)."""
    a, b = (np.diff(p.max(2), axis=1) for p in (rgb, line))
    at = np.abs(b) > 25
    return float((a[at] * b[at]).sum() / (b[at] ** 2).sum())


def faults(old, new):
    """What is wrong with the finished movie, read back from its bytes."""
    out, frames = [], mdec.frames(new)
    a, b = (np.frombuffer(d, np.uint8).reshape(-1, mdec.SECTOR) for d in (old, new))
    title = {s for n in range(FIRST, LAST + 1) for s in frames[n]["sectors"]}
    stray = [int(s) for s in np.nonzero((a != b).any(1))[0] if int(s) not in title]
    if stray:
        out.append(f"{len(stray)} sectors changed outside the title")
    # the game's decoder gets no longer code list than the movie already holds
    size = [max(int.from_bytes(mdec.frame_data(d, f)[:2], "little") for f in mdec.frames(d).values()) for d in (old, new)]
    if size[1] > size[0]:
        out.append(f"a frame has a longer code list ({size[1]}) than any original one ({size[0]})")
    was, clean, _, _ = stills(old, mdec.frames(old))
    upper, lower = was.copy(), was.copy()
    upper[102:], lower[:142] = clean[102:], clean[:142]
    upper, lower = upper - clean, lower - clean
    english = subtitle(0)
    numbers = range(STILL, 191)
    with ProcessPoolExecutor(6) as pool:
        seen = [dict(zip(numbers, pool.map(picture, [mdec.frame_data(d, frames[n]) for n in numbers], chunksize=8)))
                for d in (old, new)]
    for n in range(STILL, FLY):  # still picture: each line is measured against its original
        before, after = seen[0][n], seen[1][n]
        for name, line in (("upper line", upper), ("subtitle", lower)):
            had, has = likeness(before, line), likeness(after - screen(clean, english) * had if line is lower else after, line)
            if had < 0.35 or abs(has) > 0.12:
                out.append(f"frame {n}: Japanese {name} {had:.2f} -> {has:.2f}")
        if likeness(after, english) < 0.35:
            out.append(f"frame {n}: no English subtitle")
    for n in range(FLY, 191):  # in flight: above the logo and right of the ring there is nothing left but black
        x0, y0, _, y1 = KANA[n]
        area = polar(n)[0] > 1.12
        area[:, :x0] = area[:y0] = area[y1 - 7:] = False
        had, has = (float(np.percentile(s[n].max(2)[area], 99)) for s in seen)
        if had < 60 or has > 20:
            out.append(f"frame {n}: light where the upper line was, {had:.0f} -> {has:.0f}")
    return out


def edits():
    """{disc path: bytes} for build.pack()."""
    return {DISC_PATH: build()[0]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail unless only the title frames changed and none shows the old lines")
    ap.add_argument("--frames", type=int, nargs="+", help="draw only these, to look at them; writes no movie")
    args = ap.parse_args()
    new, pictures, drops = build(args.frames)
    OUT.mkdir(parents=True, exist_ok=True)
    shown = args.frames or [71, 73, 74, 76, 79, 120, 184, 185, 186, 187, 188, 189, 190, 191]
    sheet = np.full(((len(shown) + 1) // 2 * (H + 4), (W * 2 + 8) * 2, 3), (96, 0, 96), np.uint8)
    for k, n in enumerate(shown):
        y, x = k // 2 * (H + 4), k % 2 * (W * 2 + 8)
        sheet[y:y + H, x:x + W * 2] = pictures[n]
    Image.fromarray(sheet).save(OUT / "opening.png")
    print(f"finest detail dropped in {sum(d > 0 for d in drops.values())} frames, at most level {max(drops.values())}")
    if args.frames:
        return 0
    (OUT / "opening.str").write_bytes(new)
    bad = faults(MOVIE.read_bytes(), new)
    print(f"{len(pictures)} title frames redrawn", *bad, sep="\n  ")
    return 1 if args.check and bad else 0


if __name__ == "__main__":
    sys.exit(main())
