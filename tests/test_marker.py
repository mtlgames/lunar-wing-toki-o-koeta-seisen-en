"""Half-width encoding, limits and the three glyph lookup hooks."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import letters
import marker
import textmap


def test_printable():
    for small in (False, True):
        font = letters.font(small)
        cells = [font[i:i+16] for i in range(0, len(font), 16)]
        assert len(set(map(bytes, cells))) == len(cells) == 95
        assert not any(cells[0])
        for cell in cells:
            assert not any(cell[11 if small else 15:])
            assert all(b < 32 if small else b & 3 == 0 for b in cell)
    assert marker.pair("A") == bytes((0xc1, 0xa0))
    assert marker.program("~c888A%d\nB") == b"~c888\xc1\xa0%d\n\xc2\xa0"
    with pytest.raises(ValueError):
        marker.pair("Ā")


def test_fixed_grid():
    e = dict(box="choice", layout=[[0, 10]] * 2, k=True, id="sample")
    assert marker.encode(e, "No\nYes") == marker.pair("No".ljust(20)) + b"\r\n" + marker.pair("Yes".ljust(20)) + b"#K"
    for bad in ("One\nTwo\nThree", "X"*21):
        with pytest.raises(ValueError):
            marker.encode(e, bad)


@pytest.fixture(scope="module")
def spike():
    if not build.CUE.exists() or not (ROOT / "tools/armips/armips.exe").exists():
        pytest.skip("requires the dump and armips")
    build.unpack()
    return marker.marked()


def test_complete(spike):
    files, records = spike
    assert len({e["id"] for e, _, _ in records}) == len(records) == 6245
    assert b"[00:0003e]" not in files["BIN/SC.ALL"]
    assert marker.pair("[00:0003e]") in files["BIN/SC.ALL"]
    assert len(files["BIN/SC.ALL"]) == 16 * textmap.BLOCK
    by_id = {e["id"]: text for e, _, text in records}
    for e, _, text in records:
        if "dup" in e:
            assert text == by_id[e["dup"]]
        if e["box"] in ("desc", "dlg", "choice"):
            assert len(text.splitlines()) == len(e["layout"])


def test_assembled_pairs(spike, tmp_path):
    # Unicorn's Windows VM setup triggers pytest's fault handler even on success.
    # Isolate the native library and require a clean child process exit.
    pytest.importorskip("unicorn")
    image = tmp_path / "resident.exe"
    image.write_bytes(spike[0]["SLPM_867.77"])
    subprocess.run([sys.executable, "-X", "utf8", __file__, image], check=True)


def run_hooks(image):
    import unicorn as uc
    from unicorn.mips_const import UC_MIPS_REG_A0, UC_MIPS_REG_RA, UC_MIPS_REG_PC, UC_MIPS_REG_V0
    cpu = uc.Uc(uc.UC_ARCH_MIPS, uc.UC_MODE_MIPS32)
    cpu.mem_map(0x10000, 0x40000)
    cpu.mem_write(0x11000, image.read_bytes()[2048:])
    stop = 0x80010000
    cpu.reg_write(UC_MIPS_REG_RA, stop)
    for pc, fallback in [(0x8001c000, 0x8002a044), (0x8001c020, 0x80028854), (0x8001c040, 0x8004572c)]:
        small = pc == 0x8001c040
        order = "little" if small else "big"
        cpu.reg_write(UC_MIPS_REG_A0, int.from_bytes(b"\x81\x40", order))
        cpu.emu_start(pc, fallback, count=16)
        assert cpu.reg_read(UC_MIPS_REG_PC) == fallback
        font = letters.font(small)
        for a, b in [(0, 94), (94, 0), (45, 65), (3, 87)]:
            cpu.reg_write(UC_MIPS_REG_A0, int.from_bytes(bytes([a+160, b+160]), order))
            cpu.emu_start(pc, stop, count=256)
            assert cpu.reg_read(UC_MIPS_REG_PC) == stop
            assert cpu.reg_read(UC_MIPS_REG_V0) == 0x8001ce00
            for i in range(11 if small else 15):
                x, y = font[a*16+i], font[b*16+i]
                row = cpu.mem_read(0x1ce00+2*i, 2)
                assert row == ((x | y << 6).to_bytes(2, "little") if small else bytes((x, y)))


if __name__ == "__main__":
    run_hooks(Path(sys.argv[1]))
