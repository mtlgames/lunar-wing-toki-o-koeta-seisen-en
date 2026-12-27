"""The phase 8 check: exit 0 only when the built English disc was seen, all of it, and every sheet has a current ok.

    python -X utf8 tools/check_qa.py

Side by side (a tour replays only runs whose text or code changed since, so this takes a minute when nothing did):
- smoke:   the disc boots past the title
- story:   qa_story.py: every message, choice, name and place was on screen, letter for letter
- battle:  qa_battle.py: so were the item, unit, class, objective, menu and Memory Card texts, with every graphics row
- verdict: qa_gate.py: each review sheet in work/qa/manifest.tsv has an ok newer than its last change, and
           docs/polish.md is ticked
- centred: the labels the game centres have the same margin left and right (inkbox.py)
- sheets:  the manifest holds the sheets of the current runs
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(SKILL) / "scripts"
QA = ROOT / "work/qa"
# Shot, ink colour, and the inside of each box whose label the game centres.
CENTRED = []


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    lines = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode == 0, "\n    ".join(lines[-2:] if r.returncode == 0 else lines[-15:])


def smoke():
    return run(SCRIPTS / "emu.py", "build/lunar_wing_en.cue", "--out", QA / "smoke", "--route",
               "tools/routes/boot.txt", "--smoke")


def centred():
    said = [run(SCRIPTS / "inkbox.py", QA / shot, *rects, "--tol", tol, *ink) for shot, ink, tol, rects in CENTRED]
    bad = [text for ok, text in said if not ok]
    return bool(said) and not bad, "\n    ".join(bad) or f"{sum(len(c[3]) for c in CENTRED)} labels"


def sheets():
    """Every sheet on disk is in the manifest and newer than the shots it shows."""
    listed = {line.split("\t")[1].replace("\\", "/") for line in
              (QA / "manifest.tsv").read_text(encoding="utf-8").splitlines() if line.count("\t") >= 2}
    left = []
    for name, raw in (("story", "story_tour"), ("battle", "battle_tour")):
        for line in (QA / f"sheets/{name}/index.tsv").read_text(encoding="utf-8").splitlines():
            sheet, _, shot = line.split("\t")[:3]
            path = QA / f"sheets/{name}/{sheet}.png"
            if not path.is_file() or not any(p.endswith(f"sheets/{name}/{sheet}.png") for p in listed):
                left.append(f"{name}/{sheet}")
            elif name == "battle" and (QA / raw / shot).stat().st_mtime > path.stat().st_mtime:
                left.append(f"{name}/{sheet} (older than its shots)")
    return not left, f"{len(listed)} sheets" if not left else f"make them again (--sheets): {sorted(set(left))[:10]}"


def main():
    parts = {
        "smoke": smoke,
        "story": lambda: run("tools/qa_story.py"),
        "battle": lambda: run("tools/qa_battle.py"),
        "verdict": lambda: run(SCRIPTS / "qa_gate.py", "check", QA / "manifest.tsv", QA / "verdicts", "--polish",
                               "docs/polish.md"),
        "centred": centred,
        "sheets": sheets,
    }
    failed = False
    with ThreadPoolExecutor(len(parts)) as pool:
        for name, (ok, said) in zip(parts, pool.map(lambda f: f(), parts.values())):
            print(f"{'ok  ' if ok else 'FAIL'} {name}: {said}", flush=True)
            failed |= not ok
    return failed


if __name__ == "__main__":
    sys.exit(main())
