"""The phase 6 check: exit 0 only when all text and graphics are in English and reviewed.

    python -X utf8 tools/check_translation.py

Six parts, run side by side (the two movies one after the other: each uses six processes, both at once ran out of memory):
- script:    every entry has English that passes the lint (batches.py lint)
- accuracy:  the batch reviewer compared every entry with its Japanese (batches.py coverage)
- story:     the chapter files hold the current script, and each has a current ok/fixed verdict (qa_gate.py check)
- graphics:  gfx.py draws G1-G10 with no problem
- movies:    staffroll.py draws G11 and opening.py G12, changing only the frames that hold text; the finished opening
             is read back: no Japanese line left in the still title or the flight, the English one there
- survey:    every G row of docs/re/graphics.md says "redrawn" or "kept Japanese"
"""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    lines = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode == 0, "\n    ".join(lines[-1:] if r.returncode == 0 else lines[-15:])


def story():
    with tempfile.TemporaryDirectory() as fresh:
        ok, said = run("tools/batches.py", "chapters", "--out", fresh)
        if not ok:
            return ok, said
        now = {p.name: p.read_bytes() for p in Path(fresh).glob("*.txt")}
    reviewed = {p.name: p.read_bytes() for p in (STORY / "chapters").glob("*.txt")}
    old = sorted(n for n in now.keys() | reviewed.keys() if now.get(n) != reviewed.get(n))
    if old:
        return False, f"text changed since its review (chapters, qa_gate init, review.py story): {old}"
    return run(Path(SKILL) / "scripts/qa_gate.py", "check", STORY / "manifest.tsv", STORY / "verdicts")


def movies():
    results = [run(f"tools/{name}.py", "--check") for name in ("staffroll", "opening")]
    return all(ok for ok, _ in results), "; ".join(said for _, said in results)


def survey():
    text = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if re.match(r"\| G\d+ \|", line)]
    left = [line.split("|")[1].strip() for line in rows if not re.search(r"\b(redrawn|kept Japanese)\b", line)]
    return bool(rows) and not left, f"{len(rows)} rows, not done: {left or 'none'}"


def main():
    parts = {
        "script": lambda: run("tools/batches.py", "lint"),
        "accuracy": lambda: run("tools/batches.py", "coverage"),
        "story": story,
        "graphics": lambda: run("tools/gfx.py", "--check"),
        "movies": movies,
        "survey": survey,
    }
    with ThreadPoolExecutor(len(parts)) as pool:
        results = {name: pool.submit(work) for name, work in parts.items()}
    good = True
    for name, result in results.items():
        ok, said = result.result()
        good &= ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {said}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
