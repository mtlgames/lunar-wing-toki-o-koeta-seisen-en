# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- references/platform-ps1.md §Emulator: PCSX-Redux (QA fork qa-1 to qa-3) dies with 0xC0000005 or 0xC0000374 when a CD-ROM DMA targets a RAM mirror above 2 MB (here 0x007BFF78, 0x800 bytes, at the opening movie) and crosses a 64 KB page. `DynaRecCPU::Clear` looks the page up in the block table, gets the 0x4000-entry `m_dummyBlocks` and writes past its end, over the GPU object. Found with a hardware write watch on the GPU vtable pointer. Workaround: `{"emulator": {"8Megs": true}}` in `tools/pcsx/pcsx.json` (emu.py runs the emulator in portable mode, so every skill tool picks it up). The real fix belongs in the fork: mask RAM addresses or bound the range in `Clear`.
- references/platform-ps1.md §Emulator: with `8Megs` the RAM above 2 MB is real memory, not a mirror as on a retail console. A bug that depends on mirroring will not show in this setup.
- scripts/emu.py: `--emu-arg` is ignored for PS1 discs (only PSP and PS2 use it); emulator settings go in `tools/pcsx/pcsx.json`.
