"""Phase 1: the facts docs/re/ rests on still hold for this dump."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import scripts_data
import tim

TREE = ROOT / "work/disc/tree"
# Scenes the table lists but SC.ALL does not hold (leftovers in the original).
ABSENT = {b"#ME_NE01", b"#ME_NE02", b"#ME_PU01"}


@pytest.fixture(scope="module")
def tree():
    if not build.CUE.is_file():
        pytest.skip("no dump in rom/")
    build.unpack()
    return TREE


def test_docs_recorded():
    for name in ("text.md", "disc.md", "graphics.md"):
        assert (ROOT / "docs/re" / name).is_file(), name


def test_script_blocks_and_scene_table(tree):
    sc = (tree / "BIN/SC.ALL").read_bytes()
    blocks = scripts_data.blocks(sc)
    assert len(blocks) == 16 and len(sc) == 16 * scripts_data.BLOCK
    table = scripts_data.scene_table((tree / "BIN/VISUAL.EXE").read_bytes())
    assert len(table) == 460
    assert {n for n, b, _ in table if n + b"\r\n" not in blocks[b]} == ABSENT
    for block in blocks:
        block.rstrip(b"\0").decode("cp932")


def test_pac_directory(tree):
    for path in sorted((tree / "DATA/PACKAGE").glob("*.PAC")):
        data = path.read_bytes()
        entries = list(tim.pac_entries(data))
        assert entries, path.name
        for (_, off, size), (_, nxt, _) in zip(entries, entries[1:]):
            assert off + size <= nxt, path.name
        assert entries[-1][1] + entries[-1][2] <= len(data), path.name


def test_background_slots(tree):
    data = (tree / "BIN/BGALL.TIM").read_bytes()
    assert len(data) == 136 * tim.BG_SLOT
    for off in range(0, len(data), tim.BG_SLOT):
        parsed = tim.parse(data, off)
        want = (256, 120) if off == 134 * tim.BG_SLOT else (512, 480)
        assert parsed and (parsed["width"], parsed["height"]) == want, hex(off)


def test_bios_font_calls(tree):
    """The four executables that print text reach the BIOS kanji font through one B0:51 stub each."""
    stub = struct.pack("<3I", 0x240A00B0, 0x01400008, 0x24090051)
    have = sorted(p.name for p in (tree / "BIN").glob("*.EXE") if stub in p.read_bytes())
    assert have == ["BATTLE.EXE", "FNTOUT.EXE", "MCARD.EXE", "VISUAL.EXE"]
