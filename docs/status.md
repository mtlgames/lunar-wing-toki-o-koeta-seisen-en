# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Phases 0-4 passed 2026-12-28.
- **Extract:** `tools/textmap.py extract` wrote `script/` (6,292 entries, about 139,000 characters; format in
  `docs/re/text.md`); `tests/test_text.py` checks the byte roundtrip and that no kana is left outside it.
- **Done:** setup; recon in `docs/re/` (`tests/test_recon.py`); `tools/tim.py sweep` makes the image sheets.
  Identity build: the disc unpacks and packs back byte for byte (`tests/test_identity.py`, which also proves a
  file passed to `build.pack()` reaches the image).
  Debug tool (`tools/debug/`): `warp.lua` reaches 551 scenes from a cold boot (every story scene, map, battle,
  episode card, airship, shop, save/load, endings, staff roll), `regen.py` proves them all plus two edited saves,
  `save.py` edits a memory card, `view.py` shows any story message in the game's box.
- **Next (phase 5):** replace the fixed-grid full-width renderers with a font that draws ASCII (story box
  0x8002633C in `VISUAL`; also `BATTLE`, `MCARD`), then a marker build and the width gate. To watch:
  `#N` names are compared with strings in `VISUAL.EXE` (translate both alike), `BATTLE` has its own glyph table,
  program strings have a fixed `cap` unless their pointers are found.
- **Debug tool, not covered yet:** `view.py` draws story messages only (16x3 box). `BATTLE`/`MCARD`/`VISUAL` menu
  and affection strings are reached by scene, not by id: add them to the viewer in phase 5 if the marker build
  needs it. Battle submenus are opened for one battle (step 0x0E). Lose-battle flow is not forced (battle steps
  0x52, 0x89 and 0xA6 end on GAME OVER by themselves).
- **Open bugs:** none. PCSX-Redux crashes at the opening movie without the `8Megs` setting (an emulator bug, worked
  around: `docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Keyboard input in the emulator window was not tried by hand
  (unattended run). The opening song has no subtitles planned; say if you want its lyrics translated.
