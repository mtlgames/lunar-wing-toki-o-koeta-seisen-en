"""Phase 6 graphics: the movie codec gives back the original bits, and redrawn files keep their size and shape."""
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx
import mdec
import opening
import staffroll

pytestmark = pytest.mark.skipif(not staffroll.MOVIE.is_file(), reason="disc not unpacked")


@pytest.fixture(scope="module")
def movie():
    data = staffroll.MOVIE.read_bytes()
    return data, mdec.frames(data)


@pytest.mark.parametrize("number", [1, 400, 1700, 2276, 4811])
def test_codec_roundtrip(movie, number):
    data, frames = movie
    f = frames[number]
    raw = mdec.frame_data(data, f)
    q, end, blocks = mdec.parse(raw, f["w"], f["h"])
    again = mdec.assemble(q, end, [(dc, mdec.ac_bits(levels), levels) for dc, _, levels in blocks])
    assert raw.startswith(again) and len(again) == f["size"]
    buf = bytearray(data[:(max(f["sectors"]) + 1) * mdec.SECTOR])
    before = bytes(buf)
    mdec.put_frame(buf, f, again)
    assert buf == before


def test_luma_edit_leaves_other_blocks(movie):
    data, frames = movie
    q, end, blocks = mdec.parse(mdec.frame_data(data, frames[400]), 224, 80)
    Y, Cb, Cr = mdec.decode(blocks, q, 224, 80)
    Y[16:24, 32:40] = 50
    changed = np.zeros((10, 28), bool)
    changed[2, 4] = True
    raw = mdec.assemble(q, end, mdec.replace_luma(blocks, Y, changed, q, 224, 80))
    after = mdec.decode(mdec.parse(raw, 224, 80)[2], q, 224, 80)
    assert struct.unpack_from("<H", raw, 6)[0] == 3
    assert np.abs(after[0] - Y).max() < 1.5 and np.array_equal(after[1], Cb) and np.array_equal(after[2], Cr)


def test_chroma_edit_leaves_other_blocks(movie):
    data, frames = movie
    q, end, blocks = mdec.parse(mdec.frame_data(data, frames[400]), 224, 80)
    Y, Cb, Cr = mdec.decode(blocks, q, 224, 80)
    Cb[8:16, 16:24], Cr[8:16, 16:24] = 40, -30
    changed = np.zeros((5, 14), bool)
    changed[1, 2] = True
    raw = mdec.assemble(q, end, mdec.replace_chroma(blocks, Cb, Cr, changed, q, 224, 80))
    after = mdec.decode(mdec.parse(raw, 224, 80)[2], q, 224, 80)
    assert np.array_equal(after[0], Y) and np.abs(after[1] - Cb).max() < 1.5 and np.abs(after[2] - Cr).max() < 1.5


def test_opening_check_sees_the_japanese_title():
    """The original movie must fail the check that the English one has to pass."""
    data = opening.MOVIE.read_bytes()
    found = " ".join(opening.faults(data, data))
    assert "frame 120: Japanese upper line" in found and "frame 120: Japanese subtitle" in found
    assert "frame 187: light where the upper line was" in found and "frame 120: no English subtitle" in found


def test_staff_table_is_in_order():
    rows = staffroll.cards()
    last = 0
    for fade_in, first, held, fade_out, lines in rows:
        assert last < fade_in < first <= held < fade_out and 1 <= len(lines) <= 4
        last = fade_out


def test_redrawn_files_keep_their_shape():
    for path, data in gfx.edits().items():
        old = (gfx.TREE / path).read_bytes()
        assert len(data) == len(old) and data != old, path
    assert not gfx.problems
