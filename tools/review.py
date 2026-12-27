"""Send translated batches or story chapters to the review agent (docs/decisions.md D8), several at a time.

    python -X utf8 tools/review.py batch b003 b004+b005 ...     one review per argument; + joins batches.
                                                                writes work/review/<name>.txt and <name>.md
    python -X utf8 tools/review.py story [CHAPTER ...]          chapters without a current verdict (or those named):
                                                                work/qa/story/reports/<chapter>.md, the verdict file,
                                                                and the Minor findings into docs/polish.md

Options: --jobs 4, --agent codex. The prompt holds the brief, the reference documents and the text, so the reviewer
needs no tools. Reports are read by the controller, who fixes through `batches.py fix`.
"""
import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"
REFERENCES = ["docs/style-reference.md", "glossary.md", "docs/synopsis.md", "docs/synopsis_events.md"]


def run(*args, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **kw)


def ask(brief, text, out, agent):
    parts = [(ROOT / brief).read_text(encoding="utf-8")]
    parts += [f"\n\n=== {p} ===\n" + (ROOT / p).read_text(encoding="utf-8") for p in REFERENCES]
    parts.append("\n\n=== THE TEXT TO REVIEW ===\n" + text)
    out.parent.mkdir(parents=True, exist_ok=True)
    start = time.time()
    r = run(Path(SKILL) / "scripts/review_agent.py", agent, "--out", out, input="".join(parts))
    ok = r.returncode == 0 and out.is_file()
    print(f"{out.stem}: {'done' if ok else 'FAILED ' + (r.stderr or r.stdout)[-300:]} in {time.time() - start:.0f} s", flush=True)
    return ok


def batch(name, agent):
    pairs = ROOT / f"work/review/{name}.txt"
    pairs.parent.mkdir(parents=True, exist_ok=True)
    r = run("tools/batches.py", "pairs", *name.split("+"), "--out", pairs)
    if r.returncode:
        print(f"{name}: pairs failed: {r.stdout[-300:]}{r.stderr[-300:]}")
        return False
    return ask("docs/reviewer-brief.md", pairs.read_text(encoding="utf-8"), pairs.with_suffix(".md"), agent)


def chapter(name, agent):
    report = STORY / f"reports/{name}.md"
    if not ask("docs/story-reviewer-brief.md", (STORY / f"chapters/{name}.txt").read_text(encoding="utf-8"), report, agent):
        return False
    (STORY / "verdicts").mkdir(exist_ok=True)
    r = run(Path(SKILL) / "scripts/qa_gate.py", "verdict", report, STORY / f"verdicts/{name}.tsv",
            "--polish", "docs/polish.md")
    print(f"{name}: {(r.stdout or r.stderr).strip()[-200:]}", flush=True)
    return r.returncode == 0


def open_chapters():
    r = run(Path(SKILL) / "scripts/qa_gate.py", "todo", STORY / "manifest.tsv", STORY / "verdicts", "--size", "1")
    return [line.split("\t")[0] for line in r.stdout.splitlines() if "\t" in line]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["batch", "story"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--agent", default="codex")
    args = ap.parse_args()
    names = args.names or (open_chapters() if args.kind == "story" else [])
    work = batch if args.kind == "batch" else chapter
    with ThreadPoolExecutor(args.jobs) as pool:
        done = list(pool.map(lambda n: work(n, args.agent), names))
    print(f"{sum(done)} of {len(names)} reviews done")
    return 0 if all(done) else 1


if __name__ == "__main__":
    sys.exit(main())
