# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation and graphics redraws next. Phases 0-5 passed 2026-12-28.
- **Extract:** `tools/textmap.py extract` wrote `script/` (6,292 entries, about 139,000 characters; format in
  `docs/re/text.md`); `tests/test_text.py` checks the byte roundtrip and that no kana is left outside it.
- **Done:** setup; recon in `docs/re/` (`tests/test_recon.py`); `tools/tim.py sweep` makes the image sheets.
  Identity build: the disc unpacks and packs back byte for byte (`tests/test_identity.py`, which also proves a
  file passed to `build.pack()` reaches the image).
  Debug tool (`tools/debug/`): `warp.lua` reaches 551 scenes from a cold boot (every story scene, map, battle,
  episode card, airship, shop, save/load, endings, staff roll), `regen.py` proves them all plus two edited saves,
  `save.py` edits a memory card, `view.py` shows any story message in the game's box.
- **Marker:** `python -X utf8 tools/marker.py check` built and booted the marker disc, toured 36 layouts and passed
  boxes.py. See [engine notes](re/markers.md), [limits](boxes.tsv), and proof in `work/marker/`. Current
  `tools/build.py` makes the same diagnostic image. Replace its edits() for English insertion in phase 7.
- **Next (phase 6):** prepare the batch tools, briefs, glossary and scope of the independent reviews. Apply
  the measured limits and byte caps, including the exceptions in the engine notes. Translate the script,
  keep speaker comparisons synchronized and redraw the graphics in `docs/re/graphics.md`. No translation
  or graphics review has run yet.
- **Debug tool, not covered yet:** `view.py` draws story messages only (16x3 box). `BATTLE`/`MCARD`/`VISUAL` menu
  and affection strings are reached by scene, not by id. Battle submenus are opened for one battle
  (step 0x0E). Lose-battle flow is not forced (battle steps
  0x52, 0x89 and 0xA6 end on GAME OVER by themselves).
- **Open bugs:** none. PCSX-Redux crashes at the opening movie without the `8Megs` setting (an emulator bug, worked
  around: `docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Keyboard input in the emulator window was not tried by hand
  (unattended run). The opening song has no subtitles planned; say if you want its lyrics translated.
