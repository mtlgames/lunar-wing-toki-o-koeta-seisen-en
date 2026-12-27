# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started). Phases 0 and 1 passed 2026-12-28.
- **Done:** setup; recon in `docs/re/` (encoding, scene table, renderer, archives, graphics survey G1-G11),
  `tests/test_recon.py` proves it. `tools/tim.py sweep` makes the image sheets. `tools/routes/newgame.txt` with
  `--mash 90 --mash-key circle` reaches the first story scene (about frame 10800) and the airship tour.
  `tools/build.py --identity` already gives a byte-identical disc; phase 3 still needs it as a test.
- **Next (phase 2):** a warp that reaches any of the 460 scenes, plus menus, battle, world map, endings and the
  staff roll. Leads: `VISUAL.EXE`'s scene table at 0x80040A44 (poke the scene id at run time);
  `SLPM_867.77`'s program list (`BIN\*.EXE`); `FNTOUT.EXE` prints every story flag, so it shows where the flags
  live and may be a reachable debug screen.
- **Open bugs:** none. PCSX-Redux crashes at the opening movie without the `8Megs` setting (an emulator bug, worked
  around: `docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Keyboard input in the emulator window was not tried by hand
  (unattended run). The opening song has no subtitles planned; say if you want its lyrics translated.
