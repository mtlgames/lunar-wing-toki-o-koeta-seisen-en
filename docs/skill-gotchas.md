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
