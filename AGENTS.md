# Lunar Wing: Toki o Koeta Seisen (PS1, SLPM-86777) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; `python tools/skill.py` prints the directory holding its SKILL.md). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Once per clone: `git config core.hooksPath tools/hooks`
- Build:    `python -X utf8 tools/build.py`        -> build/lunar_wing_en.cue + .bin (checks the dump against `rom.sha1` first; `--identity` must reproduce the dump)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Disc:     `python -X utf8 tools/check_build.py`  (phase 7: check, build, compare with the dump, `tools/tour.py`)
- QA:       `python -X utf8 tools/check_qa.py`  (phase 8: `tools/qa_story.py` and `tools/qa_battle.py` replay what changed and compare every letter on screen; review sheets with `--sheets`, then `qa_gate.py init`, `vqa.py`: `docs/status.md`)
- Text and graphics: `python -X utf8 tools/check_translation.py` (phase 6 check); redraw with `tools/gfx.py`, `tools/staffroll.py`, `tools/opening.py` (texts in `gfx/*.tsv`); text fixes `tools/batches.py fix FILE`, reviews `tools/review.py`
- Setup:    `python -X utf8 tools/doctor_check.py` (phase 0 check, boots the original disc)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/lunar_wing_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/lunar_wing_en.cue --out work/qa/warp --debugger --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 1500 --sheet` (names: `tools/debug/scenes.tsv`; never ask the user to play to a scene)
- All scenes: `python -X utf8 tools/debug/regen.py [--rom build/lunar_wing_en.cue]` (phase 2 check; `gen_scenes.py` rewrites the list)
- Show text:  `python -X utf8 tools/debug/view.py "#SS_01:0" ...` (any story message in the game's box)
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` -> release/ (gates, patch, verify, zip; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/Lunar Wing - Toki o Koeta Seisen (Japan).cue` + `.bin` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked tree: `work/disc/tree`, layout `work/disc/layout.xml` (`tools/build.py` makes both).
- Emulator: this repo's own copy in `tools/pcsx/` (PCSX-Redux QA fork qa-3, https://github.com/mtlgames/pcsx-redux/releases/tag/qa-3), BIOS `tools/bios/scph5500.bin`. Other tools: mkpsxiso v2.30, armips v0.11.0, xdelta3 v3.1.0. All gitignored; restore with `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" pcsx|psx-bios|mkpsxiso|armips|xdelta3 [--version V]`, then copy `tools/emu-config/pcsx.json` to `tools/pcsx/`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Images: `python -X utf8 tools/tim.py sweep` -> `work/sweep/`. Text: `script/` (`tools/textmap.py extract --force`). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- The emulator needs `8Megs` on (`tools/emu-config/pcsx.json`): without it, it crashes at the opening movie with exit 3221225477, an emulator bug (`docs/skill-gotchas.md`).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
