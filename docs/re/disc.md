# Disc, programs, archives

## Earlier translations
None found (web search 2026-12-28, English and Japanese titles). Nothing to reuse; no official English names.
The game: Shoeisha (developed with Takara as distributor), 2001, tactics RPG with dating-sim events. Voiced.

## Disc (verified: identity build reproduces the dump)
One MODE2/2352 track. `SLPM_867.77` loads the other programs from `\BIN\` (static): `TITLE`, `TITLE_P`, `VISUAL`
(story scenes), `BATTLE`, `SHIP` (airship room menu), `WORLD` (world map), `EP` (episode cards), `MCARD` (memory
card), `SSMOVIE0/1`, `FNTOUT` (prints story flags and affection values: looks like a leftover debug screen).
All load at 0x80020000 except the 0x800-byte header; each is a separate program, not an overlay.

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
- `XA/LUNA_OP.STR`: opening song with the logo; no other text. `XA/SOUNYUU.STR`: airship CG, no text.
- `XA/STAFFEND.STR`: staff roll with Japanese names burned into the video (see graphics.md).
- STR sectors are 2336 bytes: `$SKILL/scripts/str2352.py` before `ffmpeg -f psxstr`.
- `BIN/XAALL.XA`, `DATA/PACKAGE/1MOVEFF.XA`: voice and effects audio.
