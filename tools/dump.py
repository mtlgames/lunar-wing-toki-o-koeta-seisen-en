"""Print the story script compactly, for reading: python -X utf8 tools/dump.py [--en] b00 b01 ... | --scenes | --names

One paragraph per speaker turn, messages split by " / ". --en shows the English (else the Japanese).
--scenes lists each block's scenes with entry and character counts; --names lists speaker and place names with counts.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def entries(rel):
    return json.loads((ROOT / "script" / rel).read_text(encoding="utf-8"))["entries"]


def dump(block, field):
    scene = speaker = 0
    for e in entries(f"story/{block}.json"):
        if e["scene"] != scene:
            scene, speaker = e["scene"], 0
            print(f"\n\n== {scene}", end="")
        if e["box"] == "choice":
            print("\n<choice> " + e[field].replace("\n", " | "), end="")
            speaker = 0
            continue
        if e["speaker"] != speaker:
            speaker = e["speaker"]
            print(f"\n[{speaker or '-'}] ", end="")
        else:
            print(" / ", end="")
        print(e[field].replace("\n", " " if field == "en" else ""), end="")
    print()


def main(argv):
    if "--scenes" in argv:
        for n in range(16):
            rows, count = entries(f"story/b{n:02d}.json"), {}
            for e in rows:
                c = count.setdefault(e["scene"], [0, 0])
                c[0] += 1
                c[1] += len(e["jp"].replace("\n", ""))
            print(f"b{n:02d} {len(rows)} entries, {sum(c[1] for c in count.values())} characters")
            print("  " + " ".join(f"{s}:{a}/{b}" for s, (a, b) in count.items()))
    elif "--names" in argv:
        for box in ("name", "place"):
            print(box, " ".join(f"{e['jp']}({len(e['at'])})" for e in entries("names.json") if e["box"] == box))
    else:
        field = "en" if "--en" in argv else "jp"
        for block in argv:
            if not block.startswith("--"):
                dump(block, field)


if __name__ == "__main__":
    main(sys.argv[1:])
