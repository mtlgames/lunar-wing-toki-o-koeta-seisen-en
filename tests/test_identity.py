"""Phase 3: unpacking the disc and packing it again with no edits gives the dump back, byte for byte."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build

pytestmark = pytest.mark.skipif(not build.CUE.is_file() or not build.MKPSXISO.is_dir(),
                                reason="needs the dump in rom/ and mkpsxiso in tools/")


def test_identity():
    build.check_rom.check()
    out = ROOT / "build/identity.bin"
    build.pack({}, out)
    assert build.differences(out) == []


def test_differences_sees_one_changed_byte(tmp_path):
    """The comparison is not vacuous: one flipped byte in a copy names its sector."""
    data = bytearray(build.CUE.with_suffix(".bin").read_bytes())
    data[5 * build.SECTOR + 100] ^= 0xFF
    copy = tmp_path / "copy.bin"
    copy.write_bytes(data)
    assert build.differences(copy) == [5]


def test_replaced_file_reaches_the_image():
    """A file handed to pack() is the one on the disc, at its old length, so only its own sectors change."""
    build.unpack()
    name = "BIN/SC.ALL"
    text = bytearray((ROOT / "work/disc/tree" / name).read_bytes())
    at = text.index(b"#SS_01")
    text[at:at + 6] = b"#ss_01"
    out = ROOT / "build/replaced.bin"
    try:
        build.pack({name: bytes(text)}, out)
        bad = build.differences(out)
        assert len(bad) == 1, bad[:20]
        assert (ROOT / "work/disc/tree" / name).read_bytes() != bytes(text)  # the tree stays original
    finally:
        out.unlink(missing_ok=True)
        out.with_suffix(".cue").unlink(missing_ok=True)
