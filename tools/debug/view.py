"""Show any story message in the game's own box (string viewer).

    python -X utf8 tools/debug/view.py ID [ID...] [--rom X.cue] [--script-file SC.ALL] [--out work/qa/view]

ID is "<block>:<hex offset in block>" of a message's first line in BIN/SC.ALL, or "<scene name>:<n>" for the n-th
message (from 0) of that scene, e.g. "#SS_02:0". --script-file is the SC.ALL the text comes from (default: the
unpacked original; pass the build's copy to view translated text). Shots: <out>/view_00001.png..., in ID order,
and <out>/sheet.png.
"""
import argparse
import glob
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

BLOCK, ROWS = 0x19000, 3


def message_at(script, offset):
    """3 rows of 16 full-width characters (34 bytes with CRLF) from the message starting at offset."""
    rows, at = [], offset
    for _ in range(ROWS):
        end = script.index(b"\r\n", at)
        line = script[at:end]
        if line.startswith(b"#"):
            line = b""
        else:
            at = end + 2
        line = line[:32]
        rows.append(line + b"\x81\x40" * ((32 - len(line)) // 2) + b"\r\n")
    return b"".join(rows)


def scene_messages(script, name):
    start = script.find(name.encode("ascii"))
    if start < 0:
        sys.exit(f"no scene {name}")
    out, at, fresh = [], start, False
    for line in script[start:start + BLOCK].split(b"\r\n")[1:]:
        at = script.index(line, at + 1) if line else at
        if line.startswith((b"#SS", b"#SI", b"#SM", b"#SH", b"#SP", b"#ME", b"#JS")):
            break
        if line.startswith(b"#"):
            fresh = True
        elif line and fresh:
            out.append(at)
            fresh = False
    return out


def resolve(script, ident):
    head, n = ident.rsplit(":", 1)
    if head.startswith("#"):
        msgs = scene_messages(script, head)
        if int(n) >= len(msgs):
            sys.exit(f"{head} has {len(msgs)} messages")
        return msgs[int(n)]
    return int(head) * BLOCK + int(n, 16)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--rom", default=str(ROOT / "rom/Lunar Wing - Toki o Koeta Seisen (Japan).cue"))
    ap.add_argument("--script-file", default=str(ROOT / "work/disc/tree/BIN/SC.ALL"))
    ap.add_argument("--out", default=str(ROOT / "work/qa/view"))
    a = ap.parse_args()
    script = Path(a.script_file).read_bytes()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for old in glob.glob(str(out / "view_*.png")):
        Path(old).unlink()
    records = out / "view.bin"
    records.write_bytes(b"".join(message_at(script, resolve(script, i)) for i in a.ids))
    # v_2 is a long story scene: circle mashing keeps it drawing messages, each replaced by the next record.
    scenes = 40 * len(a.ids) + 2000
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), a.rom, "--out", str(out),
                        "--debugger", "--script", "tools/debug/warp.lua", "--var", "SCENE='v_2'",
                        "--var", f"VIEWFILE='{records.as_posix()}'", "--var", f"VIEWIDS='{','.join(a.ids)}'",
                        "--mash", "40", "--mash-key", "circle", "--frames", str(scenes * 2)], cwd=ROOT)
    shots = sorted(glob.glob(str(out / "view_*.png")))
    if shots:
        subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/sheet.py"), *shots,
                        "--out", str(out / "sheet.png")], cwd=ROOT)
    print(f"{len(shots)}/{len(a.ids)} shown")
    return r.returncode or (0 if len(shots) == len(a.ids) else 1)


if __name__ == "__main__":
    sys.exit(main())
