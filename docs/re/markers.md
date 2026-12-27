# English engine spike

Run `python -X utf8 tools/marker.py check` from the root. It builds `build/marker.cue`, runs the title smoke
test, then cold boots PCSX-Redux in interpreter mode for each measurement. It checks draw logs, the title in
an actual in-game save, ASCII viewer shots, and `boxes.py work/marker/text.tsv docs/boxes.tsv`.
Use `python -X utf8 tools/marker.py build` for the disc alone. The marker disc stays separate so later
checks can run without replacing an English candidate.

The 6,245 entries include 10 comparison strings and the card title. The remaining 6,234 visible entries have
one or more destinations in [boxes.tsv](../boxes.tsv). The 47 FNTOUT debug strings stay excluded per
`script/keep_jp.txt`. The marker build reads the original extraction, so adding English to the JSON files
will leave this regression test reproducible. Each dialogue and choice row carries the original offset ID.
Other strings use short base-36 IDs from `work/marker/ids.tsv`. Repeated name comparisons use the corresponding
name marker. Positions in the rebuilt SC.ALL shift as names grow. Use the original IDs to look up translations.

## What the tour proves

The shots in `work/marker/` measure the English grid. The gate covers all exported strings by layout, with
representative draws in the emulator. It does not visit each line, each enemy, or every branch and error
dialog. Graphics such as the command hints on the deployment screen are separate work in [graphics.md](graphics.md).
Use a fresh tour for final English. A passing width check alone cannot detect a missing glyph or a clipped
sprite. Inspect the two `ascii/view_*.png` shots when changing the font. They exercise all printable ASCII,
double spaces, adjacent capitals and descenders, and a short odd-length last row.

The second Lua script, `tools/debug/text.lua`, traces the text passed to the game. With `STRESS=true` it
substitutes full-width test strings for short HUD, equipment and mission labels just before drawing.
The effect is confined to the emulator. The markers on disc also fill the dialogue, choice and description
grids, including pages where the Japanese uses only a few glyphs. The normal save, shop, choice and affection
flows run with real substitutions. `tools/debug/mips.py BATTLE 464c8 465a0` displays a range using Capstone.

## Font and hook locations

Two ASCII characters occupy one original glyph. Both bytes have bit 7 set (A0 to FE), leaving commands,
line endings and format controls distinct. An odd run takes a trailing space. Use even-length chunks at joins
or include the space in the wording. Bare ASCII is still meaningful to the game's formatters.

SLPM remains resident. Its startup at 80017C1C clears BSS through 8001BA5F. The build extends the executable
by seven sectors, updating the load length to end at 8001D000, below the overlay start at 80020000. Code
starts at 8001C000, font rows at 8001C200 and 8001C800, scratch at 8001CE00. Never use the old states for
this disc. The programs themselves stay at their original sizes. See `tools/asm/pairs.asm` and
`tools/letters.py`. Addresses here are RAM addresses, with hex file offsets below for individual strings.

- VISUAL calls the new lookup at 80029A98. It returns a BIOS-shaped bitmap, retaining the original BIOS
  fallback for CRLF, spaces, digits and the P after points. The jump at 800263C8 skips two shifted copies
  that filled in the small gaps in m, W and #. The font draws strokes with room for those gaps.
- MCARD calls the same bitmap compositor at 800230C4 and 800232F4. The title at file 0830 goes to the
  console save header rather than the game renderer. Use full-width Latin in cp932, at most 15 characters
  in place. The check reads it back from card offset 2004.
- MCARD's renderer at 800232A4 emboldens (verified on the built disc): it draws each glyph again one pixel to the
  right, which filled the gaps of m and M. The build jumps over that pass (80023430) and moves the two shadow passes
  from two pixels to one (80023348, 80023404). The other renderer (80023074) never emboldened.
- BATTLE selects its own 12×12 cache at 80029A38. The lookup at 80045A74 takes a little-endian pair and
  returns eleven rows with bit 0 leftmost. The twelfth row accommodates the game's shadow. Both draw
  (800460B8) and measure (800464FC) now accept the expanded lead range. The unused 16-pixel path still
  uses the original BIOS. No change to the 441-entry glyph cache.

## Applying the limits

Always check both encoded bytes and the drawn rows. One half cell is one ASCII character, including padding.
Use `marker.groups` for shared windows and `marker.drawn` for display substitutions. The grid does no English
word wrapping. Preserve all page, speaker and choice commands. Keep all program format tokens in order.

- Store story pages prewrapped at 32 letters per row. Always write three rows (four
  Japanese entries have only two, see below). Normalize the four uneven final rows to 32 bytes. Each choice takes exactly 20 bytes before CRLF.
  Speaker and place plates take up to 14 letters. Compare the ten names byte-for-byte against the records
  linked by `dup`. Some comparison literals need relocation for longer spellings.
- Affection prefixes at file 1C04, 1C28, 1C4C, 1C70, 1C94, 1CB8 have fixed insertion offsets of 26, 20, 20,
  18, 22, 20 bytes respectively. Pad the remainder of the 32-byte row with spaces. The game inserts up to
  two full-width digits and a P, then copies the direction to row two (80027C78–80027E38).
- BATTLE item records have room for 16 bytes. Every byte immediately after the field is already zero,
  including the 59 original 16-byte names. Preserve it. This overrides the conservative extracted cap of 15.
  Unit names use all 16 bytes with space padding. Class names have 10 usable bytes before the separator and
  quantity. The two empty-slot strings at 6BF74 and 6BFA8 are copied as four bytes plus a terminator
  (8002CB8C, 80030658). More letters leave stale text in the destination.
- The seven elements fit one pair within the three-cell tag. To use longer English words, widen or reposition
  the tag and move the literals before fitting the translations. The temple at 6C090 belongs to FIELD.
  The purchase prompt starts at x96 and reserves two full-width digits. Colour changes take no screen space.
- In MCARD, %1 expands to the card noun and %s can include its slot. The build writes "Memory Card" in place of %1
  (`english.NOUN`): the game's own expansion pads it to 12 bytes, which left a double space or "Card ." on screen.
  Keep each message at 32 bytes or less (`english.overflow` measures).
  The renderer is at 80025540 (rows in a1-a3), the expansion at 80025460. Yes and No start eight VRAM words apart. More than four letters of Yes run into No.
  Keep the two option lengths and the 22-letter selector budget separate from the centred prompts.

## Extra pages in a story message (verified in game, shots in `work/qa/pages/`)

A message may take more boxes than the Japanese: after its `#K` + CRLF insert `#T0000` + CRLF, the new rows and another
`#K`. The speaker, face and window stay. `script/` marks the break as `[p]`; `tools/fitter.py` allows up to three pages.

## English insertion (`tools/english.py`; `tools/check_build.py` checks the disc)

- Story pages are rows of 32 letters; `[p]` becomes another box. Other commands are untouched. Every page has three
  rows, also in the four messages where the Japanese has two: the game copies three, so the next command line showed.
- Yes/No prompts keep No in the column of いいえ: the hand cursor has two fixed places.
- A program string longer than its field moves to 8001D000-8001E800 (SLPM is extended to hold it; 59 strings,
  1.3 KB of 6 KB). Its data word is rewritten, or the low half of the `addiu` (the `lui` 8002 stays). One string is
  reached through a distant `lui` (`english.FAR`). No program refers to 8001BA60-8001FFFF, and the tour fails if the
  game writes over the code, fonts or strings there (`tools/debug/ram.lua`; seen on its nine routes only).
- Element tag: the brackets moved into the seven element strings, the tag became `%s`, and it starts 12 px further
  left (`addiu a2` at BATTLE file 0x16924) so that `[Water]` ends where `【水】` did.
- Unit and item names over 16 letters draw `ll li il ni l<space> ri` in one cell each, in the slots `@^_\`{|`
  (`letters.SLOTS`; 17 names).
- `+%d` and `-%d` of the map element bonus keep the original full-width bytes.
- `SLPM_867.77` grew, so `SYSTEM.CNF` and the three movies moved by 10 sectors. The game opens movies by path.
