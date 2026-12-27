"""Put the English staff roll (docs/re/graphics.md G11) into XA/STAFFEND.STR, from gfx/staffroll.tsv.

    python -X utf8 tools/staffroll.py [--card N] [--check]    build/gfx/staffroll.str and staffroll_1.png ..: each
                                                              card as original | English, held and in both fades

The movie shows white text cards on black, each blended with a picture before and after it; the text itself never
moves. So English = frame + weight * (English card - Japanese card): the picture under a fade needs no redrawing.
The weight is measured from the text's edges and is a straight ramp. Only the 8x8 luma blocks that text touches are
encoded again; every other bit of the movie, and its sound, stays the original.
Table: fade_in, first, last, fade_out = frames where the card appears, is fully shown (first..last) and is gone; "/" splits
lines. Cards without Japanese (LUNAR WING STAFF, "Makiko Yayoi Chie Tama") have no row.
"""
import argparse
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx
import mdec

DISC_PATH = "XA/STAFFEND.STR"
MOVIE = ROOT / "work/disc/tree" / DISC_PATH
TABLE = ROOT / "gfx/staffroll.tsv"
OUT = ROOT / "build/gfx"
W, H, PITCH, SIZE = 224, 80, 19, 14
BLACK, WHITE = -120.0, 107.0  # luma of the card and of its letters, centred on 0


def cards():
    rows = [line.split("\t") for line in TABLE.read_text(encoding="utf-8").splitlines()[1:]]
    assert all(len(r) == 6 for r in rows), "gfx/staffroll.tsv: every row has 6 columns"
    return [(*map(int, r[:4]), r[5].split("/")) for r in rows]


def english(lines):
    """Coverage of a card. 'Role: name' lines share the column of the colon, as in the original."""
    out = np.zeros((H, W))
    top = (H - PITCH * len(lines)) // 2 + 1
    cast = [line for line in lines if ": " in line and line.split(": ")[0].isalpha() and "Vocals" not in lines[-1]]
    left = max((gfx.ink(line.split(": ")[0] + ":", gfx.SANS, SIZE).shape[1] for line in cast), default=0)
    right = max((gfx.ink(line.split(": ")[1], gfx.SANS, SIZE).shape[1] for line in cast), default=0)
    colon = (W - left - right - 5) // 2 + left
    for n, line in enumerate(lines):
        if line in cast:
            role, name = (gfx.ink(part, gfx.SANS, SIZE) for part in (line.split(": ")[0] + ":", line.split(": ")[1]))
            out += gfx.place(out.shape, role, colon - role.shape[1], top + n * PITCH)
            out += gfx.place(out.shape, name, colon + 5, top + n * PITCH)
        else:
            a = gfx.fit(line, W - 8, gfx.SANS, SIZE, what=line)
            out += gfx.place(out.shape, a, (W - a.shape[1]) // 2, top + n * PITCH)
    return np.clip(out, 0, 1)


def edges(y):
    """Differences between neighbours: strong on letters, weak on the soft pictures."""
    return np.concatenate([np.diff(y, axis=0).ravel(), np.diff(y, axis=1).ravel()])


def picture(raw):
    q, _, blocks = mdec.parse(raw, W, H)
    return mdec.rgb(mdec.decode(blocks, q, W, H))


def card(row, raws):
    """One card and its frames {no: bytes} -> ({no: new bytes}, [preview pairs], ramp error, problems)."""
    fade_in, first, last, fade_out, lines = row
    parts, luma = {}, {}
    for n, raw in raws.items():
        q, end, blocks = mdec.parse(raw, W, H)
        luma[n] = mdec.decode(blocks, q, W, H)[0]
        # assemble() only counts the levels: without the lists a card takes a tenth of the memory
        parts[n] = q, end, [(dc, ac, range(len(levels))) for dc, ac, levels in blocks]
    held = np.mean([luma[n] for n in range(first, last + 1)], 0)
    sharp = edges(held)
    where = np.abs(sharp) > 60

    def ramp(ns, full):
        """Straight line through the measured weights that is 1 at the held frame `full`."""
        ns = np.array(ns)
        seen = np.array([edges(luma[n])[where] @ sharp[where] / (sharp[where] @ sharp[where]) for n in ns])
        d = np.abs(ns - full)
        good = (seen > 0.1) & (seen < 0.95)
        slope = float(((1 - seen[good]) * d[good]).sum() / (d[good] ** 2).sum())
        fitted = np.clip(1 - slope * d, 0, 1)
        return dict(zip(ns.tolist(), fitted.tolist())), float(np.abs(fitted - seen)[good].max())

    before, miss_in = ramp(range(fade_in, first), first)
    after, miss_out = ramp(range(last + 1, fade_out + 1), last)
    weight = {**before, **{n: 1.0 for n in range(first, last + 1)}, **after}
    change = BLACK + english(lines) * (WHITE - BLACK) - np.where(held < BLACK + 6, BLACK, held)
    new, preview = {}, []
    middle = {(fade_in + first) // 2, first + 2, (last + fade_out) // 2}
    for n, (q, end, blocks) in parts.items():
        delta = change * weight[n]
        touched = np.abs(delta).reshape(H // 8, 8, W // 8, 8).max((1, 3)) >= 1.5
        for drop in range(8):  # the finest detail goes first when a frame is too big for its sectors
            made = mdec.replace_luma(blocks, np.clip(luma[n] + delta, -128, 127), touched, q, W, H, drop)
            new[n] = mdec.assemble(q, end, made)
            if len(new[n]) <= len(raws[n]):
                break
        else:
            raise ValueError(f"frame {n}: {len(new[n])} bytes do not fit")
        if n in middle:
            preview.append(np.concatenate([picture(raws[n]), picture(new[n])], 1))
    return new, preview, max(miss_in, miss_out), list(gfx.problems)


def build(rows):
    data = bytearray(MOVIE.read_bytes())
    frames, previews, problems = mdec.frames(data), [], []
    raws = [{n: mdec.frame_data(data, frames[n]) for n in range(row[0], row[3] + 1)} for row in rows]
    with ProcessPoolExecutor(8) as pool:
        for row, (new, preview, miss, bad) in zip(rows, pool.map(card, rows, raws)):
            for n, raw in new.items():
                mdec.put_frame(data, frames[n], raw)
            previews.append(np.concatenate(preview, 0))
            problems += bad
            if miss > 0.12:
                problems.append(f"card at {row[1]}: the fade is off the straight ramp by {miss:.2f}")
    return bytes(data), previews, list(dict.fromkeys(problems))


def edits():
    """{disc path: bytes} for build.pack(); made once per version of the inputs."""
    key = hashlib.sha1(b"".join(p.read_bytes() for p in (Path(__file__), TABLE, ROOT / "tools/mdec.py", ROOT / "tools/gfx.py",
                                                         gfx.FONTS / gfx.SANS))).hexdigest()
    kept, mark = OUT / "staffroll.str", OUT / "staffroll.key"
    if not (kept.is_file() and mark.is_file() and mark.read_text() == key):
        data, previews, problems = build(cards())
        assert not problems, problems
        OUT.mkdir(parents=True, exist_ok=True)
        for n in range(0, len(previews), 12):
            sheet = np.full((3 * H * 4 + 12, 3 * (W * 2 + 8), 3), (96, 0, 96), np.uint8)
            for k, p in enumerate(previews[n:n + 12]):
                y, x = k // 3 * (3 * H + 4), k % 3 * (W * 2 + 8)
                sheet[y:y + p.shape[0], x:x + p.shape[1]] = p
            Image.fromarray(sheet).save(OUT / f"staffroll_{n // 12 + 1}.png")
        kept.write_bytes(data)
        mark.write_text(key)
    return {DISC_PATH: kept.read_bytes()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--card", type=int, help="only this table row (1 = the first), as staffroll_card.png")
    ap.add_argument("--check", action="store_true", help="also compare the result with the original movie")
    args = ap.parse_args()
    if args.card:
        row, data = cards()[args.card - 1], MOVIE.read_bytes()
        frames = mdec.frames(data)
        _, preview, miss, bad = card(row, {n: mdec.frame_data(data, frames[n]) for n in range(row[0], row[3] + 1)})
        OUT.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.concatenate(preview, 0)).resize((W * 4, H * 6)).save(OUT / "staffroll_card.png")
        print(f"ramp error {miss:.3f}", *bad)
        return 0
    new, old = edits()[DISC_PATH], MOVIE.read_bytes()
    a, b = (np.frombuffer(d, np.uint8).reshape(-1, mdec.SECTOR) for d in (old, new))
    changed = np.nonzero((a != b).any(1))[0]
    text = {s for row in cards() for n, f in mdec.frames(old).items() if row[0] <= n <= row[3] for s in f["sectors"]}
    stray = [int(s) for s in changed if int(s) not in text]
    print(f"{len(cards())} cards, {len(changed)} of {len(a)} sectors changed, {len(stray)} outside the text frames")
    return 1 if args.check and (stray or len(a) != len(b)) else 0


if __name__ == "__main__":
    sys.exit(main())
