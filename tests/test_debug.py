"""The debug tool's offline parts: the save editor and the scene list."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/debug"))
import gen_scenes  # noqa: E402
import save  # noqa: E402


def card():
    data = bytearray(131072)
    data[128] = 0x51
    data[138:150] = b"BISLPM-86777"
    return data


def test_patch_writes_only_the_named_fields():
    data = card()
    save.patch(data, ["step=0x2a", "money=999999", "u8:0x14a=1"])
    state = save.BLOCK + save.STATE_AT
    assert data[state + 0x1AE:state + 0x1B0] == b"\x2a\x00"
    assert data[state + 0x198:state + 0x19C] == (999999).to_bytes(4, "little")
    assert data[state + 0x14A] == 1
    assert sum(a != b for a, b in zip(data, card())) == 5


def test_card_without_a_save_is_refused():
    with pytest.raises(SystemExit):
        save.patch(bytearray(131072), ["money=1"])


@pytest.mark.skipif(not (ROOT / "work/disc/tree").is_dir(), reason="disc not unpacked")
def test_scene_list_is_current():
    names = [line.split("\t")[0] for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()]
    expected = ([f"v_{sid}" for sid, _ in gen_scenes.story_scenes()]
                + [f"s_{step:x}" for step, _ in gen_scenes.flow_steps()] + list(gen_scenes.EXTRA))
    assert names[1:] == expected
