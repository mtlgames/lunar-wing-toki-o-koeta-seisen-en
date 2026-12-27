"""Phase 8, battle side: show every item, unit, class, objective and popup text in the game's own boxes, play the menus,
and check the letters.

    python -X utf8 tools/qa_battle.py [CASE...]        # run what changed (or CASE: items units popups b_0e menu_shop...)
    python -X utf8 tools/qa_battle.py --sheets         # also make the review sheets, work/qa/sheets/battle/

Viewers (tools/debug/panel.lua, mission.lua) put one text after another into the shop panel, the mission window and the
popup box. b_<step> plays a battle's deployment, mission window and title card; menu_* are routes through the menus.
Runs: work/qa/battle_tour/<case>/. Exit 1 when a run fails or a viewer's box does not hold exactly its letters.
"""
import argparse
import functools
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import english
import letters
from skill import SKILL

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_cmd, run_pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CUE = ROOT / "build/lunar_wing_en.cue"
BUILT = ROOT / "work/disc/patched/lunar_wing_en"
RAW = ROOT / "work/qa/battle_tour"
SHEETS = ROOT / "work/qa/sheets/battle"
SCRIPTS = Path(SKILL) / "scripts"

DEPLOY = "900 -;8 start;300 -;8 circle;700 -;8 select;"
BATTLES = [0x0E, 0x15, 0x1E, 0x25, 0x33, 0x38, 0x42, 0x4C, 0x52, 0x53, 0x5B, 0x5C, 0x6C, 0x6D, 0x79, 0x7A, 0x7E, 0x7F,
           0x89, 0x8A, 0x93, 0x94, 0x96, 0xA1, 0xA6, 0xA8]


PAGES = "900 -;8 circle;200 -" + ";8 right;200 -" * 4
WORLDS = (0x00, 0x3A, 0x44, 0x4E, 0x60, 0x70, 0x86, 0x90, 0x98, 0x9E, 0xA3)   # flow steps on the world map
SHIPS = (0x11, 0x30, 0x58, 0x75, 0x91, 0x99, 0x9F, 0xA4)                       # and aboard the airship
CARD = "500 -;8 down;100 -;8 down;100 -;8 circle;700 -;8 circle;300 -;8 circle;300 -"  # to the save question, Yes
SHOP = "900 -" + ";8 circle;200 -" * 9
FIGHT = "900 -;8 start;300 -;8 circle;900 -;8 start;300 -;8 circle"
SAVED = ["--sav", "work/saves/base.mcd"]
# name: scene, keys after the warp (None: warp.lua's own), frames, shot every, more emu.py arguments
MENUS = {
    "opening": ("title", None, 2600, 40),
    "prologue": ("prologue", None, 7000, 100),
    "epilogue": ("epilogue", None, 9000, 100),
    "staff": ("ssmovie1", "20000 -", 21000, 200),
    **{f"world_{step:02x}": (f"s_{step:x}", PAGES, 2700, 50) for step in WORLDS},
    # Aboard, Nelly's "All aboooard!" comes first; the Ark (9f) has four such boxes.
    **{f"rooms_{step:02x}": (f"s_{step:x}", "800 -" + ";8 circle;200 -" * (5 if step == 0x9F else 1) + ";800 -"
                             + ";8 right;150 -" * 3, 3900, 50) for step in SHIPS},
    "ship_first": ("s_2a", "900 -;8 circle;300 -;8 down;100 -;8 circle;700 -" + ";8 right;150 -" * 4, 3600, 50),
    "equip": ("s_a6", "900 -;8 triangle;200 -;8 down;100 -;8 circle;200 -;8 cross;150 -;8 cross;200 -;8 circle;200 -;"
                      "8 circle;200 -;8 down;100 -;8 start;200 -;8 cross;200 -;8 cross;200 -;8 square;200 -", 4200, 50),
    "deploy": ("s_a6", "900 -;8 start;200 -;8 right;60 -;8 left;60 -;8 circle;700 -;8 cross;200 -;8 circle;200 -;8 triangle;300 -;8 cross;200 -;"
                       "8 square;300 -;8 cross;200 -;8 r1;150 -;8 circle;200 -;8 circle;200 -;8 cross;200 -", 5200, 50),
    "load": ("load", None, 3600, 100, *SAVED),
    "load_yes": ("title", "1300 -;6 start;500 -;6 start;500 -;6 down;30 -;6 circle;900 -;6 circle;600 -", 4200, 50, *SAVED),
    "load_none": ("title", "1300 -;6 start;500 -;6 start;500 -;6 down;30 -;6 circle;900 -;6 circle;600 -", 4200, 50),
    "load_slot2": ("title", "1300 -;6 start;500 -;6 start;500 -;6 down;30 -;6 circle;900 -;6 down;60 -;6 circle;600 -",
                   4300, 25),
    "save_over": ("save", None, 4000, 50, *SAVED),
    "save_yes": ("save", CARD + ";8 left;60 -;8 circle;900 -", 4600, 20, *SAVED),
    "save_new": ("save", CARD + ";900 -", 4300, 20),
    "save_slot2": ("save", CARD.replace(";700 -;", ";700 -;8 down;60 -;"), 3600, 25),
    "shop_buy": ("shop_list", SHOP + ";500 -;8 circle;200 -;8 right;100 -;8 left;100 -;8 circle;300 -;8 right;100 -;"
                 "8 left;100 -;8 circle;300 -", 5800, 25),
    "shop_menu": ("shop_list", SHOP + ";700 -;8 start;400 -;8 down;250 -;8 down;250 -;8 circle;400 -", 6000, 50),
    "shop_rich": ("shop_list", SHOP + ";500 -;8 circle;200 -" + ";8 right;30 -" * 20, 5400, 50,
                  "--script", "tools/debug/stress.lua", "--var", "MONEY=9999999", "--var", "PARTY=999"),
    # Nelly's "Love & PB" page with every girl on it; a bar grows beside each name.
    "nelly": ("v_446", "500 -" + ";8 circle;200 -" * 4 + ";800 -", 2700, 50, "--script", "tools/debug/stress.lua",
              "--var", "PARTY=999"),
    "remove": ("s_a6", "900 -;8 circle;250 -;8 down;100 -;8 square;250 -;8 circle;250 -", 2600, 50),
    "system": ("battle_command", FIGHT + ";1500 -;8 start;200 -;8 circle;150 -;8 circle;150 -;8 down;150 -;8 circle;300 -;"
               "8 right;150 -", 6200, 50),
    "item": ("battle_item", None, 5400, 50),
    # Full Attack plays the first battle to its end: bonus money, trophies, back into the story.
    "win": ("s_e", FIGHT + ";1500 -;8 start;200 -;8 right;150 -;8 down;100 -;8 down;100 -;8 circle;11000 -"
            + ";8 circle;300 -" * 4, 18000, 100),
    "gameover": ("s_52", FIGHT + ";6000 -", 9000, 100),
}


def texts(*boxes):
    return [e for path, e in english.entries() if path == "BIN/BATTLE.EXE" and e["box"] in boxes]


def item_records():
    """[(name entry, description entry)]: each item with the description its record points at."""
    data = (BUILT / "BIN/BATTLE.EXE").read_bytes()
    base = int.from_bytes(data[0x18:0x1C], "little") - 0x800
    desc = {base + e["off"]: e for e in texts("desc")}
    out, used = [], set()
    for e in texts("item"):
        d = desc.get(int.from_bytes(data[e["off"] + 0x38:e["off"] + 0x3C], "little"))
        out.append((e, d))
        used.add(d["id"] if d else None)
    rest = [d for d in desc.values() if d["id"] not in used]
    return out + [(None, d) for d in rest]


def mission_records():
    """[[field, objective, 4 classes, 2 guests]] of entries, None where a list has run out."""
    fields, classes, units = texts("objective") + texts("charname"), texts("class"), texts("unit")
    n = max(len(fields) // 2 + 1, len(classes) // 4 + 1, (len(units) + 1) // 2)

    def pick(items, i):
        return items[i] if i < len(items) else None
    return [[pick(fields, 2 * i), pick(fields, 2 * i + 1), *(pick(classes, 4 * i + k) for k in range(4)),
             pick(units, 2 * i), pick(units, 2 * i + 1)] for i in range(n)]


def popup_records():
    skip = {"battle:011b0", "battle:011c8", "battle:011e4", "battle:075b8", "battle:075d4"}  # drawn by other boxes
    popups = [e for e in texts("msg") if e["id"] not in skip]
    popups += [e for e in texts("shop") if e["id"] in ("battle:07918", "battle:0793c", "battle:07950", "battle:07964")]
    return popups


def tag_records():
    return [e for e in texts("menu") if e["id"] in english.ELEMENTS]


def card_records():
    """Memory Card message rows, two at a time."""
    rows = [e for path, e in english.entries() if path == "BIN/MCARD.EXE" and e["box"] == "mcard" and "%s" not in e["en"]]
    return [rows[i:i + 2] for i in range(0, len(rows), 2)]


def packed(value, size):
    assert len(value) < size, value
    return value.ljust(size, b"\0")


def data_file(case):
    """Bytes a viewer reads, or None for a route."""
    if case == "items":
        return b"".join(packed(english.encode(n) if n else b"", 17) + packed(english.encode(d) if d else b"", 88)
                        for n, d in item_records())
    if case == "units":
        out = b""
        for record in mission_records():
            for i, e in enumerate(record):
                out += packed(english.encode(e) if e else b"", 40)
        return out
    if case == "tags":
        return b"".join(packed(english.encode(e), 16) for e in tag_records())
    if case == "cards":
        return b"".join(b"".join(packed(english.encode(e), 40) for e in pair).ljust(80, b"\0") for pair in card_records())
    if case.startswith("popup_"):
        e = next(e for e in popup_records() if e["id"].endswith(case[6:]))
        return (b"1" if "?" in e["en"] else b"0") + packed(english.encode(e).replace(b"%d", b"99"), 87)
    return None


def cases():
    """{case: (scene, keys, extra emu.py arguments)}; keys None: warp.lua's own."""
    out = {
        "items": ("shop_list", None, ["--frames", "9000"]),
        "units": ("s_e", DEPLOY + "300 -", ["--frames", "9000"]),
        "tags": ("s_e", "900 -;8 circle;300 -;8 circle;300 -;8 circle;600 -", ["--frames", "3000"]),
        "cards": ("title", "1300 -;6 start;500 -;6 start;500 -;6 down;30 -;6 circle;900 -" + ";6 circle;240 -" * 60,
                  ["--frames", "17000"]),
    }
    for e in popup_records():
        out["popup_" + e["id"].split(":")[1]] = ("s_e", "900 -;8 start;300 -", ["--frames", "2300"])
    for name, (scene, keys, frames, every, *more) in MENUS.items():
        out[f"menu_{name}"] = (scene, keys, ["--frames", str(frames), "--shot-every", str(every), *more])
    for step in BATTLES:
        out[f"b_{step:02x}"] = (f"s_{step:x}", DEPLOY + "200 -;8 select;200 -;8 start;300 -;8 circle;1400 -",
                                ["--frames", "4600", "--shot-every", "50"])
    return out


def key(case):
    scene, keys, extra = cases()[case]
    h = hashlib.sha1(repr((scene, keys, extra)).encode() + (data_file(case) or b""))
    paths = [BUILT / "SLPM_867.77", *(ROOT / "tools/debug" / f for f in ("panel.lua", "mission.lua", "warp.lua"))]
    if case.startswith(("cards", "menu_load", "menu_save")):
        paths += [BUILT / "BIN/MCARD.EXE"]
    elif case.startswith(("menu_world", "menu_rooms", "menu_ship", "menu_opening", "menu_prologue", "menu_epilogue",
                          "menu_staff", "menu_nelly")):
        paths += [BUILT / "BIN/VISUAL.EXE", BUILT / "BIN/SC.ALL"]
    else:
        paths += [BUILT / "BIN/BATTLE.EXE", BUILT / "DATA/PACKAGE/FIELD.PAC", BUILT / "DATA/PACKAGE/COMMON.PAC"]
    if "tools/debug/stress.lua" in extra:
        paths += [ROOT / "tools/debug/stress.lua"]
    # The pictures and movies drawn anew: any of them may be on a route.
    if case.startswith("menu_"):
        paths += [BUILT / p for p in ("BIN/BGALL.TIM", "BIN/BG_128.TIM", "BIN/BG_129.TIM", "BIN/BG_134.TIM",
                                      "DATA/PACKAGE/EVENT.PAC", "DATA/TIM/SHIPBG/S_PARTS.TIM",
                                      "DATA/TIM/WORLD/W_PARTS.TIM", "XA/STAFFEND.STR", "XA/LUNA_OP.STR")]
    for path in paths:
        h.update(digest(path))
    return h.hexdigest()


@functools.cache
def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").digest()


def run(case):
    scene, keys, extra = cases()[case]
    out = RAW / case
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    args = ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'"]
    if keys:
        args += ["--var", f"WKEYS='{keys}'"]
    data = data_file(case)
    if data is not None:
        (out / "data.bin").write_bytes(data)
        script, name = {"items": ("panel", "PANELFILE"), "units": ("mission", "MISSIONFILE"),
                        "cards": ("mission", "CARDFILE"), "tags": ("mission", "TAGFILE")}.get(case, ("mission", "POPUPFILE"))
        args += ["--script", f"tools/debug/{script}.lua", "--var", f"{name}='{(out / 'data.bin').as_posix()}'"]
    else:
        args += ["--script", "tools/debug/text.lua"]
    code = run_cmd([sys.executable, "-X", "utf8", str(SCRIPTS / "emu.py"), str(CUE), "--out", str(out), "--debugger",
                    *args, *extra], out / "emu.txt", 400)
    if code == 0 and "SCENE_OK" not in (out / "log.txt").read_text(encoding="utf-8", errors="replace"):
        return 5
    return code


# ---- letters: 12 pixel rows of 6 pixel letters, one screen pixel per font pixel
INK = (255, 255, 255)


def texture(rows):
    """Ink of the rows as the 12x12 font draws them, 12 pixels a row."""
    font = np.frombuffer(bytes(letters.font(True)), np.uint8).reshape(-1, 16)
    out = np.zeros((12 * len(rows), 6 * max(map(len, rows))), bool)
    for r, row in enumerate(rows):
        for c, char in enumerate(row):
            cell = np.unpackbits(font[ord(char) - 32][:11, None], axis=1, bitorder="little")[:, :6]
            out[12 * r:12 * r + 11, 6 * c:6 * c + 6] = cell
    return out


def drawn(raw):
    """The letters of game bytes, shared pairs in their slots."""
    return raw.translate(bytes((b - 128 if b >= 160 else b) for b in range(256))).decode("ascii").split("\n")


def compare(image, x, y, rows, width, height):
    """None when the area of width letters by height rows at x, y holds exactly rows."""
    rows = [row.rstrip() for row in rows] + [""] * (height - len(rows))
    want = np.zeros((12 * height, 6 * width), bool)
    if any(rows):
        tex = texture(rows)
        want[:tex.shape[0], :tex.shape[1]] = tex
    got = (image[y:y + 12 * height, x:x + 6 * width] == INK).all(axis=2)
    missing, extra = int((want & ~got).sum()), int((got & ~want).sum())
    return f"{missing} px missing, {extra} px extra" if missing or extra else None


def check_viewers():
    """[(id, shot, what differs)] and {id: shot} of the item and unit viewers."""
    bad, shown = [], {}

    def look(shot, e, raw, x, y, width, height):
        shown[e["id"]] = shot
        if said := compare(np.asarray(Image.open(shot).convert("RGB")), x, y, drawn(raw), width, height):
            bad.append((e["id"], f"{shot.parent.name}/{shot.name}", said))

    for n, (name, desc) in enumerate(item_records(), 1):
        shot = RAW / "items" / f"panel_{n:04d}.png"
        if not shot.is_file():
            bad.append(("items", str(n), "no shot"))
            continue
        if name:
            look(shot, name, english.encode(name), *PANEL_NAME, 16, 1)
        if desc:
            look(shot, desc, english.encode(desc), *PANEL_DESC, 28, 3)
    for n, record in enumerate(mission_records(), 1):
        shot = RAW / "units" / f"mission_{n:04d}.png"
        if not shot.is_file():
            bad.append(("units", str(n), "no shot"))
            continue
        for i, e in enumerate(record):
            if e:
                raw = english.encode(e)
                look(shot, e, raw, *MISSION[i], 32 if i < 2 else 16, 1)
    return bad, shown


def uncovered(shown):
    """Entries of BATTLE.EXE and MCARD.EXE that neither a viewer nor a route's draw log shows. A %d stands for any number;
    each row of a message counts on its own."""
    logs = []
    for log in RAW.glob("*/log.txt"):
        logs += [line.split(" ", 6)[6] for line in log.read_text(encoding="utf-8", errors="replace").splitlines()
                 if line.startswith("DRAW ") and line.count(" ") >= 6]
    drawn_text = "\n".join(re.sub(r"\s+", " ", text) for text in logs)
    seen = set(shown) | {e["id"] for e in popup_records() if (RAW / f"popup_{e['id'][7:]}/popup_0001.png").is_file()}
    seen |= {e["id"] for n, e in enumerate(tag_records(), 1) if (RAW / f"tags/tag_{n:04d}.png").is_file()}
    seen |= {e["id"] for n, pair in enumerate(card_records(), 1) for e in pair
             if (RAW / f"cards/card_{n:04d}.png").is_file()}
    card = RAW / "menu_save_new/memcard1.mcd"  # the console, not the game, shows the save's title
    saved = card.read_bytes() if card.is_file() else b""
    seen |= {e["id"] for _, e in english.entries() if e["box"] == "mctitle" and english.encode(e).strip(b"\0") in saved}
    out = []
    for path, e in english.entries():
        if path not in ("BIN/BATTLE.EXE", "BIN/MCARD.EXE") or e["id"] in seen or not e["en"].strip():
            continue
        rows = english.encode(e).translate(bytes((b - 128 if b >= 160 else b) for b in range(256))).decode("latin1")
        for row in rows.split("\n"):
            want = re.escape(re.sub(r"\s+", " ", row).strip()).replace("%d", r"\s*\d+\s*").replace("%s", ".*")
            if not re.search(want, drawn_text):
                out.append(e)
                break
    return out


# Screen place of each text's first letter, measured on shots.
PANEL_NAME, PANEL_DESC = (24, 164), (24, 180)
MISSION = [(65, 62), (65, 94), (65, 126), (65, 142), (65, 158), (65, 174), (161, 126), (161, 142)]


def distinct(case):
    """A route's shots that are not black and differ from the one kept before."""
    first = 2800 if cases()[case][0] in ("title", "load") and case != "menu_opening" else 0  # past the title screen
    out, last = [], None
    for shot in sorted((RAW / case).glob("f0*.png")):
        if int(shot.stem[1:]) < first:
            continue
        now = np.asarray(Image.open(shot).convert("RGB").resize((384, 288), Image.LANCZOS)).astype(int)
        if (now.max(axis=2) > 90).mean() < 0.01:
            continue
        if last is None or (abs(now - last).max(axis=2) > 48).mean() >= 0.003:
            out.append(shot)
            last = now
    return out


def sheets():
    """Review sheets of every run in work/qa/sheets/battle/. index.tsv: sheet, tile, shot."""
    SHEETS.mkdir(parents=True, exist_ok=True)
    for old in SHEETS.glob("*.png"):
        old.unlink()
    index, failed = [], 0

    def pages(name, shots, crop, zoom, cols, each):
        nonlocal failed
        for n in range(0, len(shots), each):
            out, part = SHEETS / f"{name}_{n // each + 1:02d}.png", shots[n:n + each]
            if zoom is None:  # the game switches between 320 and 640 pixels across
                size = 2 if Image.open(part[0]).width < 400 else 1
            failed += subprocess.run(
                [sys.executable, "-X", "utf8", str(SCRIPTS / "sheet.py"), *map(str, part), "--zoom", str(zoom or size),
                 "--cols", str(cols), "--div", "1", "--max", str(each), "--out", str(out),
                 *(["--crop", crop] if crop else [])], capture_output=True).returncode != 0
            index.extend(f"{out.stem}\t{i + 1}\t{s.parent.name}/{s.name}" for i, s in enumerate(part))

    pages("items", sorted((RAW / "items").glob("panel_*.png")), "10,150,200,75", 2, 3, 12)
    window = "55,42,215,158"
    pages("units", sorted((RAW / "units").glob("mission_*.png")), window, 2, 3, 9)
    pages("cards", sorted((RAW / "cards").glob("card_*.png")), None, 2, 3, 6)
    pages("tags", sorted((RAW / "tags").glob("tag_*.png")), "10,155,310,80", 2, 2, 8)
    pages("popups", sorted(RAW.glob("popup_*/popup_0001.png")), "60,85,220,60", 2, 3, 12)
    pages("mission", sorted(RAW.glob("b_*/f002650.png")), window, 2, 3, 9)
    pages("title", sorted(RAW.glob("b_*/f003900.png")), None, 2, 3, 6)
    for case in MENUS:
        shots = distinct(f"menu_{case}")
        for width in (320, 640):  # one size to a sheet
            pages(f"menu_{case}{'_w' if width == 640 else ''}",
                  [s for s in shots if (Image.open(s).width >= 400) == (width == 640)], None, None, 3, 6)
    (SHEETS / "index.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"{len(list(SHEETS.glob('*.png')))} sheets in {SHEETS.relative_to(ROOT)}, {failed} failed")
    return failed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="*")
    ap.add_argument("--sheets", action="store_true")
    a = ap.parse_args()
    os.chdir(ROOT)
    names = a.cases or list(cases())
    result = run_pool(names, run, key=key, marker=lambda n: RAW / n / "done")
    failed = {n: r for n, r in result.items() if r.startswith("FAIL")}
    print(f"battle tour: {len(result)} cases, {sum(r == 'skipped' for r in result.values())} unchanged, "
          f"{len(failed)} failed {failed or ''}")
    bad, shown = check_viewers() if {"items", "units"} & set(names) else ([], {})
    print(f"letters: {len(shown)} texts checked, {len(bad)} differ")
    for line in bad[:20]:
        print("  ", *line)
    unseen = []
    if not a.cases:
        waived = {line.split("\t")[0] for line in (ROOT / "docs/text_unshown.tsv").read_text(encoding="utf-8").splitlines()}
        unseen = [e for e in uncovered(shown) if e["id"] not in waived]
        print(f"coverage: {len(unseen)} battle and Memory Card strings in no viewer or route")
        for e in unseen[:40]:
            print("  ", e["id"], repr(e["en"]))
    if a.sheets:
        failed = sheets() or failed
    return 1 if failed or bad or unseen else 0


if __name__ == "__main__":
    sys.exit(main())
