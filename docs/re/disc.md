# Disc, programs, archives

## Earlier translations
None found (web search 2026-12-28, English and Japanese titles). Nothing to reuse; no official English names.
The game: Shoeisha (developed with Takara as distributor), 2001, tactics RPG with dating-sim events. Voiced.

## Disc (verified: identity build reproduces the dump)
One MODE2/2352 track. `SLPM_867.77` loads the other programs from `\BIN\` (static): `TITLE`, `TITLE_P`, `VISUAL`
(story scenes), `BATTLE`, `SHIP` (airship room menu), `WORLD` (world map), `EP` (episode cards), `MCARD` (memory
card), `SSMOVIE0/1`, `FNTOUT` (prints story flags and affection values: looks like a leftover debug screen).
All load at 0x80020000 except the 0x800-byte header; each is a separate program, not an overlay.

## Game flow (verified: the warp, tools/debug/warp.lua)
The main program (`SLPM_867.77`, stays loaded at 0x80011000) walks one linear table at 0x80017DAC: 2 bytes per step
(kind, parameter), ended by kind 99. The step number is the halfword at 0x800105AE (state struct 0x80010400 +0x1ae);
the loop reads it at 0x80011AC0. Kinds: 0 world map (`WORLD`), 1 a `VISUAL` scene picked from stats, 2 story scene
(`VISUAL`, parameter = scene id; steps 0x01, 0x2C, 0x55, 0x7D, 0x9D show the `EP` episode card first), 3 battle
(`BATTLE`; parameter block at 0x80010000: +0 = 0 battle / 1 shop, +2 = battle id). New game starts at step 1.
- Reaching step 0x9D runs `SSMOVIE0`, step 0xAC `SSMOVIE1` (staff roll); step 0xAB then shows the epilogue
  narration and "fin".
- After `WORLD`, the high byte of state +0x23a says what was chosen: 4 = Mirka's shop (`VISUAL` greeting scene 379,
  `BATTLE` in mode 1, `VISUAL` farewell +5), 5 = save (`MCARD`).
- `VISUAL` looks its scene id up in the table just before 0x80029548 (register a1).
- `FNTOUT` is loaded by nothing (checked: no reference to its path string); the warp loads it by force.

## Save data (verified: an edited card loads)
The save block holds the icon, then the state struct 0x80010400.. at card-block offset 0x200. No checksum. Known
fields: +0x1ae flow step (u16), +0x198 money (u32). `tools/debug/save.py` edits them.

## Archives (verified: test_recon.py)
- `.PAC`: header `name[12]`, `u32 count`, 16 zero bytes; then `count` entries of 0x20 bytes: `name[16]`,
  `u32 size`, `u32 sectors`, `u32 start sector`, `u32 0`. Data is uncompressed, sector-aligned.
- `BIN/BGALL.TIM`: 136 slots of 0x3C800 bytes, each a 512x480 8bpp TIM (slot 134 is 256x120); the slot's tail holds
  stale bytes.
- `BIN/SPALL.TIM` (character sprites), `BIN/WSE.DAT`: TIMs back to back.
- No compression seen anywhere: all text and most images are readable as they are.

## Fonts (static; test_recon.py finds the stubs)
`BATTLE`, `VISUAL`, `MCARD`, `FNTOUT` call BIOS `Krom2RawAdd` (B0:51h) for 16x15 1bpp kanji-ROM glyphs. There is no
game font file. `WORLD`, `SHIP`, `TITLE*` draw text as images only.

## Movies and voice
- `XA/LUNA_OP.STR`: opening song; frames 71-191 show the logo with its two Japanese lines (graphics.md G12), no other
  text. `XA/SOUNYUU.STR`: airship CG, no text. (Both viewed at 1.5 to 2 frames a second.)
- `XA/STAFFEND.STR`: staff roll with Japanese names burned into the video (see graphics.md).
- STR sectors are 2336 bytes: `$SKILL/scripts/str2352.py` before `ffmpeg -f psxstr`.
- `BIN/XAALL.XA`, `DATA/PACKAGE/1MOVEFF.XA`: voice and effects audio.
