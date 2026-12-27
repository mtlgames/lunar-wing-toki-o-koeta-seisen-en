"""Phase 4: script/ holds every string of the original disc, and encodes back to the same bytes."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build
import textmap
from scripts_data import BLOCK

# Japanese-looking bytes that are not text: the font library's kana table (seen twice in some programs).
NOT_TEXT = re.compile("[ｂｑあけだはまろ７ェザヅフャヲΓΣβρ]")
# Kana outside the extracted strings that is not text either, as (file, offset).
NOISE = {("BIN/FNTOUT.EXE", 0xD0B9), ("BIN/FNTOUT.EXE", 0xD27B)}  # glyph bitmaps


@pytest.fixture(scope="module")
def tree():
    if not build.CUE.is_file():
        pytest.skip("no dump in rom/")
    build.unpack()
    return textmap.TREE


@pytest.fixture(scope="module")
def script():
    """{script file: (disc file, entries)} as committed."""
    out = {}
    for path in sorted(textmap.SCRIPT.rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        out[path.relative_to(textmap.SCRIPT).as_posix()] = (doc["file"], doc["entries"])
    return out


def spans(script):
    """{disc file: [(offset, end, id)]} of every extracted string."""
    out = {}
    for disc_file, entries in script.values():
        for e in entries:
            size = len(textmap.encode(e))
            out.setdefault(disc_file, []).extend((off, off + size, e["id"]) for off in textmap.places(e))
    return out


def test_script_is_current(tree, script):
    fresh = textmap.extract(tree)
    assert sorted(script) == sorted(fresh)
    for rel, (disc_file, entries) in fresh.items():
        assert script[rel][0] == disc_file, rel
        assert [{**e, "en": ""} for e in script[rel][1]] == entries, f"{rel}: run tools/textmap.py extract --force"


def test_ids_are_unique(script):
    ids = [e["id"] for _, entries in script.values() for e in entries]
    assert len(ids) == len(set(ids))


def test_roundtrip(tree, script):
    """encode(decode(bytes)) == bytes for every string at every place it stands."""
    data = {}
    for disc_file, entries in script.values():
        raw = data.setdefault(disc_file, (tree / disc_file).read_bytes())
        for e in entries:
            want = textmap.encode(e)
            for off in textmap.places(e):
                assert raw[off:off + len(want)] == want, e["id"]


def test_no_overlap(script):
    for disc_file, found in spans(script).items():
        found.sort()
        for (_, end, a), (start, _, b) in zip(found, found[1:]):
            assert end <= start, f"{disc_file}: {a} overlaps {b}"


def test_story_coverage(tree, script):
    """Every story line that is not a command or a comment is inside an extracted string; so is every name."""
    sc = (tree / "BIN/SC.ALL").read_bytes()
    covered = sorted(spans(script)["BIN/SC.ALL"])
    inside = bytearray(len(sc))
    for start, end, _ in covered:
        inside[start:end] = b"\1" * (end - start)
    missed = []
    for b in range(len(sc) // BLOCK):
        block = sc[b * BLOCK:(b + 1) * BLOCK]
        text = block.rstrip(b"\0")
        assert b"\0" not in text, f"block {b}: text after the padding starts"
        at = 0
        for line in text.split(b"\r\n"):
            off, at = at, at + len(line) + 2
            ident = f"{b:02d}:{off:05x}"
            # #N and #L carry text; other commands do not (the #T handler ignores what follows its number).
            if not line or line.startswith(b"//") or (line.startswith(b"#") and line[:2] not in (b"#N", b"#L")):
                continue
            if ident not in textmap.DEAD_LINES and not all(inside[b * BLOCK + off:b * BLOCK + off + len(line)]):
                missed.append(ident)
    assert not missed, missed[:10]


def japanese_runs(data):
    """(offset, text) of each run of kana and common kanji that holds at least two kana."""
    i, size = 0, len(data)
    while i < size - 1:
        j, text = i, ""
        while j < size - 1 and (0x81 <= data[j] <= 0x84 or 0x88 <= data[j] <= 0x98):
            try:
                char = data[j:j + 2].decode("cp932")
            except UnicodeDecodeError:
                break
            if not ("　" <= char <= "ヿ" or "一" <= char <= "鿿" or "！" <= char <= "｝"):
                break
            text, j = text + char, j + 2
        if len(re.findall("[ぁ-ヺ]", text)) >= 2 and len(text) >= 3:
            yield i, text
            i = j
        else:
            i += 1


def test_program_coverage(tree, script):
    """No kana left in any program outside the extracted strings."""
    found = spans(script)
    missed = []
    for path in sorted(tree.glob("BIN/*.EXE")) + [tree / "SLPM_867.77", tree / "INIT.EXE"]:
        disc_file = path.relative_to(tree).as_posix()
        data = path.read_bytes()
        inside = bytearray(len(data))
        for start, end, _ in found.get(disc_file, []):
            inside[start:end] = b"\1" * (end - start)
        for off, text in japanese_runs(data):
            if not inside[off] and not NOT_TEXT.search(text) and (disc_file, off) not in NOISE:
                missed.append(f"{disc_file} {off:#x} {text[:20]}")
    assert not missed, f"{len(missed)}: {missed[:20]}"


def test_encode_rejects_extra_rows():
    entry = {"id": "x", "jp": "a", "layout": [[0, 16]]}
    with pytest.raises(ValueError):
        textmap.encode(entry, "a\nb")
