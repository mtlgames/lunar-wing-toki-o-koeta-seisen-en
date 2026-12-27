# Reverse-engineering notes

One file per subsystem. Every finding says how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing test. Name the test or savestate.
- **static** - read from the file or the disassembly, not yet seen at run time. Promote to verified before code
  depends on it.
- **guess** - and why it seems likely.

Addresses are for the dump in `rom.sha1` unless a note says otherwise. Proof: `tests/test_recon.py`.

| File | Covers |
|---|---|
| [disc.md](disc.md) | disc layout, programs, game flow, save data, archives, earlier translations, fonts, movies |
| [text.md](text.md) | encoding, script format, control codes, scene table, renderer, battle and menu text, free space |
| [markers.md](markers.md) | English font, byte budgets, shared windows, marker build and proof shots |
| [graphics.md](graphics.md) | every piece of Japanese drawn as graphics |
