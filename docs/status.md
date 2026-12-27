# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Phase 0 passed 2026-12-28.
- **Done:** tools, BIOS and emulator in `tools/`, build, check and boot route, project notes. The boot route reaches the title menu (NEW GAME / CONTINUE). `tools/build.py --identity` already gives a byte-identical disc; phase 3 still needs it as a test.
- **Known so far (not yet in docs/re):** one MODE2/2352 track, no CD audio. `SLPM_867.77` starts `INIT.EXE`, which runs `\BIN\TITLE.EXE`; the title opens `\DATA\PACKAGE\EVENT.PAC`. Folders on the disc: `BIN`, `DATA`, `XA`. The title logo already has "LUNAR WING" in English, with ルナ・ウイング and 時を越えた聖戦 beside it. No search for earlier patches yet.
- **Next:** phase 1: earlier patches, `.PAC` format and compression, text encoding, pointers, control codes, graphics-text survey, all written to `docs/re/`.
- **Open bugs:** none. PCSX-Redux crashes at the opening movie without the `8Megs` setting (an emulator bug, worked around: `docs/skill-gotchas.md`).
- **Waiting on the user:** nothing blocking. Keyboard input in the emulator window was not tried by hand (unattended run); scripted input reaches the game.
