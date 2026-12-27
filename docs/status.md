# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: next. Phases 0-6 passed 2026-12-28.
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
- **Translation (phase 6):** of the 6,292 entries, 6,242 have English in `script/`; the other 50 stay as they are: 47
  debug strings (`script/keep_jp.txt`) and three empty messages of `#SS_92` (`05:12a71`, `05:12af9`, `05:12b99`), whose
  voice cues nobody has listened to. `tools/check_translation.py` is the check (about a minute, 90 s when the staff roll
  has to be drawn again). After any text fix: `batches.py chapters`, `qa_gate.py init`, `tools/review.py story`.
- **Reviews (codex, `tools/review.py`; reports and verdicts in `work/`, which is not in git), two separate passes:**
  - Accuracy, line by line against the Japanese: 52 batches. 5,779 entries were read; the other 463 have the same Japanese,
    box, speaker and English as one that was. `batches.py coverage` counts this and is part of the phase check. b048-b052
    are the 809 names, items, objectives and card messages first translated outside the batches.
  - Story, in order: 18 chapters, all with a current verdict; chapter 18 (all table text) was read again after the
    fixes to b048-b052.
- **Phase 6 review (2026-12-28):** failed twice. Round 1: three Important and four Minor findings, fixed. Round 2: the 809
  rows without an accuracy review, now done, and three Minors: the shop prompt and equipment label are reworded, two of the five notes wrongly ticked in
  `docs/polish.md` are applied and the three story ones are open again. Rulings from it: `docs/decisions.md` D16.
- **Graphics (phase 6):** G1-G12 are drawn by `tools/gfx.py`, `tools/staffroll.py` and `tools/opening.py`; sheets in `build/gfx/`. Seen on
  the sheets only: none of it, and none of the English text, has been in the game yet.
- **Next (phase 7):** the list in `docs/re/markers.md` ("To do in phase 7"): story text with extra pages, moving long
  program strings, wider element tag, shared letter cells, `gfx.edits()`, `staffroll.edits()` and `opening.edits()` in `build.edits()`.
  First prove which RAM is free, the moved strings depend on it. Then rule or apply the 25 open Minor notes in
  `docs/polish.md` and review those chapters again.
- **Debug tool, not covered yet:** `view.py` draws story messages only (16x3 box). `BATTLE`/`MCARD`/`VISUAL` menu
  and affection strings are reached by scene, not by id. Battle submenus are opened for one battle
  (step 0x0E). Lose-battle flow is not forced (battle steps
  0x52, 0x89 and 0xA6 end on GAME OVER by themselves).
- **Open bugs:** none. PCSX-Redux crashes at the opening movie without the `8Megs` setting (an emulator bug, worked
  around: `docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Keyboard input in the emulator window was not tried by hand
  (unattended run). The opening song has no subtitles planned; say if you want its lyrics translated.
  Some staff names have several possible readings and no source: the guesses are in `docs/decisions.md` D11.
