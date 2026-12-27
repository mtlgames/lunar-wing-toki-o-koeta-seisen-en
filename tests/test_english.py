"""English insertion (tools/english.py): shared letter cells, story pages, moved strings."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import english
import letters
import marker
import textmap


def test_slots_unused():
    """A slot's glyph is replaced, so no English may type its character."""
    used = {c for _, e in english.entries() for c in e["en"]}
    assert not used & set(letters.SLOTS)


def test_shared_name():
    assert english.shared("Knight Tricholoma") == "K`ght T|choloma"
    e = dict(box="unit", id="x", en="Spellblade Alicia", layout=[[0, 8]])
    assert len(english.encode(e)) == 16


def test_extra_page():
    e = dict(box="dlg", id="x", scene="#SS_01", layout=[[0, 16]] * 2, k=True, en="one[p]two")
    # Always three rows: the game would leave the third row of the box before on screen.
    rows = lambda word: b"\r\n".join(marker.pair(row.ljust(32)) for row in (word, "", ""))
    assert english.encode(e) == rows("one") + b"#K\r\n#T0000\r\n" + rows("two") + b"#K"


def test_references():
    address = 0x8001d004
    data = struct.pack("<4I", 0x3c048002, 0x2484d004, address, 0x3c028001)
    assert english.references(data, address) == [("word", 8), ("addiu", 4)]


@pytest.fixture(scope="module")
def inserted():
    if not build.CUE.exists() or not (ROOT / "tools/armips/armips.exe").exists():
        pytest.skip("requires the dump and armips")
    build.unpack()
    return english.insert()


def test_insert(inserted):
    files, moved = inserted
    slpm = files["SLPM_867.77"]
    assert len(slpm) == letters.STRINGS_END - 0x80011000 + 0x800
    at = letters.STRINGS - 0x80011000 + 0x800
    assert slpm[at:at + len(moved.blob)] == moved.blob
    assert len(files["BIN/SC.ALL"]) == 16 * textmap.BLOCK
    # Every moved string is where its id's pointer now leads.
    for ident, address in moved.ids.items():
        raw = slpm[address - 0x80011000 + 0x800:].split(b"\0")[0]
        assert raw, ident
    battle = files["BIN/BATTLE.EXE"]
    assert marker.pair("[Water]") in moved.blob
    assert struct.unpack_from("<I", battle, english.ELEMENT_X)[0] == 0x240600e8
