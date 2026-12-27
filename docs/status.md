# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: next. Phases 0-7 passed 2026-12-28.
- **Build:** `tools/build.py` makes the English disc (`tools/english.py` for text, then `gfx.py`, `staffroll.py`,
  `opening.py`). `tools/check_build.py` (phase 7) runs tests and lint, builds, compares the disc with the dump and
  runs `tools/tour.py` (smoke plus nine cold-boot routes into `work/qa/tour/`). Notes: [engine](re/markers.md).
  The comparison is exact (one `romdiff` write per field, every reader of a moved string via `tools/readers.py`, story
  lines, redrawn pictures, `jp_left.py` with reasons in `tools/jp_known/`). A new write in the build or a new leftover
  run fails it until it is listed there. Movies must equal the redraw with their headers unchanged, and after the
  tour `boxes.py` gates the final English (`work/qa/tour/text.tsv`, shots from the tour). The Critical and Important
  findings of both phase 7 reviews are fixed (2026-12-28).
- **Phase 7 review, Minor, open:** `jp_left.py` in the check scans the three translated overlays, SC.ALL and SLPM, not
  INIT.EXE or the other overlays, and not short kanji-only runs (`--kanji-runs --min 2`; the reviewer found only old
  copies of moved strings and the debug-only FNTOUT, no live line).
- **Cosmetic, open:** the Memory Card noun is padded to 12, so messages show a double space around it ("the  Memory
  Card ."). Fits its window; phase 8 may reword.
- **Seen in the game (tour shots, looked at once):** story box, choices, affection box, shop, save screens, equip
  and item panels, mission card, system menu. **Not yet seen:** any redrawn graphic, either redrawn movie, an extra
  page from the real script, a shared-cell name, an element tag other than `[None]`, most moved strings.
- **Next (phase 8):** QA tour over every changed scene with the debug tool, visual-QA verdicts through
  `$SKILL/scripts/vqa.py` or `review_agent.py` (codex), every graphics row in a zoomed cold-boot shot, stress saves,
  `textcover.py`. Write the tour manifest to `work/qa/manifest.tsv` (the phase check names it).
  `tools/marker.py`'s HUD substitutions are off in `tour.py`.
- **Text fixes:** `batches.py fix FILE`, then `batches.py chapters`, `qa_gate.py init`, `tools/review.py story`
  (`tools/check_translation.py` fails until the changed chapters have a verdict again). Reviews and verdicts are in
  `work/`, which is not in git. 13 Minor notes of the last story round are kept (`docs/decisions.md` D17).
- **Debug tool, not covered yet:** `view.py` draws story messages only (16x3 box); for the English pass
  `--rom build/lunar_wing_en.cue --script-file work/disc/patched/lunar_wing_en/BIN/SC.ALL` and `#SS_xx:n` ids (file
  offsets differ). `BATTLE`/`MCARD`/`VISUAL` menu and affection strings are reached by scene, not by id. Battle
  submenus are opened for one battle (step 0x0E). Lose-battle flow is not forced (battle steps 0x52, 0x89 and 0xA6
  end on GAME OVER by themselves).
- **Open bugs:** none known. PCSX-Redux crashes at the opening movie without the `8Megs` setting (an emulator bug,
  worked around: `docs/skill-gotchas.md`). That setting also gives 8 MB of RAM, so a bug from writing above 2 MB
  would not show.
- **Waiting on the user:** nothing blocking. Keyboard input in the emulator window was not tried by hand
  (unattended run). The opening song has no subtitles planned; say if you want its lyrics translated.
  Some staff names have several possible readings and no source: the guesses are in `docs/decisions.md` D11.
