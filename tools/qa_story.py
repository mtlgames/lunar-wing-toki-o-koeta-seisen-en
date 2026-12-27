"""Phase 8, story: play every scene of the English disc to its end, one shot per box, and check each box.

    python -X utf8 tools/qa_story.py [SCENE...]        # tour (only what changed), then report
    python -X utf8 tools/qa_story.py --report          # only read the shots and logs there are
    python -X utf8 tools/qa_story.py --sheets          # also make the review sheets, work/qa/sheets/story/

A scene with choices is played once per option (tools/debug/story.lua). Many scenes share one boot. Raw runs:
work/qa/story_tour/<name>_<pick>/.
The report maps every box to its script id and fails on
- a box whose ink is not exactly the letters of script/ at the place the box puts them (glyphs: tools/letters.py),
- a message, choice or name that no run showed (docs/text_unshown.tsv lists the accepted ones with a reason).
A run is skipped while its scene's text, the names, the programs and the hooks are unchanged.
"""
import argparse
import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import english
import letters
import textmap
from scripts_data import BLOCK, scene_table
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import current, mark, run_cmd, run_pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CUE = ROOT / "build/lunar_wing_en.cue"
BUILT = ROOT / "work/disc/patched/lunar_wing_en"
RAW = ROOT / "work/qa/story_tour"
SHEETS = ROOT / "work/qa/sheets/story"
SCRIPTS = Path(SKILL) / "scripts"
INK = (222, 222, 222)
# The box's texture on the screen, measured on shots whose text is known: left, top, texels per pixel across, letters per
# row, rows (0: one per option). It is 30 pixels a row and 2 more high.
BOX = {"T": (67, 352.5, 256 / 386, 32, 3), "C": (135, 232.5, 256 / 387, 20, 0)}
SLACK = 0.2
ARRIVAL = 16   # block number for the text that is not in SC.ALL's 16


@functools.cache
def script():
    """[(id, page, kind, block, offset in the built block, rows or name)] in script order, and {scene: options}."""
    out, options = [], {}
    by_block = {}
    for path, e in english.entries():
        if path != "BIN/SC.ALL":
            continue
        for at in textmap.places(e):
            by_block.setdefault(at // BLOCK, []).append((at % BLOCK, e))
    for block, items in sorted(by_block.items()):
        shift = 0
        for at, e in sorted(items, key=lambda x: x[0]):
            raw = english.encode(e)
            if e["box"] in ("name", "place"):
                out.append((e["id"], 0, "N" if e["box"] == "name" else "L", block, at + shift + 2, e["en"]))
            elif e["box"] == "choice":
                out.append((e["id"], 0, "C", block, at + shift, english.fitter.pages(e, e["en"])[0]))
                options[e["scene"]] = max(options.get(e["scene"], 1), len(e["layout"]))
            else:
                pos = at + shift
                for n, rows in enumerate(english.fitter.pages(e, e["en"])):
                    out.append((e["id"], n, "T", block, pos, rows))
                    pos += len(english.fixed_rows(e, rows, 32)) + len(english.PAGE_BREAK)
            shift += len(raw) - len(textmap.encode(e))
    # The arrival call is a scene VISUAL.EXE writes over the block's start from three strings of its own.
    own = {e["id"]: e for path, e in english.entries() if path == "BIN/VISUAL.EXE"}
    for ident, kind, off in (("visual:00a88", "N", 0x1a), ("visual:00a7c", "L", 0x24), ("visual:00a18", "T", 0x34)):
        e = own[ident]
        out.append((ident, 0, kind, ARRIVAL, off, english.fitter.pages(e, e["en"])[0] if kind == "T" else e["en"]))
    return out, options


def jobs():
    """[(run name, scene id, pick, block)]"""
    exe = (textmap.TREE / "BIN/VISUAL.EXE").read_bytes()
    sc = (BUILT / "BIN/SC.ALL").read_bytes()
    _, options = script()
    out, done = [], set()
    # The table holds (name, block, id); id 0 repeats #SS_01.
    for name, block, _ in scene_table(exe):
        text = name.decode("ascii")
        if text in done or not re.search(re.escape(name) + rb"[%\r]", sc):
            continue
        done.add(text)
        ident = scene_ids()[text]
        for pick in range(options.get(text, 1)):
            out.append((f"{text.strip('#')}_{pick}", ident, pick, block))
    return out


@functools.cache
def scene_ids():
    sys.path.append(str(ROOT / "tools/debug"))
    import gen_scenes
    return {name: ident for ident, name in reversed(gen_scenes.story_scenes())}


def span(sc, name, block):
    """(start, end) of a run's scene in its built block, up to the next scene header."""
    text = sc[block * BLOCK:(block + 1) * BLOCK]
    label = b"#" + name.rsplit("_", 1)[0].encode()
    at = max(text.find(label + b"\r\n"), text.find(label + b"%"), 0)
    end = re.compile(rb"\r\n#(?:S[SIMHP]_|ME_)").search(text, at + 4)
    return at, end.start() if end else len(text)


def key(job):
    """Changes with the scene's text and the program code. A jump to another scene is left to the box check."""
    name, _, _, block = job
    sc = (BUILT / "BIN/SC.ALL").read_bytes()
    start, end = span(sc, name, block)
    h = hashlib.sha1(sc[block * BLOCK + start:block * BLOCK + end])
    code, own = programs()
    h.update(code)
    log = RAW / name / "log.txt"
    if log.is_file() and "\nBYTES " in "\n" + log.read_text(encoding="utf-8", errors="replace"):
        h.update(own)
    return h.hexdigest()


@functools.cache
def programs():
    """(the program code without the affection texts, those texts): only runs that show such a box depend on them."""
    exe = bytearray((BUILT / "BIN/VISUAL.EXE").read_bytes())
    own = b""
    for path, e in english.entries():
        if path == "BIN/VISUAL.EXE" and e["box"] == "affection":
            size = len(textmap.encode(e))
            own += bytes(exe[e["off"]:e["off"] + size])
            exe[e["off"]:e["off"] + size] = bytes(size)
    return bytes(exe) + (BUILT / "SLPM_867.77").read_bytes()[:0x8001d000 - 0x80010800], own


def late():
    """Runs with a box that shows something else than its text: the shot may have come before the box did."""
    _, shown, _, _ = read_runs()
    return {shot.parent.name for shot, _ in differing(shown)}


@functools.cache
def waived():
    """{id: reason} of the texts accepted as not shown."""
    path = ROOT / "docs/text_unshown.tsv"
    return dict(line.split("\t")[:2] for line in path.read_text(encoding="utf-8").splitlines()[1:] if "\t" in line)


def groups(names, size):
    """Runs shared out over boots, about size boxes to a boot, long runs first."""
    sc = (BUILT / "BIN/SC.ALL").read_bytes()
    boxes = {}
    for _, _, kind, block, off, _ in script()[0]:
        if kind in BOX:
            boxes.setdefault(block, []).append(off)
    count = {}
    for name, _, _, block in jobs():
        if name in names:
            start, end = span(sc, name, block)
            count[name] = 6 + sum(start <= off < end for off in boxes[block])
    alone = [[n] for n in count if ending(n)]
    rest = [n for n in count if not ending(n)]
    if not rest:
        return alone
    out = [[] for _ in range(max(1, min(len(rest), round(sum(count.values()) / size))))]
    load = [0] * len(out)
    for name in sorted(rest, key=lambda n: -count[n]):
        i = load.index(min(load))
        out[i].append(name)
        load[i] += count[name]
    return alone + out


def ending(name):
    """The girls' endings (#SS_91_n) jump to #SS_92, which holds the last pictures while the song plays: no box follows,
    so story.lua gives the run up. Each gets its own boot."""
    return name.startswith(("SS_91_", "SS_92"))


def blank(block, off):
    """A message of nothing but blanks, as the original writes one for a pause: it is no entry of the script."""
    sc = (BUILT / "BIN/SC.ALL").read_bytes()
    raw = sc[block * BLOCK + off:block * BLOCK + off + 200].split(b"#")[0]
    return not raw.replace(b"\x81\x40", b"").strip(b"\r\n\xa0 ")


def resolve(lines, block, at):
    """A run's log with the script's ids in place of offsets, which move when any text before them changes."""
    out = []
    for line in lines:
        part = line.split()
        if part[0] == "MSG" and part[1] != "V":
            found = next((f for b in (block, ARRIVAL) if (f := at.get((b, int(part[2], 16)))) and f[2] == part[1]), None)
            if found:
                part[2] = f"{found[0]}/{found[1]}"
            elif part[1] == "C" and any((f := at.get((block, int(part[2], 16) - 22 * n))) and f[2] == "C"
                                        for n in range(1, 8)):
                part[0] = "ROW"     # Nelly's list draws each row by itself, blank for a girl who has not joined
            elif blank(block, int(part[2], 16)):
                part[0] = "BLANK"
            else:
                part[0] = "STRAY"
        out.append(" ".join(part))
    return "\n".join(out) + "\n"


def tour(names=(), wait=32, size=300):
    """Play the runs that changed (names: exactly these); returns those that did not finish."""
    every = {j[0]: j for j in jobs()}
    names = {n.strip("#") for n in names}
    todo = [n for n in every if not names or n in names or n.rsplit("_", 1)[0] in names]
    if not names:
        todo = [n for n in todo if not current(RAW / n / "done", key(every[n]))]
    left = set(todo)
    at = {(block, off): (ident, page, kind) for ident, page, kind, block, off, _ in script()[0]}

    def boot(index):
        work = RAW / "_run" / f"w{wait}_s{size}_{index}"
        shutil.rmtree(work, ignore_errors=True)
        for name in batch[index]:
            (work / name).mkdir(parents=True)
        spec = ",".join(f"{n}:{every[n][1]}:{every[n][2]}" for n in batch[index])
        code = run_cmd([sys.executable, "-X", "utf8", str(SCRIPTS / "emu.py"), str(CUE), "--out", str(work),
                        "--debugger", "--script", "tools/debug/warp.lua", "--script", "tools/debug/story.lua",
                        "--var", f"SCENE='v_{every[batch[index][0]][1]}'", "--var", f"JOBS='{spec}'",
                        "--var", f"WAIT={wait}", "--frames", "90000"], work / "emu.txt", 900)
        log, name, lines = work / "log.txt", None, []
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines() if log.is_file() else ():
            if line.startswith("JOB "):
                name, lines = line[4:], []
            elif name:
                lines.append(line)
                if line.startswith("STORY_END") or line.startswith("STUCK") and ending(name):
                    shutil.rmtree(RAW / name, ignore_errors=True)
                    shutil.move(work / name, RAW / name)
                    (RAW / name / "log.txt").write_text(resolve(lines, every[name][3], at), encoding="utf-8")
                    mark(RAW / name / "done", key(every[name]))
                    left.discard(name)
                    name = None
        return code

    os.chdir(ROOT)
    if todo:
        batch = dict(enumerate(groups(todo, size)))
        run_pool(list(batch), boot, retries=0)
    print(f"story tour: {len(todo)} of {len(every)} runs played (wait {wait}), {len(left)} unfinished "
          f"{sorted(left)[:12]}", flush=True)
    return left


def texture(rows, width, height):
    """What the box's texture must hold: letters of 8 x 16 in rows of 20 (tools/letters.py, not the built disc)."""
    font = np.frombuffer(bytes(letters.font(False)), np.uint8).reshape(-1, 16)
    out = np.zeros((20 * height, 8 * width), bool)
    for r, row in enumerate(rows):
        for c, char in enumerate(row):
            out[20 * r:20 * r + 16, 8 * c:8 * c + 8] = np.unpackbits(font[ord(char) - 32][:, None], axis=1)
    return out


def compare(shot, kind, rows):
    """None when the box shows rows letter for letter and no other ink, else what differs. The console scales the
    texture up; a pixel within SLACK of the next texel may show either."""
    left, top, x_scale, width, height = BOX[kind]
    height = height or len(rows)
    y_scale = 20 * height / (30 * height + 2)
    tex = texture(rows, width, height)
    x1, y1 = int(left + 8 * width / x_scale), int(top + 20 * height / y_scale)
    image = np.asarray(Image.open(shot).convert("RGB"))[int(top) + 1:y1, int(left) + 1:x1]
    got = (image == INK).all(axis=2)
    u, v = (np.arange(int(left) + 1, x1) - left) * x_scale, (np.arange(int(top) + 1, y1) - top) * y_scale
    seen = [tex[np.clip((v + dv).astype(int), 0, tex.shape[0] - 1)][:, np.clip((u + du).astype(int), 0, tex.shape[1] - 1)]
            for dv in (-SLACK, SLACK) for du in (-SLACK, SLACK)]
    must, may = np.logical_and.reduce(seen), np.logical_or.reduce(seen)
    missing, extra = int((must & ~got).sum()), int((got & ~may).sum())
    return f"{missing} px missing, {extra} px extra" if missing or extra else None


def check_one(item):
    shot, ident, page, kind, rows = item
    return shot, (ident, page, compare(shot, kind, rows))


def differing(shown):
    """[(shot, (id, page, what differs))]"""
    text = {(i, p, k): rows for i, p, k, _, _, rows in script()[0]}
    todo = [(shot, i, p, k, text[i, p, k]) for (i, p, k), shot in shown.items() if k in BOX and i not in waived()]
    with ProcessPoolExecutor(min(8, (os.cpu_count() or 2) // 2)) as ex:
        return [r for r in ex.map(check_one, todo, chunksize=40) if r[1][2]]


def read_runs():
    """script()'s items, {(id, page, kind): shot}, [draws at no known text], {bytes of an affection box: shot}."""
    items, _ = script()
    known = {(ident, page, kind) for ident, page, kind, *_ in items}
    shown, stray, visual = {}, [], {}
    for name, *_ in jobs():
        log = RAW / name / "log.txt"
        if not log.is_file():
            continue
        data = {}
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            part = line.split()
            if part[:1] == ["BYTES"]:
                data[part[1]] = part[2]
            elif part[:1] == ["STRAY"]:
                stray.append((name, line))
            elif part[:1] == ["MSG"]:
                _, kind, what, shot = part
                if kind == "V":
                    visual.setdefault(data[what], RAW / name / shot)
                    continue
                ident, page = what.rsplit("/", 1)
                if shot != "-" and (ident, int(page), kind) in known:
                    shown.setdefault((ident, int(page), kind), RAW / name / shot)
    return items, shown, stray, visual


def report():
    items, shown, stray, visual = read_runs()
    want = {(i, p, k): rows for i, p, k, _, _, rows in items}
    missing = [k for k in want if k not in shown and k[0] not in waived()]
    bad = [(*said, f"{shot.parent.name}/{shot.name}") for shot, said in differing(shown)]
    boxes = sum(k[2] in BOX for k in shown)
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / "report.json").write_text(json.dumps(
        {"missing": missing, "bad": bad, "stray": stray, "visual": {k: str(v) for k, v in visual.items()}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"boxes: {boxes} checked, {len(bad)} differ; {len(missing)} of {len(want)} never shown; "
          f"{len(stray)} draws at no known text; {len(visual)} built in RAM")
    for line in [*bad[:12], *missing[:12], *stray[:8]]:
        print("  ", line)
    return bool(bad or missing or stray)


def sheet(args):
    out, crop, cols, zoom, shots = args
    return subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "sheet.py"), *map(str, shots), "--crop", crop,
                           "--zoom", str(zoom), "--cols", str(cols), "--max", "12", "--out", str(out)],
                          capture_output=True).returncode


def sheets():
    """12 boxes to a sheet in script order; choices and place plates apart. index.tsv: sheet, tile, id, English."""
    items, shown, _, visual = read_runs()
    SHEETS.mkdir(parents=True, exist_ok=True)
    for old in SHEETS.glob("*.png"):
        old.unlink()
    work, index = [], []

    def pages(name, crop, zoom, cols, tiles):
        for n in range(0, len(tiles), 12):
            out = SHEETS / f"{name}_{n // 12 + 1:03d}.png"
            work.append((out, crop, cols, zoom, [t[0] for t in tiles[n:n + 12]]))
            index.extend(f"{out.stem}\t{i + 1}\t{t[1]}\t{t[2]}" for i, t in enumerate(tiles[n:n + 12]))

    for block in range(ARRIVAL + 1):
        tiles = [(shown[i, p, k], f"{i}/{p + 1}", " | ".join(rows)) for i, p, k, b, _, rows in items
                 if b == block and k == "T" and (i, p, k) in shown]
        pages(f"dlg_b{block:02d}", "36,288,452,164", 2, 2, tiles)
    tiles = [(shown[i, p, k], i, " | ".join(rows)) for i, p, k, _, _, rows in items if k == "C" and (i, p, k) in shown]
    pages("choice", "100,214,320,230", 2, 3, tiles)
    for kind, name, crop in (("N", "name", "30,286,160,50"), ("L", "place", "330,30,176,50")):
        first = {i: (shown[i, p, k], i, rows) for i, p, k, _, _, rows in reversed(items) if k == kind and (i, p, k) in shown}
        pages(name, crop, 3, 3, [first[i] for i in sorted(first)])
    pages("affection", "36,288,452,164", 2, 2, [(shot, "visual", text) for text, shot in sorted(visual.items())])
    with ProcessPoolExecutor(8) as ex:
        failed = sum(map(bool, ex.map(sheet, work)))
    (SHEETS / "index.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"{len(work)} sheets in {SHEETS.relative_to(ROOT)}, {failed} failed")
    return failed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="*", help="#SS_01 or a run name such as SS_01_0")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--sheets", action="store_true")
    a = ap.parse_args()
    failed = set()
    if not a.report:
        failed = tour(a.scenes)
        if failed:  # a boot that hung took the runs after it down too
            failed = tour(failed, size=60)
        for wait in (80, 200):
            if again := late():
                failed |= tour(again, wait)
    bad = report()
    if a.sheets:
        bad = bool(sheets()) or bad
    return 1 if failed or bad else 0


if __name__ == "__main__":
    sys.exit(main())
