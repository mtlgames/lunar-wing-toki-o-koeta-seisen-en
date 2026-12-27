"""Build the phase 5 marker disc, or verify its window budgets."""
import argparse
import hashlib
import re
import struct
import subprocess
import sys
from pathlib import Path

import build
import letters
import textmap

ROOT = textmap.ROOT
OUT = ROOT / "work/marker"
IMAGE = ROOT / "build/marker.bin"
CTRL = re.compile(r"(~c(?:%s|888|444)|%[1sd]|\n)")
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
FILL = " The quick brown fox jumps over the lazy dog. "


def pair(text):
    if any(not 32 <= ord(c) <= 126 for c in text):
        raise ValueError(repr(text))
    return bytes(ord(c) | 128 for c in text.ljust(len(text) + len(text) % 2))


def program(text):
    return b"".join(part.encode("ascii") if i % 2 else pair(part)
                    for i, part in enumerate(CTRL.split(text)))


def label(i):
    return (ALPHABET[i // 1296] + ALPHABET[i // 36 % 36] + ALPHABET[i % 36]).lstrip("0") or "0"


def fill(tag, width):
    if width < len(tag):
        raise ValueError((tag, width))
    return (tag + FILL * 2)[:width]


def sample(e, tag, names):
    box = e["box"]
    if box == "speaker_match":
        return names[e["dup"]]
    if box in ("dlg", "choice", "desc", "affection"):
        width = {"choice": 20, "desc": 28}.get(box, 32)
        if box == "affection":
            width = {0x1c04: 26, 0x1c28: 20, 0x1c4c: 20, 0x1c70: 18, 0x1c94: 22, 0x1cb8: 20}.get(e["off"], 32)
        return "\n".join(fill(f"[{e['id']}]" if box in ("dlg", "choice") else f"[{tag}]", width)
                         for _ in e["layout"])
    if box in ("place", "name"):
        width = names.get(e["id"], e.get("cap", 16) - 2)
        return fill(f"[{tag}]", width - int(e["id"] == "name:00:00020"))
    if box == "mctitle":
        return "[MC] LUNAR WING"
    width = e["cap"] // 2 * 2
    if box == "class":
        width = 10
    if e["id"] in ("mcard:00948", "battle:6bf74", "battle:6bfa8"):
        width = 4
    if box == "objective":
        width = min(width, 32)
    if box == "mcard":
        width = min(width, 32)
    if box == "item":
        width = 16
    if box == "unit":
        width = 16
    if not CTRL.search(e["jp"]):
        return fill(f"[{tag}]" if len(tag) + 2 <= width else tag, width)
    parts = CTRL.split(e["jp"])
    for i in range(0, len(parts), 2):
        if parts[i]:
            width = len(parts[i].encode("cp932")) // 2 * 2
            if e["id"] == "battle:07708" and i == 2:
                width -= 2  # allow for two full-width digits
            parts[i] = fill(f"[{tag}]" if len(tag) + 2 <= width else tag, width)
    return "".join(parts)


def encode(e, text):
    box = e["box"]
    if box in ("dlg", "choice", "affection"):
        width = 20 if box == "choice" else 32
        lines = text.split("\n")
        if len(lines) > len(e["layout"]) or max(map(len, lines)) > width:
            raise ValueError(e["id"])
        rows = lines + [""] * (len(e["layout"]) - len(lines))
        return e.get("sep", "\r\n").encode().join(pair(row.ljust(width)) for row in rows) + (
            b"#K" if e.get("k") else b"")
    if box == "mctitle":
        # Save header, read by the console's card manager outside the game.
        return "".join(chr(ord(c) + 0xfee0) if c != " " else "　" for c in text).encode("cp932")
    if box in ("name", "place", "speaker_match"):
        return e.get("prefix", "").encode() + pair(text)
    if box == "unit":
        return pair(text.ljust(16))
    return program(text)


def marked():
    data = textmap.extract()
    names = {e["dup"]: e["cap"] // 2 * 2 for e in data["visual.json"][1] if "dup" in e}
    files, records, edits = {}, [], {}
    # Short tags first so even the two-byte fields can carry a unique ID.
    entries = [(path, e) for rel, (path, entries) in data.items() if rel != "fntout.json" for e in entries]
    entries.sort(key=lambda p: (p[1]["box"] == "speaker_match",
                                p[1].get("cap", 100) if p[1]["box"] not in ("name", "place") else 0))
    for i, (path, e) in enumerate(entries, 1):
        tag = label(i)
        text = sample(e, tag, names)
        if "at" in e:
            names[e["id"]] = text
        raw = encode(e, text)
        old = textmap.encode(e)
        records.append((e, tag, text))
        if path == "BIN/SC.ALL":
            for at in textmap.places(e):
                edits[at] = old, raw
            continue
        if path not in files:
            files[path] = bytearray((textmap.TREE / path).read_bytes())
        buf = files[path]
        off = e["off"]
        # Item names are 16 bytes. All 228 have a zero immediately
        # after the field, including the original eight-kanji names.
        cap = 16 if e["box"] == "item" else e["cap"]
        assert len(raw) <= cap and buf[off:off+len(old)] == old, (e["id"], raw, cap)
        if len(raw) < len(old):
            raw += b"\0"
        buf[off:off+len(raw)] = raw
        if e["box"] not in ("dlg", "affection", "name", "place"):
            assert buf[off+len(encode(e, text))] == 0, e["id"]
    path = "BIN/SC.ALL"
    sc = (textmap.TREE / path).read_bytes()
    out = bytearray()
    for start in range(0, len(sc), textmap.BLOCK):
        block = bytearray(sc[start:start+textmap.BLOCK].rstrip(b"\0"))
        for at in sorted((a for a in edits if start <= a < start+textmap.BLOCK), reverse=True):
            old, raw = edits[at]
            pos = at - start
            assert block[pos:pos+len(old)] == old
            block[pos:pos+len(old)] = raw
        assert len(block) < textmap.BLOCK
        out.extend(block.ljust(textmap.BLOCK, b"\0"))
    files[path] = out
    letters.install(files)
    return files, records


def groups(e, fields):
    """One row for each destination. Non-display records are checked separately."""
    box, off = e["box"], e.get("off")
    if box in ("speaker_match", "mctitle"):
        return []
    if box == "dlg" and "scene" in e and not e["speaker"]:
        return ["narration"]
    if box == "affection":
        return ["points" if off < 0x1cdc else "affection"]
    if box in ("objective", "charname") and off in fields:
        return ["field"]
    if box in ("item", "desc"):
        return [box, "shop_" + box, "battle_" + box]
    if box == "unit":
        return ["unit", "guest"]
    if box == "msg" and "~c" in e["jp"]:
        return ["answer"]
    if box == "shop":
        return [{0x7708: "purchase", 0x7720: "shop_answer"}.get(off, "shop_msg" if off >= 0x7900 else "shop")]
    if box == "menu":
        if 0x6c050 <= off <= 0x6c068:
            return ["element"]
        return [{0xbe0: "equip_help", 0x6bf74: "empty", 0x6bfa8: "guest",
                 0x6c008: "toggle", 0x6c010: "toggle", 0x6c018: "command", 0x6c020: "command", 0x6c028: "command",
                 0x6bf98: "bonus", 0x6bfa0: "bonus", 0x6bfb4: "enemy",
                 0x6c074: "element_tag"}.get(off, "system")]
    if box == "mcard":
        return [{0x948: "yes", 0x950: "no", 0x958: "slot", 0x970: "slot"}.get(off, "mcard")]
    return [box]


def drawn(e, text, english):
    """Substitute the widest value. Battle digits advance a full 12-pixel cell."""
    text = re.sub(r"~c(?:%s|444|888)", "", text)
    if e["box"] == "mcard":
        text = text.replace("%1", "M"*14).replace("%s", "M"*22)
    elif e.get("off") == 0x6bfb4:
        text = text.replace("%s", "C"*10)
    else:
        text = text.replace("%s", "E"*2)
    if e["box"] == "affection" and e["off"] < 0x1cdc:
        text += "99  P "
    lines = text.replace("%d", "9999").split("\n")
    if english:
        lines = [s.ljust(len(s)+len(s)%2) for s in lines]
    return r"\n".join(lines)


def export(records):
    battle = (textmap.TREE / "BIN/BATTLE.EXE").read_bytes()
    fields = {struct.unpack_from("<I", battle, 0x1f6c+40*i)[0] - 0x8001f800 for i in range(44)}
    by_id = {e["id"]: text for e, _, text in records}
    with (OUT / "text.tsv").open("w", encoding="utf8") as f:
        for e, _, text in records:
            if "dup" in e:
                assert e["box"] == "speaker_match" and text == by_id[e["dup"]]
            if e["box"] == "mctitle":
                assert len(encode(e, text)) <= 64
            controls = lambda s: [c for c in CTRL.findall(s) if c != "\n"]
            if controls(e["jp"]) != controls(text):
                raise ValueError(e["id"])
            for i, group in enumerate(groups(e, fields)):
                ident = e["id"] + (f"#{i+1}" if i else "")
                print(ident, group, drawn(e, e["jp"], False), drawn(e, text, True), sep="\t", file=f)


def run(tool, *args):
    from skill import SCRIPTS
    subprocess.run([sys.executable, "-X", "utf8", Path(SCRIPTS) / tool, *args], cwd=ROOT, check=True)


def tour(image=IMAGE, root=OUT, stress=True, extra=()):
    """Cold boot the grid scenes of image into root. stress: the marker disc (test strings in the HUD, and each
    scene must have drawn its markers). extra: more --script files."""
    story = "500 -;8 circle;150 -;8 circle;150 -;8 circle;150 -;8 circle;500 -;8 circle;300 -;8 circle"
    enter = "900 -" + ";8 circle;200 -" * 9
    shop = enter + ";500 -;8 circle;400 -;8 circle;400 -;8 cross;400 -;8 cross;400 -;8 start"
    gold = enter + ";700 -;8 start;400 -;8 down;250 -;8 down;250 -;8 circle"
    start = "900 -;8 start;300 -;8 circle"
    fight = start + ";900 -;8 start;300 -;8 circle;1500 -;8 start"
    # Match log records too: an emulator that boots to the wrong screen still makes a PNG.
    cases = [
        ("story", "v_191", "1300,2000,2750", story, ["[06:00048]", "[06:00244]", "8004d730"]),
        ("narration", "v_113", "1400", "", ["[00:003f2]"]),
        ("save", "save", "2050,2400,2480,2650", "", ["[38]", "[39]", "[LL]"]),
        ("equip", "battle_equip", "1650,1960", "", ["[ITEM]", "[GEAR]", "[2S]"]),
        ("mission", "battle_form", "1650,2900", start + ";700 -;8 select", ["[FIELD]", "[QUEST]", "[BP]"]),
        ("system", "battle_command", "4800", fight, ["[2Z]", "[2Y]"]),
        ("items", "battle_item", "5350", "", ["[MN]", "[GEAR]"]),
        ("shop", "shop_list", "1300,3800,4250,5750", shop, ["[1W]", "[S7]", "[L3]", "[KI]"]),
        ("gold", "shop_list", "5400", gold, ["[KM]"]),
    ]
    glyphs = "".join(map(chr, range(32, 127))) + " "
    second = "Odd  spaces!  1234  abc  XYZ".ljust(32) + "Ma Mi Mw WY gy pq I'LL".ljust(32) + "Odd"
    data = glyphs + second.ljust(96)
    root.mkdir(parents=True, exist_ok=True)
    torture = root / "glyphs.dat"
    torture.write_bytes(b"".join(pair(data[i:i+32])+b"\r\n" for i in range(0, 192, 32)))
    cases.append(("ascii", "v_2", "", "", ["VIEW 1 ", "VIEW 2 "]))
    for name, scene, shots, keys, probes in cases:
        folder = root / name
        args = ["--debugger", "--script", "tools/debug/warp.lua", "--script", "tools/debug/text.lua",
                "--var", f"SCENE='{scene}'", "--var", f"STRESS={'true' if stress else 'false'}"]
        for script in extra:
            args += ["--script", script]
        if keys:
            args += ["--var", f"WKEYS='{keys}'"]
        if shots:
            args += ["--shots", shots, "--frames", str(int(shots.split(",")[-1])+15)]
            expected = [folder / f"f{int(n):06d}.png" for n in shots.split(",")]
        else:
            args += ["--var", f"VIEWFILE='{torture.as_posix()}'", "--mash", "40", "--mash-key", "circle",
                     "--frames", "3000"]
            expected = [folder / f"view_{i:05d}.png" for i in (1, 2)]
        for p in expected:
            p.unlink(missing_ok=True)
        run("emu.py", image.with_suffix(".cue"), "--out", folder, *args)
        log = (folder / "log.txt").read_text(encoding="utf8")
        for probe in ["SCENE_OK", *(probes if stress else [])]:
            if probe not in log:
                sys.exit(f"{name}: missing {probe} in {folder}/log.txt")
        for p in expected:
            if not p.exists() or p.stat().st_size < 1000:
                sys.exit(f"missing or blank: {p}")


def check(records):
    export(records)
    run("emu.py", IMAGE.with_suffix(".cue"), "--out", OUT / "smoke", "--route", "tools/routes/boot.txt", "--smoke")
    tour()
    title, = [encode(e, text) for e, _, text in records if e["box"] == "mctitle"]
    card = (OUT / "save/memcard1.mcd").read_bytes()
    if card[0x2004:0x2004+len(title)] != title:
        sys.exit("the in-game save did not carry the marked system title")
    run("boxes.py", OUT / "text.tsv", "docs/boxes.tsv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["build", "check"])
    args = parser.parse_args()
    build.check_rom.check()
    build.unpack()
    files, records = marked()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "ids.tsv").open("w", encoding="utf8") as f:
        for e, tag, text in records:
            print(tag, e["id"], e["box"], text.replace("\n", r"\n"), sep="\t", file=f)
    build.pack(files, IMAGE)
    with IMAGE.open("rb") as f:
        print(f"{len(records)} markers in {IMAGE}, SHA-1 {hashlib.file_digest(f, 'sha1').hexdigest()}", flush=True)
    if args.action == "check":
        check(records)


if __name__ == "__main__":
    main()
