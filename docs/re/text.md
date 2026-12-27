# Text

## Encoding (verified)
Plain Shift-JIS (cp932) everywhere, no table and no compression. Proof: the first dialogue boxes of a new game
(`tools/routes/newgame.txt`, mash circle) show the text of `#SS_01` in `BIN/SC.ALL` letter for letter.

## Story script: `BIN/SC.ALL` (verified: test_recon.py)
16 blocks of 0x19000 bytes, zero-padded; CRLF lines of `#commands` and text. `VISUAL.EXE` loads one block to
0x800A7000 (static: its file table holds that address).

**No pointers to repoint.** `VISUAL.EXE` holds a table at 0x80040A44 of 460 `(name, block, id)` entries (names like
`#SS_01%`), and the scene is found in its block by name (static; the table matching the blocks is verified, the
search itself is not yet breakpointed). Text may grow or shrink freely inside its block.
Three table names have no script: `#ME_NE01`, `#ME_NE02`, `#ME_PU01`. 18 script headers are in no table.

**Free space:** bytes used per block 0-15: 47153, 69190, 88560, 82372, 32724, 76825, 43008, 918, 6806, 42323, 8670,
39710, 43945, 41186, 24247, 43212 of 102400. The tightest block has 13840 bytes spare. Japanese costs 2 bytes per
character plus full-width padding, so ASCII English should fit (guess until phase 7).

### Commands (meaning is a guess from use unless marked)
| Command | Argument | Meaning |
|---|---|---|
| `#SS_nn`, `#SI_xxnn`, `#SM_..`, `#SH_..`, `#SP_..`, `#ME_..`, `#JS..` | - | scene header (verified for SS_01) |
| `#N<text>` | name | speaker name plate (verified) |
| `#L<text>` | place | place plate, top right (verified) |
| `#T<4 digits>` | id | starts a message (voice line number?) |
| `#K` | - | wait for the button and clear (verified) |
| `#Q<4>` | | choice list: the next lines are options, ended by `#K` |
| `#A<4>` | | branch for one answer |
| `#C #B #M #P #F #E #X #O #W #I` | | portrait, background, music, pose, fade, effect, ? |

Text lines are 16 full-width characters (a few are 10), padded with full-width spaces, 3 lines per message (2 in
four messages). Volume: about 126,000 characters without padding.

### Interpreter (0x80026FC4 in VISUAL.EXE; static, matches every line of SC.ALL: test_text.py)
- `//` starts a comment: the whole line is skipped. All 130 `/` lines are comments.
- `#T` takes its number and skips the rest of its line (`#T1369……` shows nothing extra), then draws the box from
  the next line (after `#X` if present). `#K` ends the message (usually appended to its last row).
- `#Qk00n`: `n` options follow, the last ending in `#K`.
- One line is dead (`Nレシオン` without `#`, block 9 offset 0x2ae8).
- `#N` names are compared (0x80027E54) with ten names held in VISUAL.EXE (file 0x1DAC.., 0x2DE5C..) to set a
  character index. **Translate those with the same English as the name** (`dup` in script/visual.json).

## Extracted script (`tools/textmap.py` → `script/`, proof: tests/test_text.py)
- `story/b00-b15.json` (dialogue and choices, one file per SC.ALL block), `names.json` (speaker and place names,
  once each with every offset), `battle.json`, `mcard.json`, `visual.json`, `fntout.json` (debug screen,
  listed in `keep_jp.txt`).
- `jp` has no edge padding; `layout` keeps [leading, width] per row. `cap` = bytes a program string may take in
  place. `box` = text group for the width gate.
- BATTLE.EXE tables (file offsets): class names 0x1DF4 (29 x 12 bytes), objectives 0x2630, descriptions 0x29F4
  (219 x 0x58, rows split by `\n`), unit names 0x4BC90-0x4FDCC (304 x 16 bytes, records of varying size), items
  and skills 0x4FDCC (228 x 0x3C, name 16 bytes, the item's own description pointer at name + 0x38). Menu strings sit among
  pointers: pointer references are not mapped yet (needed only if a string has to move).

## Story renderer (static, 0x8002633C in VISUAL.EXE)
`draw(text, cols, rows, x, y)`: for each row it draws `cols` glyphs, then skips a CRLF. Each glyph: bytes at
0x80029A84 -> `Krom2RawAdd` -> 1bpp 16x15 expanded with a drop shadow into a 16-wide 4bpp buffer -> `LoadImage`
(0x80029AC4, 4x20 VRAM words), x += 4 words, y += 20 per row. The whole line is a fixed grid, so English needs this
routine replaced (narrow or proportional glyphs). The screen is 512x480 and the box texture is scaled onto it: the
16 columns span about 400 screen pixels (measured by eye on a shot; measure properly in phase 5).

## Other text
- `BATTLE.EXE` also holds a glyph table around 0x43000 (Shift-JIS code + 1bpp rows: ♯♭♪ and more; guess: used
  before the BIOS font; check in phase 5).
- `BATTLE.EXE` (about 10,500 kana/kanji): menus and prompts (NUL-terminated, referenced by `lui`/`addiu` pairs),
  objective and terrain names (pointer table around 0x80021C00), item and skill descriptions (inside fixed records,
  stride 0x4D0, `\n` line breaks), unit names (16-byte fixed fields, stride 0x20 / 0x2F0, around file 0x4BECC, with
  pointers), class names (12-byte fields at 0x1E00). `~c888` / `~c444` set colours. All static.
- `BATTLE.EXE` draws small text through a glyph cache in VRAM: 441 cells, their codes as halfwords at 0x800B5F38, the
  next cell to overwrite at gp+0x490, filled round robin. A letter pair takes one cell. When other text pushes a pair
  out while a panel still shows it, the panel flickers with a wrong letter until it is drawn again. The English uses
  720 different pairs, the Japanese 1,030 characters, so this is the original's behaviour and rarer now; in play it
  showed in none of 409 item texts after 40 frames. A viewer that cycles texts fast must empty the cache between them
  (`tools/debug/panel.lua`).
- `MCARD.EXE` (about 270): save/load messages with `%1`, `%s` placeholders.
- `VISUAL.EXE` (about 150 outside SC.ALL): affection-change messages built from parts, names of the heroines, one
  embedded `#L`/`#N` scene line.
- `FNTOUT.EXE`: flag-screen labels (translate only if the screen is reachable).
- `SHIP`, `WORLD`, `EP`, `TITLE*`: no text strings; their words are images.
- `VISUAL.EXE` also names `DATA\TIM\VISUAL\*.TXT` files that are not on the disc (development leftovers).
