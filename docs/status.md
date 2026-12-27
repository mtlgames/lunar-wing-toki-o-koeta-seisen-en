# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (not started). Phases 0-3 passed 2026-12-28.
- **Done:** setup; recon in `docs/re/` (`tests/test_recon.py`); `tools/tim.py sweep` makes the image sheets.
  Identity build: the disc unpacks and packs back byte for byte (`tests/test_identity.py`, which also proves a
  file passed to `build.pack()` reaches the image).
  Debug tool (`tools/debug/`): `warp.lua` reaches 551 scenes from a cold boot (every story scene, map, battle,
  episode card, airship, shop, save/load, endings, staff roll), `regen.py` proves them all plus two edited saves,
  `save.py` edits a memory card, `view.py` shows any story message in the game's box.
- **Next (phase 4):** extract the text to `script/` with a roundtrip test: `BIN/SC.ALL` first (`docs/re/text.md`,
  `tools/scripts_data.py`), then the strings in `BATTLE`, `MCARD`, `VISUAL` and `FNTOUT`. Check what `/` means
  in the script before extracting.
- **Debug tool, not covered yet:** `view.py` draws story messages only (16x3 box). `BATTLE`/`MCARD`/`VISUAL` menu
  and affection strings are reached by scene, not by id: add them to the viewer in phase 5 if the marker build
  needs it. Battle submenus are opened for one battle (step 0x0E). Lose-battle flow is not forced (battle steps
  0x52, 0x89 and 0xA6 end on GAME OVER by themselves).
- **Open bugs:** none. PCSX-Redux crashes at the opening movie without the `8Megs` setting (an emulator bug, worked
  around: `docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Keyboard input in the emulator window was not tried by hand
  (unattended run). The opening song has no subtitles planned; say if you want its lyrics translated.
