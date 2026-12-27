"""Smoke test the English disc, then cold boot it into the grid scenes of the marker tour.

    python -X utf8 tools/tour.py      # shots and logs in work/qa/tour/

Fails when a scene is not reached, a shot is blank, or the game writes over the text the build keeps in RAM.
"""
import sys
from pathlib import Path

import marker

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / "build/lunar_wing_en.bin"
OUT = ROOT / "work/qa/tour"


def main():
    marker.run("emu.py", IMAGE.with_suffix(".cue"), "--out", OUT / "smoke", "--route", "tools/routes/boot.txt",
               "--smoke")
    marker.tour(IMAGE, OUT, stress=False, extra=["tools/debug/ram.lua"])
    bad = []
    for log in sorted(OUT.glob("*/log.txt")):
        if log.parent.name == "smoke":
            continue
        text = log.read_text(encoding="utf-8", errors="replace")
        if "RAM_KEPT" not in text or "RAM_CHANGED" in text:
            bad.append(log.parent.name)
    print(f"tour: text in RAM overwritten or not watched in {bad}" if bad else "tour: ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
