"""The dump in rom/ is the one rom.sha1 lists, and the emulator has this repo's settings; skipped on a bare clone."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom


def test_dump():
    if not any((ROOT / "rom").glob("*.bin")):
        pytest.skip("no dump in rom/")
    check_rom.check()


def test_emulator_settings():
    """Without 8Megs PCSX-Redux corrupts its own heap at the opening movie (docs/skill-gotchas.md)."""
    if not (ROOT / "tools/pcsx").is_dir():
        pytest.skip("no emulator in tools/pcsx")
    want = json.loads((ROOT / "tools/emu-config/pcsx.json").read_text(encoding="utf-8"))
    path = ROOT / "tools/pcsx/pcsx.json"
    assert path.is_file(), "copy tools/emu-config/pcsx.json to tools/pcsx/"
    have = json.loads(path.read_text(encoding="utf-8"))
    assert have["emulator"]["8Megs"] == want["emulator"]["8Megs"]
