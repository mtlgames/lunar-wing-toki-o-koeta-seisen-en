"""The game's text: where it is, how to decode it into script/*.json and encode it back (docs/re/text.md).

    python -X utf8 tools/textmap.py extract [--force]

extract writes script/ from the unpacked original disc (work/disc/tree). It refuses to overwrite script files without
--force; with --force the English of every id is kept.

Entry fields: id, box (text group), off (file offset; story ids are "<block>:<offset in block>", view.py takes them),
jp, en. jp holds the rows without their leading and trailing full-width spaces, joined with "\\n"; layout is
[leading, total width] per row, so encode() gives the original bytes back. k: the message ends with "#K".
cap: bytes a program's string may grow to in place (without the NUL). Speaker and place names are stored once, in
script/names.json, with every offset in "at".
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from scripts_data import BLOCK  # noqa: E402

TREE = ROOT / "work/disc/tree"
SCRIPT = ROOT / "script"
SP = "\u3000"
HEADER = re.compile(r"#(SS|SI|SM|SH|SP|ME|JS)_")
# Story lines no command leads to: the interpreter walks over them byte by byte ("#N" written without its "#").
DEAD_LINES = {"09:02ae8"}

# ---- program strings. Offsets are file offsets in the dump named by rom.sha1. ----
# pool: every NUL-terminated string in [start, end) that holds full-width text. field: fixed records.
POOLS = {
    "BATTLE": [  # (start, end, box)
        (0x0BE0, 0x0BEC, "menu"),
        (0x1130, 0x1158, "msg"), (0x11B0, 0x11FC, "msg"), (0x1218, 0x123C, "msg"), (0x12E4, 0x1308, "msg"),
        (0x1AC4, 0x1AE4, "msg"), (0x1B54, 0x1B64, "msg"),
        (0x2630, 0x29F4, "objective"),
        (0x7560, 0x7590, "charname"),
        (0x75B8, 0x75F0, "msg"), (0x7694, 0x76D8, "shop"), (0x7708, 0x7738, "shop"), (0x7918, 0x7978, "shop"),
        (0x6BF68, 0x6C07C, "menu"), (0x6C090, 0x6C0BC, "charname"),
    ],
    "MCARD": [(0x0830, 0x0850, "mctitle"), (0x0938, 0x0B88, "mcard"), (0x0D4C, 0x0DD0, "mcard")],
    "VISUAL": [(0x1DAC, 0x1DE0, "speaker_match"), (0x2DE5C, 0x2DE8C, "speaker_match")],
    "FNTOUT": [(0x0800, 0x0C70, "debug")],
    "SLPM": [], "INIT": [],
}
# (start, count, stride, field size, box, cap)
FIELDS = {
    "BATTLE": [
        (0x1DF4, 29, 12, 12, "class", 11),
        (0x29F4, 219, 0x58, 0x58, "desc", 0x57),
        (0x4FDCC, 228, 0x3C, 16, "item", 15),
    ],
}
UNIT_NAMES = (0x4BC90, 0x4FDCC)  # 16-byte names (8 full-width characters) inside unit records of varying size
# VISUAL.EXE strings that are not NUL pools: a scene kept in the program, and the affection-change box.
VISUAL_FIXED = [  # (offset, bytes, box, rows of 16, prefix)
    (0x0A18, 98, "dlg", 3, ""), (0x0A7C, 8, "place", 0, "#L"), (0x0A88, 8, "name", 0, "#N"),
    *[(0x1C04 + i * 0x24, 32, "affection", 1, "") for i in range(6)],
    (0x1CDC, 96, "affection", 3, ""), (0x1D64, 32, "affection", 1, ""), (0x1D88, 32, "affection", 1, ""),
]
# The speaker names VISUAL compares "#N" names with must be translated as the name they match.
MATCHED = "speaker_match"


def program_path(name):
    return {"SLPM": "SLPM_867.77", "INIT": "INIT.EXE"}.get(name, f"BIN/{name}.EXE")


def split_rows(rows):
    """(jp, layout) of fixed rows: full-width space padding goes into layout."""
    cores, layout = [], []
    for row in rows:
        core = row.strip(SP)
        cores.append(core)
        layout.append([len(row) - len(row.lstrip(SP)) if core else 0, len(row)])
    while cores and not cores[-1]:
        cores.pop()
    return "\n".join(cores), layout


def encode(entry, text=None):
    """The bytes of entry's text (entry["jp"] unless given) as the game stores it."""
    text = entry["jp"] if text is None else text
    layout = entry.get("layout")
    if layout:
        rows = text.split("\n")
        rows += [""] * (len(layout) - len(rows))
        if len(rows) != len(layout):
            raise ValueError(f"{entry['id']}: {len(rows)} rows, the original has {len(layout)}")
        text = entry.get("sep", "\r\n").join((SP * lead + row).ljust(width, SP) for row, (lead, width) in zip(rows, layout))
    return (entry.get("prefix", "") + text + ("#K" if entry.get("k") else "")).encode("cp932")


def story(sc):
    """(entries of each block, names) from SC.ALL."""
    blocks, names = [], {}
    for b in range(len(sc) // BLOCK):
        block, entries = sc[b * BLOCK:(b + 1) * BLOCK], []
        scene = speaker = owner = None
        rows, at = [], 0

        def close():
            nonlocal rows
            if not rows:
                return
            off = rows[0][0]
            ident = f"{b:02d}:{off:05x}"
            if owner is None:
                if ident not in DEAD_LINES:
                    raise ValueError(f"{ident}: text that no command leads to")
            else:
                texts = [t for _, t in rows]
                k = texts[-1].endswith("#K")
                if k:
                    texts[-1] = texts[-1][:-2]
                jp, layout = split_rows(texts)
                e = {"id": ident, "box": owner[0], "off": b * BLOCK + off, "scene": scene, "speaker": speaker,
                     "jp": jp, "en": "", "layout": layout, "k": k}
                if owner[0] == "choice":
                    if len(rows) != owner[1]:
                        raise ValueError(f"{ident}: {len(rows)} options, the command says {owner[1]}")
                    e["speaker"] = None
                else:
                    e["voice"] = owner[1]
                entries.append(e)
            rows = []

        for line in block.rstrip(b"\0").split(b"\r\n"):
            off, at = at, at + len(line) + 2
            text = line.decode("cp932")
            if not text or text.startswith("//") or text.startswith("#"):
                close()
                if text.startswith("//") or not text:
                    continue
                cmd = text[:2]
                if HEADER.match(text):
                    scene, speaker, owner = text, None, None
                elif cmd == "#T":
                    owner = ("dlg", text[2:6])
                elif cmd == "#Q":
                    owner = ("choice", int(text[5]))  # #Qk00n: n options (the interpreter reads this digit)
                elif cmd in ("#N", "#L"):
                    box = "name" if cmd == "#N" else "place"
                    jp = text[2:]
                    if box == "name":
                        speaker = jp
                    entry = names.setdefault((box, jp), {
                        "id": f"{box}:{b:02d}:{off:05x}", "box": box, "jp": jp, "en": "", "prefix": cmd, "at": []})
                    entry["at"].append(b * BLOCK + off)
                    owner = None
                elif cmd != "#X":  # #X sits between #T and its text
                    owner = None
                continue
            rows.append((off, text))
            if text.endswith("#K"):
                close()
                owner = None
        close()
        blocks.append(entries)
    return blocks, list(names.values())


def string_entry(prog, data, off, raw, box, cap):
    sep = "\n"
    jp, layout = split_rows(raw.decode("cp932").split(sep))
    return {"id": f"{prog.lower()}:{off:05x}", "box": box, "off": off, "jp": jp, "en": "", "layout": layout,
            "sep": sep, "cap": cap}


def program(name, data):
    """Entries of one program, in file order."""
    out = []
    for start, end, box in POOLS.get(name, []):
        off = start
        while off < end:
            nul = data.index(b"\0", off)
            raw = data[off:nul]
            if any(b >= 0x81 for b in raw):
                nxt = nul
                while data[nxt] == 0:
                    nxt += 1
                cap = min(nxt - off - 1, (len(raw) + 4) // 4 * 4 - 1)
                out.append(string_entry(name, data, off, raw, box, cap))
            off = nul + 1
    for start, count, stride, size, box, cap in FIELDS.get(name, []):
        for i in range(count):
            off = start + i * stride
            raw = data[off:off + size].split(b"\0")[0]
            if raw:
                out.append(string_entry(name, data, off, raw, box, cap))
    if name == "BATTLE":
        off, end = UNIT_NAMES
        while off < end:
            raw = data[off:off + 16]
            try:
                text = raw.decode("cp932")
            except UnicodeDecodeError:
                text = ""
            if len(text) == 8 and all(c >= SP for c in text) and text.strip(SP):
                out.append(string_entry(name, data, off, raw, "unit", 16))
                off += 16
            else:
                off += 4
    if name == "VISUAL":
        for off, size, box, nrows, prefix in VISUAL_FIXED:
            text = data[off:off + size].decode("cp932")[len(prefix):]
            e = {"id": f"visual:{off:05x}", "box": box, "off": off, "jp": text, "en": "", "cap": size}
            if prefix:
                e["prefix"] = prefix
            if nrows:
                if text.endswith("#K"):
                    text, e["k"] = text[:-2], True
                if len(text) != 16 * nrows:
                    raise ValueError(f"visual:{off:05x}: {len(text)} characters")
                e["jp"], e["layout"] = split_rows([text[i:i + 16] for i in range(0, len(text), 16)])
                e["sep"] = ""
            out.append(e)
    return sorted(out, key=lambda e: e["off"])


def extract(tree=TREE):
    """{script file (relative to script/): (disc file, entries)}."""
    sc = (tree / "BIN/SC.ALL").read_bytes()
    blocks, names = story(sc)
    out = {f"story/b{b:02d}.json": ("BIN/SC.ALL", entries) for b, entries in enumerate(blocks)}
    out["names.json"] = ("BIN/SC.ALL", names)
    for name in ("BATTLE", "MCARD", "VISUAL", "FNTOUT"):
        entries = program(name, (tree / program_path(name)).read_bytes())
        if name == "VISUAL":
            by_name = {e["jp"]: e["id"] for e in names if e["box"] == "name"}
            for e in entries:
                if e["box"] == MATCHED and e["jp"] in by_name:
                    e["dup"] = by_name[e["jp"]]
        out[f"{name.lower()}.json"] = (program_path(name), entries)
    return out


def places(entry):
    """File offsets holding entry's text."""
    return entry["at"] if "at" in entry else [entry["off"]]


def write(force=False):
    files = extract()
    existing = [p for p in files if (SCRIPT / p).is_file()]
    if existing and not force:
        sys.exit(f"script/{existing[0]} exists: use --force (keeps the English of every id)")
    english = {}
    for rel in existing:
        for e in json.loads((SCRIPT / rel).read_text(encoding="utf-8"))["entries"]:
            if e.get("en"):
                english[e["id"]] = (e["jp"], e["en"])
    total = 0
    for rel, (disc_file, entries) in files.items():
        for e in entries:
            if e["id"] in english:
                jp, en = english.pop(e["id"])
                if jp != e["jp"]:
                    sys.exit(f"{e['id']}: the Japanese changed; move its English by hand first")
                e["en"] = en
        path = SCRIPT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"file": disc_file, "entries": entries}, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8", newline="\n")
        total += len(entries)
    if english:
        sys.exit(f"ids gone, English not carried over: {', '.join(sorted(english)[:5])}")
    keep = SCRIPT / "keep_jp.txt"
    if not keep.is_file():
        keep.write_text("".join(f"{e['id']} FNTOUT is a debug screen nothing loads (docs/re/disc.md)\n"
                                for e in files["fntout.json"][1]), encoding="utf-8", newline="\n")
    print(f"{total} entries in {len(files)} files")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract"])
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    write(a.force)


if __name__ == "__main__":
    main()
