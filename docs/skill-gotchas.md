# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- references/platform-ps1.md §Emulator: PCSX-Redux (QA fork qa-1 to qa-3) dies with 0xC0000005 or 0xC0000374 when a CD-ROM DMA targets a RAM mirror above 2 MB (here 0x007BFF78, 0x800 bytes, at the opening movie) and crosses a 64 KB page. `DynaRecCPU::Clear` looks the page up in the block table, gets the 0x4000-entry `m_dummyBlocks` and writes past its end, over the GPU object. Found with a hardware write watch on the GPU vtable pointer. Workaround: `{"emulator": {"8Megs": true}}` in `tools/pcsx/pcsx.json` (emu.py runs the emulator in portable mode, so every skill tool picks it up). The real fix belongs in the fork: mask RAM addresses or bound the range in `Clear`.
- references/platform-ps1.md §Emulator: with `8Megs` the RAM above 2 MB is real memory, not a mirror as on a retail console. A bug that depends on mirroring will not show in this setup.
- scripts/emu.py: `--var KEYS=...` is refused (a driver global); a warp that queues its own presses needs another name (here `WKEYS`, then `L.press`).
- scripts/lua/pcsx_lib.lua: writing `pc` from an exec breakpoint does nothing under the interpreter; patch a jump into RAM instead. Writing a GPR (`r.a0 = x`) does work.
- scripts/scene_states.py: with `8Megs` each PCSX state is 22 MB (12 GB for 551 scenes); `tools/debug/regen.py` empties them and keeps the file as the `--resume` marker.
- scripts/emu.py: `--emu-arg` is ignored for PS1 discs (only PSP and PS2 use it); emulator settings go in `tools/pcsx/pcsx.json`.
- references/platform-ps1.md: when widening the Shift-JIS lead-byte range, patch the measure loop too. BATTLE hung on its first confirmation because an unrecognised lead advanced the width scanner by zero bytes.
- references/platform-ps1.md: PCSX with 8Megs puts the stack at 0x807ffxxx. Masking a stack pointer to 2 MB in a Lua trace read the wrong memory.
- references/platform-ps1.md: on Windows, Unicorn mem_map triggers pytest's fault handler even when emulation succeeds. Running the hook test in a checked child process avoids the false crash report.
- references/graphics.md §Survey: a TIM marked 16bpp can hold 4bpp 16x16 tiles with one 16-colour palette each; its "palette" block is then the palettes. Found by drawing tile n with row n of that block (docs/re/graphics.md here).
- references/graphics.md §Edit: text in a movie that only fades needs no inpainting: add weight * (new card - old card) to each frame, with the weight measured from the letters' edges.
- references/platform-ps1.md: STR bitstream version 3 codes each block's DC as a difference from the last block of the same component, so after changing one block assemble the whole frame again; the AC bits of the other blocks can be copied. `tools/mdec.py` here does it.
- scripts/emu.py: `--state-in` with a warp savestate gave a black screen; warping with a script works.
- scripts/qa_gate.py verdict: a story chapter goes stale after any text fix, so apply a round's Minor findings together with the Important ones and re-review once.
- assets/batches.py: `chapters` reads any `## heading` with a `scripts:` line; `FILE@57-62` picks scene numbers, which keeps a chapter small enough for one reviewer.
- hooks/guard_bash.py: a Python heredoc is refused as soon as it holds a write to a file or an escape; write scratch scripts with the Write tool from the start.
- references/graphics.md §Survey: list every movie frame range with text as its own survey row, the title logo too: the opening movie here was noted as "with the logo" in the disc notes, got no row, and the phase check passed without it.
- assets/batches.py: English written outside the batches (name and item tables through `fix`) never reaches the batch reviewer, and no gate says so: 809 rows here. This repo's copy has `split --translated` (batches for them) and `coverage` (fails while a row was in no reviewed pairs file); `pairs` also shows a table row's box and size, or the reviewer suggests names that don't fit.
- references/graphics.md §Edit: a movie logo on black that zooms with light trails can be cleaned frame by frame: black, plus what lies behind the letters taken from the cleaned still frame and scaled (`tools/opening.py`).
- references/emulator-qa.md §Tours: a game may draw its text off screen and show the box 16 or more frames later, longer when portraits cross-fade. Wait after the draw hook, compare the shot with the font letter by letter, and replay only the runs that differ with a longer wait.
- references/emulator-qa.md §Tours: chain scenes in one boot (set the scene id in a register when the game looks it up): 573 runs took about 40 boots. End a scene at the hand-over, or one that never ends takes the rest of its boot with it.
- references/emulator-qa.md §Tours: a retry press while an earlier press is still queued piles up and skips the next box or choice; count the queued frames before pressing again.
- references/emulator-qa.md §Tours: the hash that skips unchanged runs should leave out strings a run never shows. Hashing the whole program replayed 573 scenes for two words.
- references/platform-ps1.md: a viewer that puts one string after another into a window fills the game's glyph cache and shows wrong letters that play never does; empty the cache between strings.
- scripts/inkbox.py: a drop shadow counts as part of a centred label but not as ink; take its width off the rect's right side.
- references/emulator-qa.md §Agent playtest: a check that compares letters with the screen passed a Memory Card font that drew m as a solid block; only a playtester reading the screen found it.
