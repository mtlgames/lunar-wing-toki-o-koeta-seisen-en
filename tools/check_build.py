"""The phase 7 check: build the English disc and exit 0 only when it holds exactly what it should.

    python -X utf8 tools/check_build.py

- check.py:     dump hash, tests, script lint (control codes of every entry)
- build.py:     text, graphics and movies into build/lunar_wing_en.cue
- files:        only the text programs and the redrawn pictures and movies differ from the dump
- programs:     romdiff.py with one write per string field, pointer word, addiu immediate, hook and the element tag's x,
                each with its original and expected bytes; SLPM's extension holds only code, fonts and moved strings
- readers:      every reader of a moved string (tools/readers.py, not the build's own search) leads to its English, and
                nothing in the built program still reaches the old address
- widths:       the built strings, with %1 and %s filled in, fit their windows
- story:        SC.ALL is the original line for line, with the English rows and each [p]'s "#K" + "#T0000"
- pictures:     the redrawn archives hold what gfx.py draws and differ only in the listed pictures; the movies differ
                only in the frames that hold text
- Japanese:     jp_left.py on the story and programs; every run left has a reason in tools/jp_known/
- polish:       docs/polish.md has no open note
- tour.py:      the disc boots and the grid scenes are reached with the text in RAM intact
"""
import struct
import subprocess
import sys
from pathlib import Path

import english
import iso
import letters
import marker
import readers
import romdiff
import textmap
import tim
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "rom/Lunar Wing - Toki o Koeta Seisen (Japan).bin"
BUILT = ROOT / "build/lunar_wing_en.bin"
KNOWN = ROOT / "tools/jp_known"
SLPM = "SLPM_867.77"
PROGRAMS = ("BIN/BATTLE.EXE", "BIN/MCARD.EXE", "BIN/VISUAL.EXE")
SCANNED = (*PROGRAMS, "BIN/SC.ALL", SLPM)
TEXT = set(SCANNED)
# tools/gfx.py, staffroll.py, opening.py
MOVIES = {"XA/STAFFEND.STR", "XA/LUNA_OP.STR"}
PICTURES = {"BIN/BGALL.TIM", "BIN/BG_128.TIM", "BIN/BG_129.TIM", "BIN/BG_134.TIM", "DATA/PACKAGE/COMMON.PAC",
            "DATA/PACKAGE/EVENT.PAC", "DATA/PACKAGE/FIELD.PAC", "DATA/TIM/SHIPBG/S_PARTS.TIM",
            "DATA/TIM/WORLD/W_PARTS.TIM"}
# The pictures each archive's redraw may change: PAC entry names, BGALL slots, TIM numbers.
REDRAWN = {
    "DATA/PACKAGE/COMMON.PAC": {"common.tim", "fm_parts.tim", "units.tim"},
    "DATA/PACKAGE/EVENT.PAC": {"title.tim", "se_logo.tim"},
    "DATA/PACKAGE/FIELD.PAC": "title",  # every entry whose name starts so
    "BIN/BGALL.TIM": set(range(128, 134)),
    "DATA/TIM/WORLD/W_PARTS.TIM": {0, 4, 5, 6, 7, 12},
    "DATA/TIM/SHIPBG/S_PARTS.TIM": {1, 2, 3, 5, 6, 9, 17, 18},
}


def jal(address):
    return 0x0c000000 + address // 4


HOOKS = {  # path: {RAM address: (original word, hooked word)}; RAM address - 0x8001f800 is the file offset
    "BIN/VISUAL.EXE": {0x29a98: (jal(0x2a044), jal(0x1c000)), 0x263c8: (0x00003021, 0x08000000 + 0x264c0 // 4)},
    "BIN/MCARD.EXE": {0x230c4: (jal(0x28854), jal(0x1c020)), 0x232f4: (jal(0x28854), jal(0x1c020))},
    "BIN/BATTLE.EXE": {0x460b8: (0x2c42001f, 0x2c42007e), 0x464fc: (0x2c42001f, 0x2c42007e),
                       0x45a74: (jal(0x4572c), jal(0x1c040))},
}


def run(*args):
    print(f"== {' '.join(args)}", flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode == 0


def original(path):
    return (textmap.TREE / path).read_bytes()


def base_of(data):
    """RAM address of file offset 0 of a PS-X program."""
    return struct.unpack_from("<I", data, 0x18)[0] - 0x800


def field(e, raw, old):
    """Bytes the build rewrites where e's string is, or None when the string has to move."""
    box = e["box"]
    if box == "item":
        return 16
    if box == "unit":
        return len(raw)
    if "prefix" in e or e.get("sep") == "" or box == "affection":  # fixed fields without a NUL of their own
        return max(len(old), len(raw)) if len(raw) <= e["cap"] else None
    if box == "mctitle" or len(raw) <= english.FIXED.get(box, e["cap"]):
        return max(len(old), len(raw)) + 1
    return None


def diff(path, new, writes):
    """romdiff.py's errors for one file, shortened."""
    errors, _ = romdiff.check(original(path), new, set(), writes)
    return [f"{path}: {e[:200]}" for e in errors[:8]]


def moved_string(path, e, raw, built, found, base, writes, strings):
    """Check every reader of one moved string; add its pointer writes and its place in resident RAM."""
    old, new = original(path), built(path)
    program = readers.Program(new, base)
    bad, targets = [], set()
    for kind, off, _ in found:
        if kind == "word":
            size, to = 4, {struct.unpack_from("<I", new, off)[0]}
        elif struct.unpack_from("<I", old, off)[0] >> 26 == 9:  # addiu: only its immediate may change
            size, to = 2, program.target(off // 4)
        else:
            bad.append(f"{e['id']}: the reader at {path} {off:#x} is not a pointer the build can move")
            continue
        writes.append((off, old[off:off + size], new[off:off + size], f"{e['id']} pointer"))
        if len(to) != 1:
            bad.append(f"{e['id']}: the reader at {path} {off:#x} can hold {sorted(map(hex, to))}")
        targets |= to
    if not found:
        bad.append(f"{e['id']}: moved, but nothing reads it")
    for address in targets:
        if not letters.STRINGS <= address < letters.STRINGS_END:
            bad.append(f"{e['id']}: a reader still leads to {address:#x}")
            continue
        at = address - 0x80011000 + 0x800
        if built(SLPM)[at:at + len(raw) + 1] != raw + b"\0":
            bad.append(f"{e['id']}: the string at {address:#x} is not its English")
        if strings.setdefault(address, raw) != raw:
            bad.append(f"{e['id']}: two strings at {address:#x}")
    return bad


def programs(built):
    """Errors in the three overlays and SLPM; built(path) gives a file of the built disc."""
    bad, strings = [], {}
    entries = english.entries()
    for path in PROGRAMS:
        old, new = original(path), built(path)
        if len(old) != len(new):
            bad.append(f"{path}: size changed")
            continue
        base = base_of(old)
        writes, moved = [], []
        for disc_file, e in entries:
            if disc_file != path or e["id"] in english.SYMBOLS:
                continue
            raw, was, off = english.encode(e), textmap.encode(e), e["off"]
            size = field(e, raw, was)
            if size is None:
                moved.append((e, raw, (base + off, base + off + len(was) + 1)))
                continue
            want = raw.ljust(size, b"\0")
            if old[off:off + len(was)] != was:
                bad.append(f"{e['id']}: the original does not hold its Japanese")
            writes.append((off, old[off:off + size], want, e["id"]))
            if said := english.overflow(e, new[off:off + size].rstrip(b"\0")):
                bad.append(f"{e['id']}: {said}")
        ranges = [r for _, _, r in moved]
        found = readers.Program(old, base).readers(ranges)
        left = readers.Program(new, base).readers(ranges)
        if left:
            bad.append(f"{path}: old addresses of moved strings still read at {[hex(off) for _, off, _ in left][:8]}")
        for e, raw, (lo, hi) in moved:
            mine = [r for r in found if lo <= r[2] < hi]
            bad += moved_string(path, e, raw, built, mine, base, writes, strings)
            if said := english.overflow(e, raw):
                bad.append(f"{e['id']}: {said}")
        for address, (before, after) in HOOKS[path].items():
            off = address - 0x1f800
            writes.append((off, struct.pack("<I", before), struct.pack("<I", after), f"hook {address:#x}"))
        if path == "BIN/BATTLE.EXE":
            writes.append((english.ELEMENT_X, struct.pack("<I", 0x240600f4), struct.pack("<I", 0x240600e8), "element x"))
        # a word read twice (two strings' ranges) is one write
        bad += diff(path, new, sorted(set(writes)))
    return bad + slpm(built, strings)


def slpm(built, strings):
    """SLPM is the original with a new load size, then zeros holding the hook code, both fonts and the moved strings."""
    old, new = original(SLPM), built(SLPM)
    size = letters.STRINGS_END - 0x80011000 + 0x800
    if len(new) != size:
        return [f"{SLPM}: {len(new):#x} bytes, expected {size:#x}"]
    payloads = [(0x8001c000, (ROOT / "work/disc/pairs.bin").read_bytes(), "hook code"),
                (0x8001c200, bytes(letters.font(False)), "font"), (0x8001c800, bytes(letters.font(True)), "small font")]
    payloads += [(address, raw + b"\0", f"moved string {address:#x}") for address, raw in strings.items()]
    writes = [(0x1c, old[0x1c:0x20], struct.pack("<I", size - 0x800), "load size")]
    at = len(old)
    for address, data, name in sorted(payloads):
        off = address - 0x80011000 + 0x800
        if off < at:
            return [f"{SLPM}: {name} overlaps the one before it"]
        writes.append((at, b"\xff" * (off - at), bytes(off - at), f"padding before {name}"))
        writes.append((off, b"\xff" * len(data), data, name))
        at = off + len(data)
    writes.append((at, b"\xff" * (size - at), bytes(size - at), "padding at the end"))
    return diff(SLPM, new, [w for w in writes if w[1]])


def story_lines(block, start, at):
    """The lines an English story block must hold. block: the original without its padding; at: {offset: entry}."""
    lines = block.split(b"\r\n")
    out, used, i, pos = [], set(), 0, start
    while i < len(lines):
        e = at.get(pos)
        if e is None:
            out.append(lines[i])
            pos += len(lines[i]) + 2
            i += 1
            continue
        used.add(pos)
        if "at" in e:  # a speaker or place name
            out.append(e["prefix"].encode() + marker.pair(e["en"]))
            n = 1
        else:
            n, width = len(e["layout"]), 20 if e["box"] == "choice" else 32
            pages = english.fitter.pages(e, e["en"])
            for p, rows in enumerate(pages):
                rows = [marker.pair(row.ljust(width)) for row in rows + [""] * (n - len(rows))]
                if p < len(pages) - 1:
                    out += [*rows[:-1], rows[-1] + b"#K", b"#T0000"]
                else:
                    out += [*rows[:-1], rows[-1] + (b"#K" if e["k"] else b"")]
        pos += sum(len(line) + 2 for line in lines[i:i + n])
        i += n
    return out, used


def story(built):
    old, new = original("BIN/SC.ALL"), built("BIN/SC.ALL")
    if len(old) != len(new):
        return ["SC.ALL: size changed"]
    at = {off: e for path, e in english.entries() if path == "BIN/SC.ALL" for off in textmap.places(e)}
    bad, used = [], set()
    for start in range(0, len(old), textmap.BLOCK):
        want, seen = story_lines(old[start:start + textmap.BLOCK].rstrip(b"\0"), start, at)
        used |= seen
        got = new[start:start + textmap.BLOCK]
        if got != b"\r\n".join(want).ljust(textmap.BLOCK, b"\0"):
            lines = got.rstrip(b"\0").split(b"\r\n")
            line = next((i for i, (a, b) in enumerate(zip(want, lines)) if a != b), min(len(want), len(lines)))
            bad.append(f"SC.ALL block {start // textmap.BLOCK}: line {line} is not what the script says")
    if used != set(at):
        bad.append(f"SC.ALL: {len(set(at) - used)} messages are not at the start of a line")
    return bad


def parts(path, data):
    """{picture: its bytes} of an archive, and what lies outside them."""
    if path.endswith(".PAC"):
        spans = {name: (off, off + size) for name, off, size in tim.pac_entries(data)}
    elif path == "BIN/BGALL.TIM":
        spans = {i: (i * tim.BG_SLOT, (i + 1) * tim.BG_SLOT) for i in range(len(data) // tim.BG_SLOT)}
    else:
        spans = {i: (off, t["end"]) for i, (off, t) in enumerate(tim.find(data))}
    rest = bytearray(data)
    for a, b in spans.values():
        rest[a:b] = bytes(b - a)
    return {name: data[a:b] for name, (a, b) in spans.items()}, bytes(rest)


def pictures(built):
    import gfx
    intended = gfx.edits()
    bad = [] if set(intended) == PICTURES else [f"gfx.py draws {sorted(intended)}"]
    for path in sorted(set(intended) & PICTURES):
        new = built(path)
        if new != intended[path]:
            bad.append(f"{path}: not the pictures gfx.py draws")
        if path not in REDRAWN:  # single pictures: the header stays
            was, now = tim.parse(original(path)), tim.parse(new)
            if not now or any(was[k] != now[k] for k in ("bpp", "width", "height", "x", "y", "end", "clut")):
                bad.append(f"{path}: TIM header or palette changed")
            continue
        (a, outside_a), (b, outside_b) = parts(path, original(path)), parts(path, new)
        want = REDRAWN[path]
        if isinstance(want, str):
            want = {name for name in a if name.startswith(want)}
        changed = {name for name in a if a[name] != b.get(name)}
        if a.keys() != b.keys() or outside_a != outside_b:
            bad.append(f"{path}: changed outside its pictures")
        if changed != want:
            bad.append(f"{path}: changed pictures {sorted(changed, key=str)}, expected {sorted(want, key=str)}")
    return bad


def movies(old, new):
    """old, new: disc images."""
    import mdec
    import opening
    import staffroll
    bad = []
    for path in sorted(MOVIES):
        a, b = old.sectors(path), new.sectors(path)
        frames = mdec.frames((textmap.TREE / path).read_bytes())
        if path == staffroll.DISC_PATH:
            numbers = [n for n in frames if any(row[0] <= n <= row[3] for row in staffroll.cards())]
        else:
            numbers = range(opening.FIRST, opening.LAST + 1)
        text = {s for n in numbers for s in frames[n]["sectors"]}
        if len(a) != len(b):
            bad.append(f"{path}: size changed")
            continue
        stray = [i for i in range(len(a) // mdec.SECTOR)
                 if i not in text and a[i * mdec.SECTOR:(i + 1) * mdec.SECTOR] != b[i * mdec.SECTOR:(i + 1) * mdec.SECTOR]]
        if stray:
            bad.append(f"{path}: {len(stray)} sectors changed outside the text frames, first {stray[0]}")
    return bad


def japanese(built):
    """jp_left.py over the story and programs; runs listed in tools/jp_known/<file>.txt are kept on purpose."""
    out = ROOT / "work/qa/jp"
    out.mkdir(parents=True, exist_ok=True)
    moved = {}
    for path, e in english.entries():
        if path in PROGRAMS and e["id"] not in english.SYMBOLS:
            raw, was = english.encode(e), textmap.encode(e)
            if field(e, raw, was) is None:
                moved[e["id"]] = path, e["off"], e["off"] + len(was)
    bad = []
    for path in SCANNED:
        name = Path(path).stem
        (out / Path(path).name).write_bytes(built(path))
        known = KNOWN / f"{name}.txt"
        args = [str(Path(SKILL) / "scripts/jp_left.py"), str(out / Path(path).name), "--orig", str(textmap.TREE / path),
                "--sjis"]
        if known.is_file():
            args += ["--known", str(known)]
            # A run kept because its string moved must lie in a string that did move (its readers are checked above).
            for line in known.read_text(encoding="utf-8").splitlines():
                off, reason = line.split(" ", 1)
                if reason.startswith("moved "):
                    ident = reason.split()[1].rstrip(":")
                    where = moved.get(ident)
                    if not where or where[0] != path or not where[1] <= int(off, 16) < where[2]:
                        bad.append(f"{known.name}: {off} says {ident} moved, but it did not")
        if not run(*args):
            bad.append(f"{path}: Japanese left (see above)")
    return bad


def disc():
    old, new = iso.Image(ORIGINAL), iso.Image(BUILT)
    if old.files.keys() != new.files.keys():
        return ["the file list changed"]
    changed = {p for p in old.files if old.sectors(p) != new.sectors(p)}
    expected = TEXT | PICTURES | MOVIES
    bad = [f"changed and should not be: {sorted(changed - expected)}"] if changed - expected else []
    bad += [f"did not change: {sorted(expected - changed)}"] if expected - changed else []
    return bad + programs(new.read) + story(new.read) + pictures(new.read) + movies(old, new) + japanese(new.read)


def main():
    if ORIGINAL.is_file():  # tests that need the unpacked disc skip without it
        import build
        import check_rom
        check_rom.check()
        build.unpack()
    if not (run("tools/check.py") and run("tools/build.py")):
        return 1
    bad = disc()
    polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8")
    if "- [ ]" in polish:
        bad.append(f"docs/polish.md: {polish.count('- [ ]')} open notes")
    print("disc: " + ("\n  ".join(["FAILED", *bad]) if bad else "ok"), flush=True)
    return 0 if not bad and run("tools/tour.py") else 1


if __name__ == "__main__":
    sys.exit(main())
