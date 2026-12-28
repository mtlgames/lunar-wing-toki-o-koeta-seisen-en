# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: passed 2026-12-28, as are phases 0-8. v1.0 published 2026-12-28 and the repo made public (D26):
  https://github.com/mtlgames/lunar-wing-toki-o-koeta-seisen-en/releases/tag/v1.0 (the zip is also in `release/`, not
  in git). Patch SHA-1 b15cbb49283eabef46c090383e3c8f028e9d980a, patched disc SHA-1
  6c3310fb68dfe331617db4748418db5bda4a1d4a. Next: bug reports (`gh issue list --label bug`).
- **Disk cleaned after v1.0:** `build/`, `work/disc/`, the tour frames and the pcsx, armips and xdelta3 downloads are
  deleted. Before new work, restore the tools (`AGENTS.md`, Paths) and run `tools/build.py`; the next QA tours replay
  every scene once.
- **Release:** `tools/release.py --version 1.0 --force` runs `check_build.py`, smoke, the QA gates and `check_qa.py`,
  then patches, re-applies, audits and zips. The zip's README is `docs/release/README.md`. Playtest: `docs/bugs.md`.
- **Build:** `tools/build.py` makes the English disc (`tools/english.py` for text, then `gfx.py`, `staffroll.py`,
  `opening.py`). `tools/check_build.py` (phase 7) runs tests and lint, builds, compares the disc with the dump and
  runs `tools/tour.py` (smoke plus nine cold-boot routes into `work/qa/tour/`). Notes: [engine](re/markers.md).
  The comparison is exact (one `romdiff` write per field, every reader of a moved string via `tools/readers.py`, story
  lines, redrawn pictures, `jp_left.py` with reasons in `tools/jp_known/`). A new write in the build or a new leftover
  run fails it until it is listed there. Movies must equal the redraw with their headers unchanged, and after the
  tour `boxes.py` gates the final English (`work/qa/tour/text.tsv`, shots from the tour).
- **QA (phase 8):** `tools/check_qa.py`. `tools/qa_story.py` plays all 573 scene runs and compares each of the 5,280 boxes
  on screen with the script, letter by letter; `tools/qa_battle.py` does the same for 840 item, unit, class, objective,
  menu and Memory Card texts, and walks the menus, maps, ships, shop, saves, a won and a lost battle, both movies and
  the staff roll. Both replay only what changed. Texts no player sees: `docs/text_unshown.tsv`, with reasons.
- **After a text or picture change:** build; run both tours with `--sheets`; then
  `qa_gate.py init work/qa/manifest.tsv work/qa/sheets/story work/qa/sheets/battle --glob "*.png" --build build/lunar_wing_en.bin`,
  `qa_gate.py todo work/qa/manifest.tsv work/qa/verdicts --out-dir work/qa/chunks`,
  `vqa.py codex work/qa/chunks/*.txt --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md --glossary glossary.md`;
  end with `tools/check_qa.py`. Don't build while a tour runs, or start a second copy of a tour (same folders).
- **What the tours do not cover:** battles other than the first are entered, not played to the end; magic and skill
  animations of late units; the console's own card screen (it shows the save title "LUNAR WING", read back from the saved
  card only). The phase 9 playtest did not reach these either.
- **Phase 7 review, Minor, open:** `jp_left.py` in the check scans the three translated overlays, SC.ALL and SLPM, not
  INIT.EXE or the other overlays, and not short kanji-only runs (`--kanji-runs --min 2`; the reviewer found only old
  copies of moved strings and the debug-only FNTOUT, no live line).
- **Text fixes:** `batches.py fix FILE`, then `batches.py chapters`, `qa_gate.py init`, `tools/review.py story`
  (`tools/check_translation.py` fails until the changed chapters have a verdict again). Reviews and verdicts are in
  `work/`, which is not in git. 13 Minor notes of the last story round are kept (`docs/decisions.md` D17).
- **Debug tool:** `view.py` draws story messages only (16x3 box); for the English pass
  `--rom build/lunar_wing_en.cue --script-file work/disc/patched/lunar_wing_en/BIN/SC.ALL` and `#SS_xx:n` ids (file
  offsets differ). Battle and Memory Card texts: `tools/qa_battle.py` with the viewer names it prints in `--help`.
  `tools/debug/stress.lua` fills the purse and the party.
- **Open bugs:** none known. PCSX-Redux crashes at the opening movie without the `8Megs` setting (an emulator bug,
  worked around: `docs/skill-gotchas.md`). That setting also gives 8 MB of RAM, so a bug from writing above 2 MB
  would not show.
- **Waiting on the user:** nothing blocking. The published patch carries (`docs/decisions.md` D25)
  40.9 MB, mostly staff roll frames encoded again with English credits, some over the game's artwork. Keyboard input
  in the emulator window was not tried by hand (unattended run). The opening song has no subtitles planned; say if
  you want its lyrics translated. Some staff names have several possible readings and no source: the guesses are in
  `docs/decisions.md` D11.
