"""Lay English out in the game's boxes: how wide and how many rows each entry may take, and the rows it becomes.

The script keeps English as authored text: "\\n" (backslash n) is a hard line break and "[p]" starts an extra page of a
story message; everything else is wrapped here, by batches.py check now and by the build in phase 7.
Widths are half cells (docs/boxes.tsv, docs/re/markers.md). Limits are what the window shows, not the bytes the
original string has room for: a program string longer than its `cap` has to move (needs_move).
"""
import re

PAGE, NEWLINE = "[p]", "\\n"
MAX_PAGES = 3
# Affection box: the game inserts the points at a fixed offset of the first row.
AFFECTION = {0x1C04: 26, 0x1C28: 20, 0x1C4C: 20, 0x1C70: 18, 0x1C94: 22, 0x1CB8: 20}
# 16-byte fields with fixed records: narrow letters may share a cell. The phase 7 build draws these pairs in the six
# ASCII slots English never uses, only in strings that need them.
SHARED = ("ll", "li", "il", "ti", "l ", "ri")
WIDTH = {"dlg": 32, "choice": 20, "name": 14, "place": 14, "affection": 32, "charname": 16, "unit": 16,
         "objective": 32, "class": 10, "item": 16, "desc": 28, "shop": 16, "msg": 34, "mctitle": 15}
SINGLE = {  # strings whose window differs from their group's: battle.json, mcard.json and visual.json ids
    "battle:00be0": 10, "battle:6bf74": 4, "battle:6bfa8": 4,          # equipment footer, empty slots
    "battle:6c050": 5, "battle:6c054": 5, "battle:6c058": 5, "battle:6c05c": 5, "battle:6c060": 5, "battle:6c064": 5,
    "battle:6c068": 5,                                                  # elements: phase 7 widens the tag to 9 cells
    "battle:6c018": 14, "battle:6c020": 14, "battle:6c028": 14,         # system commands beside the toggles
    "battle:6c008": 6, "battle:6c010": 6,
    "battle:07918": 34, "battle:0793c": 34, "battle:07950": 34, "battle:07964": 34,  # shop messages, not its menu
    "battle:07708": 22, "mcard:00948": 4, "mcard:00950": 6, "mcard:00958": 22, "mcard:00970": 22,
    "visual:00a7c": 6, "visual:00a88": 6,
}
MOVABLE = {"menu", "msg", "shop", "objective", "charname", "mcard", "speaker_match"}  # reached through pointers
CODES = re.compile(r"~c(?:%s|444|888)")


def budget(entry):
    """(half cells per row, rows, pages) of an entry's window; pages > 1 only for story messages."""
    box, rows = entry["box"], len(entry.get("layout") or [0])
    width = SINGLE.get(entry["id"]) or WIDTH.get(box, 32)
    if box == "affection" and entry["off"] in AFFECTION:
        width = AFFECTION[entry["off"]]
    return width, rows, MAX_PAGES if box == "dlg" and "scene" in entry else 1


def cells(text, entry):
    """Half cells text takes when drawn, with the widest value in place of each conversion."""
    text = CODES.sub("", text)
    if entry["box"] == "mcard":
        text = text.replace("%1", "Memory Card").replace("%s", "Memory Card Slot 1")
    text = text.replace("%d", "9999" if entry["box"] != "menu" else "99").replace("%s", "")
    if entry["box"] in ("unit", "item") and len(text) > budget(entry)[0]:
        text = share(text)
    return len(text)


def share(text):
    """Text with each shared pair drawn in one cell, as one placeholder character."""
    for n, pair in enumerate(SHARED):
        text = text.replace(pair, chr(1 + n))
    return text


def wrap(text, width):
    rows, row = [], ""
    for word in text.split(" "):
        if row and len(row) + 1 + len(word) > width:
            rows.append(row)
            row = word
        else:
            row = f"{row} {word}" if row else word
    return rows + [row]


def pages(entry, en):
    """[[row, ...], ...]: the pages of an entry as drawn. Only messages and descriptions wrap by themselves."""
    width = budget(entry)[0]
    flow = entry["box"] in ("dlg", "desc") or entry["box"] == "affection" and len(entry["layout"]) > 1
    return [[row for part in page.strip().split(NEWLINE) for row in (wrap(part.strip(), width) if flow else [part])]
            for page in en.split(PAGE)]


def problems(entry, en):
    width, rows, most = budget(entry)
    laid = pages(entry, en)
    out = []
    if len(laid) > most:
        out.append(f"{len(laid)} pages, at most {most}")
    for n, page in enumerate(laid, 1):
        at = f"page {n}: " if len(laid) > 1 else ""
        if not any(page):
            out.append(f"{at}empty page")
        if over := [row for row in page if cells(row, entry) > width]:
            out.append(f"{at}over {width} per row: {over[0]!r}")
        if len(page) > rows:
            out.append(f"{at}{len(page)} rows of {width}, the box holds {rows}")
    return out


def needs_move(entry, en):
    """A program string whose English is longer than its place in the file."""
    size = sum(len(row) + len(row) % 2 for row in en.split(NEWLINE)) + en.count(NEWLINE)
    return entry["box"] in MOVABLE and "cap" in entry and size > entry["cap"]
