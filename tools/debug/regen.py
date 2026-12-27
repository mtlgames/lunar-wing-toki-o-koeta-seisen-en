"""The debug tool's check (phase 2): reach every scene in scenes.tsv from a cold boot and load the edited saves.

    python -X utf8 tools/debug/regen.py [--rom build/lunar_wing_en.cue] [--jobs 10] [--fresh] [--keep-states]

Makes work/saves/base.mcd by saving in game if it is missing, edits it into the save cases, then runs the skill's
scene_states.py regen. Proof shots: work/states/scenes/<scene>.png. A full run takes about 25 minutes, so it
resumes: a scene already proven with the same ROM, warp script and scenes.tsv row is skipped (--fresh runs all).
The states (22 MB each, 12 GB in all) are emptied afterwards, leaving the file as the resume marker, unless
--keep-states. The save cases always run.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
WARP = "tools/debug/warp.lua"
SAVES = ROOT / "work/saves"
OUT = ROOT / "work/states/scenes"
# name -> save.py edits; every case resumes at world-map step 0x2a, which is what --sav-flag proves
CASES = {
    "case_money": ["step=0x2a", "money=999999"],
    "case_poor": ["step=0x2a", "money=0"],
}
# title > CONTINUE > slot 1 > yes
LOAD_ROUTE = "1300 -;6 start;500 -;6 start;500 -;6 down;30 -;6 circle;900 -;6 circle;600 -;6 circle;900 -"


def run(*args):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="rom/Lunar Wing - Toki o Koeta Seisen (Japan).cue")
    ap.add_argument("--jobs", type=int, default=min(10, max(1, (os.cpu_count() or 2) // 2)))
    ap.add_argument("--keep-states", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    a, rest = ap.parse_known_args()
    os.environ.setdefault("EMU_SLOTS", str(a.jobs))
    SAVES.mkdir(parents=True, exist_ok=True)
    base = SAVES / "base.mcd"
    if not base.is_file():
        out = ROOT / "work/qa/save_base"
        if run(SCRIPTS / "emu.py", a.rom, "--out", out, "--debugger", "--script", WARP, "--var", "SCENE='save'",
               "--frames", "3300"):
            return 1
        shutil.copy(out / "memcard1.mcd", base)
    for name, edits in CASES.items():
        if run("tools/debug/save.py", base, SAVES / f"{name}.mcd", *edits):
            return 1
    rc = run(SCRIPTS / "scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", a.rom, "--warp", WARP,
             "--out", OUT, "--jobs", a.jobs, "--debugger", "--sav-cases", (SAVES / "case_*.mcd").as_posix(),
             "--sav-route", LOAD_ROUTE, "--sav-flag", "800105ae=2a", *([] if a.fresh else ["--resume"]), *rest)
    if not a.keep_states:
        for state in glob.glob(str(OUT / "*.sstate")):
            if os.path.getsize(state):
                when = os.path.getmtime(state)
                open(state, "wb").close()
                os.utime(state, (when, when))
    return rc


if __name__ == "__main__":
    sys.exit(main())
