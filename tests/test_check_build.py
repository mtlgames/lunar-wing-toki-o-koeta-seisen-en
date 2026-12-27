"""The disc check (tools/check_build.py) must reject damage it once let through (phase 7 review)."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import check_build
import english
import mdec
import opening
import textmap
from skill import SCRIPTS

sys.path.append(str(SCRIPTS))
import boxes


@pytest.fixture(scope="module")
def files():
    if not build.CUE.exists() or not (ROOT / "tools/armips/armips.exe").exists():
        pytest.skip("requires the dump and armips")
    build.unpack()
    return english.insert()[0]


def damaged(files, path, change):
    """built(path) for the inserted files, with change(bytearray) applied to one of them."""
    data = bytearray(files.get(path) or check_build.original(path))
    change(data)
    return lambda p: bytes(data) if p == path else bytes(files.get(p) or check_build.original(p))


def test_clean(files):
    built = damaged(files, "BIN/SC.ALL", lambda data: None)
    assert check_build.programs(built) == []
    assert check_build.story(built) == []


@pytest.mark.parametrize("path, at", [
    ("BIN/BATTLE.EXE", 0x4bca0),   # the byte after a 16-byte unit name
    ("BIN/MCARD.EXE", 0x822f),     # the opcode of a moved string's pointer load
    ("SLPM_867.77", 0x9055),       # the zero-filled gap before the hook code
])
def test_stray_byte(files, path, at):
    def flip(data):
        data[at] ^= 1
    assert check_build.programs(damaged(files, path, flip))


def test_lost_page_break(files):
    def drop(data):
        cut = b"#K\r\n#T0000\r\n"
        assert data[0x118:0x118 + len(cut)] == cut
        block = data[:textmap.BLOCK]
        del block[0x118:0x118 + len(cut)]
        data[:textmap.BLOCK] = block + bytes(len(cut))
    assert check_build.story(damaged(files, "BIN/SC.ALL", drop))


def test_reader_left_behind(files):
    """A pointer that still leads to the Japanese."""
    old = check_build.original("BIN/BATTLE.EXE")
    e = next(e for p, e in english.entries() if e["id"] == "battle:07964")
    address = check_build.base_of(old) + e["off"]

    def restore(data):
        struct.pack_into("<H", data, 0x1dbe8, address & 0xffff)
    bad = check_build.programs(damaged(files, "BIN/BATTLE.EXE", restore))
    assert any("old addresses" in line for line in bad)


@pytest.fixture(scope="module")
def title(files):
    """(the original opening movie, the redrawn one, its title frames)"""
    path = opening.DISC_PATH
    intended, text, redrawn = check_build.redraw(path)
    return check_build.original(path), intended, text, redrawn


def test_clean_movie(title):
    dump, intended, text, redrawn = title
    assert check_build.movie("op", dump, intended, intended, text, redrawn) == []


def test_japanese_title_frames(title):
    """Part of the title put back: the movie still changes, but it is not the redraw."""
    dump, intended, text, redrawn = title
    built = bytearray(intended)
    frames = mdec.frames(dump)
    for n in range(79, 185):
        for i in frames[n]["sectors"]:
            built[i * mdec.SECTOR:(i + 1) * mdec.SECTOR] = dump[i * mdec.SECTOR:(i + 1) * mdec.SECTOR]
    bad = check_build.movie("op", dump, bytes(built), intended, text, redrawn)
    assert any("intended redraw" in line for line in bad) and any("original" in line for line in bad)


def test_damaged_frame_header(title):
    """The sector magic of frame 120, also when the redraw tool itself wrote it."""
    dump, intended, text, redrawn = title
    at = 0x2A6AC8
    assert intended[at:at + 4] == mdec.MAGIC and at // mdec.SECTOR in mdec.frames(dump)[120]["sectors"]
    built = intended[:at] + b"\x61" + intended[at + 1:]
    assert check_build.movie("op", dump, built, intended, text, redrawn)
    assert any("header" in line for line in check_build.movie("op", dump, built, built, text, redrawn))


def test_box_widths(files):
    """Every final English line fits its box; boxes.py also wants each box's shot, which needs the emulator."""
    rows = check_build.box_rows()
    table = boxes.read_tsv(ROOT / "docs/boxes.tsv", 4)
    assert [said for said in boxes.problems(rows, table, ROOT) if "no shot file" not in said] == []
    tag, = [en for ident, _, _, en in rows if ident == english.ELEMENT_TAG]
    assert len(tag) == 8 and tag.startswith("[")


def test_memory_card_width():
    """The Memory Card's name is written out with no gap around it, and the sentence must fit 32 cells."""
    e = next(e for p, e in english.entries() if e["id"] == "mcard:00ae8")
    raw = english.encode(dict(e, en="The %1 isn't formatted."))
    assert bytes(b & 0x7f for b in raw) == b"The Memory Card isn't formatted."
    with pytest.raises(ValueError):
        english.encode(dict(e, en="This %1 isn't formatted."))
