"""The phase 8 tours' offline parts: what they accept as not shown, and where their routes start."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import english  # noqa: E402
import qa_battle  # noqa: E402
import qa_story  # noqa: E402


def test_unshown_texts_exist_and_have_a_reason():
    ids = {e["id"] for _, e in english.entries()}
    waived = qa_story.waived()
    assert waived
    for id_, reason in waived.items():
        assert re.sub(r"^name:", "", id_) in ids or id_ in ids, f"{id_} is no text of the script"
        assert reason.strip(), id_


def test_routes_start_at_known_scenes():
    names = {line.split("\t")[0] for line in
             (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines() if not line.startswith("#")}
    steps = {f"s_{step:x}" for step in range(0xA8)}
    assert {route[0] for route in qa_battle.MENUS.values()} <= names | steps


def test_a_changed_box_differs():
    """The letter check sees one wrong letter: two different texts never draw the same picture."""
    a, b = (qa_story.texture([row], 32, 3) for row in ("Sphere of Light", "Sphere of Night"))
    assert a.tobytes() != b.tobytes()
