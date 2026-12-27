"""Insert the English of script/ into the story file and the programs.

    python -X utf8 tools/english.py        # encode everything and report what moved; writes nothing

insert() returns {disc path: bytes} for build.pack(), made from the original disc:
- story messages are rows of 32 letters; a "[p]" page becomes another box (#K, #T0000);
- a program string that no longer fits its place moves to resident RAM (letters.STRINGS) and its pointers follow;
- the element tag holds the whole word: the brackets move into the seven element strings and the tag starts further left.
"""
import functools
import json
import struct

import fitter
import letters
import marker
import textmap

PAGE_BREAK = "#K\r\n#T0000\r\n"
ELEMENTS = {f"battle:{off:05x}" for off in range(0x6c050, 0x6c06c, 4)}
ELEMENT_TAG = "battle:6c074"
ELEMENT_X = 0x16924                 # BATTLE.EXE: addiu a2, zero, 244 (the tag's x)
SYMBOLS = {"battle:6bf98", "battle:6bfa0"}  # full-width sign and number, no Japanese: left as they are
# Code that reaches a string through a lui too far from its addiu for the scan below.
FAR = {"battle:07964": [0x1dbe8]}
FIXED = {"item": 16, "unit": 16, "class": 11, "desc": 0x57}  # record fields: never moved


def entries():
    """[(disc path, entry)] of every script entry that has English."""
    out = []
    for path in sorted(textmap.SCRIPT.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        out += [(data["file"], e) for e in data["entries"] if e["en"]]
    return out


def shared(text):
    """A 16-letter name with its narrow pairs in one cell each."""
    slot = {pair: chr_ for chr_, pair in letters.SLOTS.items()}
    for pair in fitter.SHARED:
        text = text.replace(pair, slot[pair])
    return text


def row_count(entry):
    """Rows the build writes. Four story messages have two in the original: the game draws three and leaves the third
    row of the box before on screen, where the original's was blank and English often is not."""
    return 3 if entry["box"] == "dlg" and "scene" in entry else len(entry["layout"])


def fixed_rows(entry, rows, width):
    count = row_count(entry)
    rows = rows + [""] * (count - len(rows))
    if len(rows) != count or any(len(r) > width for r in rows):
        raise ValueError(f"{entry['id']}: does not fit {width} x {count}: {rows}")
    return entry.get("sep", "\r\n").encode().join(marker.pair(r.ljust(width)) for r in rows)


NOUN = "Memory Card"   # %1 in MCARD.EXE's messages (mcard:00938), written out by encode()

# Boxes encode() lays out and limits itself; overflow() measures the rest.
OWN_LAYOUT = {"mctitle", "name", "place", "speaker_match", "unit", "item", "dlg", "choice", "affection"}


@functools.cache
def substitutions():
    """[(format, bytes)]: what MCARD.EXE puts in place of %1 and %s before drawing (the longest slot name for %s)."""
    found = {e["id"]: e for _, e in entries() if e["box"] == "mcard"}
    noun = marker.encode(found["mcard:00938"], found["mcard:00938"]["en"])
    slots = [marker.program(found[i]["en"].replace("%1", NOUN))
             for i in ("mcard:00958", "mcard:00970", "mcard:00988", "mcard:00994")]
    return [(b"%1", noun), (b"%s", max(slots, key=len))]


def overflow(e, raw):
    """The rows of a program string's bytes as drawn, padding included, if they do not fit its window; else None."""
    if e["id"] in ELEMENTS or e["box"] in OWN_LAYOUT:  # ELEMENTS are drawn in the widened tag (ELEMENT_X)
        return None
    if e["box"] == "mcard":
        for code, value in substitutions():
            raw = raw.replace(code, value)
    drawn = raw.translate(bytes((b - 128 if b >= 160 else b) for b in range(256))).decode("ascii").split("\n")
    width, height, _ = fitter.budget(e)
    if len(drawn) > height or any(fitter.cells(row, e) > width for row in drawn):
        return f"over {width} x {height} once encoded: {drawn}"
    return None


def encode(e):
    """The game's bytes for e["en"]."""
    box, en, ident = e["box"], e["en"], e["id"]
    if box == "mctitle":
        return marker.encode(e, en)
    if box in ("name", "place", "speaker_match"):
        return e.get("prefix", "").encode() + marker.pair(en)
    if box == "unit":
        text = shared(en) if len(en) > 16 else en
        if len(text) > 16:
            raise ValueError(f"{ident}: {en!r} over 16 cells")
        return marker.pair(text.ljust(16))
    if box == "item":
        text = shared(en) if len(en) > 16 else en
        if len(text) > 16:
            raise ValueError(f"{ident}: {en!r} over 16 cells")
        return marker.pair(text)
    if box in ("dlg", "choice", "affection"):
        width = 20 if box == "choice" else 32
        pages = fitter.pages(e, en)
        if len(pages) > fitter.budget(e)[2]:
            raise ValueError(f"{ident}: {len(pages)} pages")
        body = PAGE_BREAK.encode().join(fixed_rows(e, rows, width) for rows in pages)
        return body + (b"#K" if e.get("k") else b"")
    if ident == ELEMENT_TAG:
        return b"%s"
    if ident in ELEMENTS:
        en = f"[{en}]"
    rows = fitter.pages(e, en)[0] if box == "desc" else en.split(fitter.NEWLINE)
    text = "\n".join(rows)
    if box == "mcard":  # the game would paste the noun in as 12 letters, with a gap: "the  Memory Card ."
        text = text.replace("%1", NOUN)
    raw = marker.program(text)
    # A run of odd length gains a space, and %1 and %s grow: check what is drawn, not only what was written.
    if said := overflow(e, raw):
        raise ValueError(f"{ident}: {said}")
    return raw


def references(data, address):
    """[("word" | "addiu", file offset)]: where a program holds a string's address."""
    words = struct.unpack(f"<{len(data) // 4}I", data[:len(data) // 4 * 4])
    hi, lo = (address + 0x8000) >> 16, address & 0xffff
    found = [("word", i * 4) for i, w in enumerate(words) if w == address]
    for i, w in enumerate(words):
        if w >> 26 != 15 or w & 0xffff != hi:
            continue
        reg = w >> 16 & 31
        for j in range(i + 1, min(i + 12, len(words))):
            v = words[j]
            op, rs, rt = v >> 26, v >> 21 & 31, v >> 16 & 31
            if op == 9 and rs == reg and v & 0xffff == lo and ("addiu", j * 4) not in found:
                found.append(("addiu", j * 4))
            if rt == reg and op in (9, 13, 15, 32, 33, 35, 36, 37):
                break
    return found


class Moved:
    """The strings that moved to resident RAM."""

    def __init__(self):
        self.blob = bytearray()
        self.at = {}        # bytes -> address: one copy of each
        self.ids = {}       # id -> address

    def add(self, ident, raw):
        if raw not in self.at:
            self.at[raw] = letters.STRINGS + len(self.blob)
            self.blob += raw + bytes(4 - len(raw) % 4)
        self.ids[ident] = self.at[raw]
        return self.at[raw]


def repoint(buf, original, entry, address):
    base = struct.unpack_from("<I", original, 0x18)[0] - 0x800
    old = base + entry["off"]
    refs = references(original, old) + [("addiu", off) for off in FAR.get(entry["id"], [])]
    if not refs:
        raise ValueError(f"{entry['id']}: moved, but no pointer to it was found")
    for kind, off in refs:
        if kind == "word":
            assert struct.unpack_from("<I", buf, off)[0] == old
            struct.pack_into("<I", buf, off, address)
        else:
            # The lui stays: old and new address take the same upper half (it may serve other strings too).
            assert (old + 0x8000) >> 16 == (address + 0x8000) >> 16, entry["id"]
            assert struct.unpack_from("<H", buf, off)[0] == old & 0xffff, entry["id"]
            struct.pack_into("<H", buf, off, address & 0xffff)


def story(edits):
    """SC.ALL with {offset: (old bytes, new bytes)} applied, block by block."""
    sc = (textmap.TREE / "BIN/SC.ALL").read_bytes()
    out = bytearray()
    for start in range(0, len(sc), textmap.BLOCK):
        block = bytearray(sc[start:start + textmap.BLOCK].rstrip(b"\0"))
        for at in sorted((a for a in edits if start <= a < start + textmap.BLOCK), reverse=True):
            old, new = edits[at]
            pos = at - start
            assert block[pos:pos + len(old)] == old, hex(at)
            block[pos:pos + len(old)] = new
        assert len(block) < textmap.BLOCK, f"block {start // textmap.BLOCK} is full"
        out += block.ljust(textmap.BLOCK, b"\0")
    return out


def insert():
    """({disc path: bytes}, Moved)."""
    files, originals, edits, moved = {}, {}, {}, Moved()
    for path, e in entries():
        if e["id"] in SYMBOLS:
            continue
        raw, old = encode(e), textmap.encode(e)
        if path == "BIN/SC.ALL":
            for at in textmap.places(e):
                edits[at] = old, raw
            continue
        if path not in files:
            originals[path] = (textmap.TREE / path).read_bytes()
            files[path] = bytearray(originals[path])
        buf, off, box = files[path], e["off"], e["box"]
        assert originals[path][off:off + len(old)] == old, e["id"]
        if box == "mctitle":
            assert len(raw) <= 64
            buf[off:off + max(len(old), len(raw)) + 1] = raw.ljust(max(len(old), len(raw)) + 1, b"\0")
        elif box == "item":
            assert len(raw) <= 16 and originals[path][off + 16] == 0, e["id"]
            buf[off:off + 16] = raw.ljust(16, b"\0")
        elif box == "unit":
            buf[off:off + 16] = raw
        elif "prefix" in e or e.get("sep") == "" or box == "affection":  # VISUAL's fixed fields, no NUL of their own
            assert len(raw) <= e["cap"], e["id"]
            end = max(len(old), len(raw))
            buf[off:off + end] = raw.ljust(end, b"\0")
        elif len(raw) <= FIXED.get(box, e["cap"]):
            end = max(len(old), len(raw)) + 1
            buf[off:off + end] = raw.ljust(end, b"\0")
        else:
            if box not in fitter.MOVABLE:
                raise ValueError(f"{e['id']}: {len(raw)} bytes, its field holds {e['cap']}")
            repoint(buf, originals[path], e, moved.add(e["id"], raw))
    path = textmap.program_path("BATTLE")
    assert struct.unpack_from("<I", files[path], ELEMENT_X)[0] == 0x240600f4
    struct.pack_into("<I", files[path], ELEMENT_X, 0x240600e8)
    files["BIN/SC.ALL"] = story(edits)
    letters.install(files, bytes(moved.blob))
    return files, moved


def main():
    files, moved = insert()
    print(f"{len(entries())} English entries in {len(files)} files")
    print(f"{len(moved.ids)} strings moved, {len(moved.blob)} of {letters.STRINGS_END - letters.STRINGS} bytes")


if __name__ == "__main__":
    main()
