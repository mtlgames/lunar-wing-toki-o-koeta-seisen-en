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
import textmap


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


def test_memory_card_width():
    """The Memory Card's name takes 12 cells once encoded, and a sentence around it must still fit 32."""
    e = next(e for p, e in english.entries() if e["id"] == "mcard:00ae8")
    with pytest.raises(ValueError):
        english.encode(dict(e, en="The %1 isn't formatted."))
