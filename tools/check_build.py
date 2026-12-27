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
- pictures:     the redrawn archives hold what gfx.py draws and differ only in the listed pictures
- movies:       they hold what staffroll.py and opening.py draw; only text frames differ from the dump, their headers
                unchanged, and no Japanese title is left
- Japanese:     jp_left.py on the story and programs; every run left has a reason in tools/jp_known/
- polish:       docs/polish.md has no open note
- tour.py:      the disc boots and the grid scenes are reached with the text in RAM intact
- boxes.py:     every final English line, as drawn, fits its box in docs/boxes.tsv (work/qa/tour/text.tsv)
"""
import re
import struct
import subprocess
import sys
from pathlib import Path

import english
import iso
import letters
import marker
import mdec
import opening
import readers
import romdiff
import staffroll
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
# A movie sector: 8-byte subheader and 2048 data bytes (mkpsxiso makes the error correction after them again).
SECTOR_DATA = 8 + 2048
# What a redrawn frame keeps: subheader, chunk magic, chunk number and count, frame number, picture size, zero word.
# Its frame size and the copy of the frame header change with the picture.
FIXED_HEADER = ((0, 20), (24, 28), (36, 40))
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
    "BIN/MCARD.EXE": {0x230c4: (jal(0x28854), jal(0x1c020)), 0x232f4: (jal(0x28854), jal(0x1c020)),
                      0x23430: (0x02a09021, 0x08000000 + 0x2348c // 4),  # no bold pass, shadow one pixel: letters.py
                      0x23348: (0x00108082, 0x00108042), 0x23404: (0x00108082, 0x00108042)},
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
                rows = [marker.pair(row.ljust(width)) for row in rows + [""] * (english.row_count(e) - len(rows))]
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


def movie(path, dump, built, intended, text, redrawn):
    """Errors in one movie. dump, built, intended: its 2336-byte sectors on the original disc, on the built one, and
    as the redraw tool writes them. text: frames that may change; redrawn: frames that must have changed."""
    if not len(dump) == len(built) == len(intended):
        return [f"{path}: size changed"]
    frames = mdec.frames(dump)
    may = {s for n in text for s in frames[n]["sectors"]}

    def sector(data, i):
        return data[i * mdec.SECTOR:(i + 1) * mdec.SECTOR]

    wrong, header, stray = [], [], []
    for i in range(len(dump) // mdec.SECTOR):
        a, b = sector(dump, i), sector(built, i)
        if b[:SECTOR_DATA] != sector(intended, i)[:SECTOR_DATA]:
            wrong.append(i)
        if i not in may:
            if a != b:
                stray.append(i)
        elif any(a[lo:hi] != b[lo:hi] for lo, hi in FIXED_HEADER):
            header.append(i)
    same = [n for n in redrawn if all(sector(dump, i) == sector(built, i) for i in frames[n]["sectors"])]
    return [f"{path}: {len(found)} {what}, first {found[0]}" for found, what in (
        (wrong, "sectors are not the intended redraw"), (stray, "sectors changed outside the text frames"),
        (header, "sectors with a changed subheader or chunk header"), (same, "text frames still hold the original"),
    ) if found]


def redraw(path):
    """(intended movie, frames that may change, frames that must have changed)"""
    frames = mdec.frames(original(path))
    if path == staffroll.DISC_PATH:
        cards = staffroll.cards()  # (fade in, first, last, fade out, lines): a faint fade may round to no change
        return (staffroll.edits()[path], [n for n in frames if any(c[0] <= n <= c[3] for c in cards)],
                [n for n in frames if any(c[1] <= n <= c[2] for c in cards)])
    title = range(opening.FIRST, opening.LAST + 1)
    return opening.build()[0], title, title


def movies(old, new):
    """old, new: disc images."""
    bad = []
    for path in sorted(MOVIES):
        dump, built = old.sectors(path), new.sectors(path)
        found = movie(path, dump, built, *redraw(path))
        if not found and path == opening.DISC_PATH:
            found = [f"{path}: {said}" for said in opening.faults(dump, built)]  # no Japanese left, English shown
        bad += found
    return bad


def decoded(raw):
    """The game's text bytes as ASCII: two-byte letters have the high bit set."""
    return raw.translate(bytes((b - 128 if b >= 160 else b) for b in range(256))).decode("ascii")


def box_rows():
    """(id, group, original, English) of every destination of the final script, as drawn, for boxes.py."""
    battle = original("BIN/BATTLE.EXE")
    fields = {struct.unpack_from("<I", battle, 0x1f6c + 40 * i)[0] - 0x8001f800 for i in range(44)}
    entries = [e for _, e in english.entries() if e["id"] not in english.SYMBOLS]
    # What the two %s of the battle screens can hold: the element tag an element, the enemy count a class.
    widest = {english.ELEMENT_TAG: max((decoded(english.encode(e)) for e in entries if e["id"] in english.ELEMENTS),
                                       key=len),
              "battle:6bfb4": max((decoded(english.encode(e)) for e in entries if e["box"] == "class"), key=len)}
    rows = []
    for e in entries:
        groups = marker.groups(e, fields)
        if not groups:
            continue
        if e["box"] in ("dlg", "choice", "affection"):
            lines = [row + " " * (len(row) % 2) for page in english.fitter.pages(e, e["en"]) for row in page]
            if e["box"] == "affection" and e["off"] < 0x1cdc:
                lines[0] = lines[0].rstrip() + "99  P "  # the points the game writes into the first row
            text = "\n".join(lines)
        else:
            raw = english.encode(e)[len(e.get("prefix", "")):]
            if e["box"] == "mcard":
                for code, value in english.substitutions():
                    raw = raw.replace(code, value)
            text = re.sub(r"~c(?:%s|444|888)", "", decoded(raw)).replace("%d", "9999")
            if e["id"] in widest:
                text = text.replace("%s", widest[e["id"]])
        if "%s" in text or "%1" in text:
            raise ValueError(f"{e['id']}: nothing says what fills {text!r}")
        for i, group in enumerate(groups):
            rows.append((e["id"] + (f"#{i + 1}" if i else ""), group, marker.drawn(e, e["jp"], False),
                         text.replace("\n", r"\n")))
    return rows


def boxes():
    """The skill's width gate on the final English, with the tour's shots as the proof each box was seen."""
    out = ROOT / "work/qa/tour"
    out.mkdir(parents=True, exist_ok=True)
    (out / "text.tsv").write_text("".join("\t".join(row) + "\n" for row in box_rows()), encoding="utf-8")
    table = (ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").replace("\twork/marker/", "\twork/qa/tour/")
    (out / "boxes.tsv").write_text(table, encoding="utf-8")
    return run(str(Path(SKILL) / "scripts/boxes.py"), str(out / "text.tsv"), str(out / "boxes.tsv"))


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
    return 0 if not bad and run("tools/tour.py") and boxes() else 1


if __name__ == "__main__":
    sys.exit(main())
