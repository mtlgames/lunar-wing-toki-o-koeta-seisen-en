# Japanese drawn as graphics

Source of the survey: `python -X utf8 tools/tim.py sweep` (every TIM on the disc, sheets in `work/sweep/`) and one
frame every 2 s of the staff roll, 1.5 to 2 frames a second of the other two movies. The tours of the English build
(phase 8) found no row missing here.

`tools/gfx.py` draws G1-G10 from `gfx/text.tsv`, `tools/staffroll.py` draws G11 from `gfx/staffroll.tsv`,
`tools/opening.py` draws G12 with the subtitle from `gfx/text.tsv`. All three have `edits()` for `build.pack()` and write original | English sheets to `build/gfx/`.
State: **redrawn** = English; every row was also seen in a cold boot of the English build (`tools/qa_battle.py`,
`work/qa/sheets/battle/`). `tools/check_translation.py` reads this column.

| ID | File : entry | What | State | Notes |
|---|---|---|---|---|
| G1 | `BIN/BGALL.TIM` slot 128-129, also `BIN/BG_128.TIM`, `BG_129.TIM` | prologue narration, 2 screens over planet art | redrawn | the single files equal the slots byte for byte, so both copies are drawn |
| G2 | `BIN/BGALL.TIM` slots 130-133 | epilogue narration screens | redrawn | 131 = 132 = 133 |
| G3 | `BIN/BG_134.TIM` | title logo: small ルナ・ウイング and 時を越えた聖戦 around English LUNAR WING | redrawn | subtitle in English, the kana reading removed (D9) |
| G4 | `DATA/PACKAGE/EVENT.PAC` : `title.tim`, `se_logo.tim` | title screen (same logo) and publisher logos | redrawn | `se_logo.tim` holds 株式会社タカラ; format below |
| G5 | `DATA/PACKAGE/COMMON.PAC` : `common.tim` | character name labels in the shop's lower right panel, who can use the item (レシオン ...) | redrawn | rest of the atlas is English |
| G6 | `COMMON.PAC` : `fm_parts.tim` | formation screen: button help and 敵を殲滅せよ！ | redrawn | the game shows the help as one block 64 px wide: x 17-63 is free for a label |
| G7 | `COMMON.PAC` : `units.tim` | button help アイテム一覧, ユニット選択, 終了 | redrawn | |
| G8 | `DATA/PACKAGE/FIELD.PAC` : `title00.tim` .. `title26.tim` | 26 mission cards: place name and objective (144x48 each) | redrawn | there is no title06 |
| G9 | `DATA/TIM/WORLD/W_PARTS.TIM` | world map: menu, 28 place names, 目的地まで N日 | redrawn | the 日 after the number is blanked: "Days to arrival" |
| G10 | `DATA/TIM/SHIPBG/S_PARTS.TIM` | airship: room-name buttons, 目的地まで, two ship name cards | redrawn | entries 5 and 6 (空き部屋, ヒースクリフの部屋) are redrawn but never visible: `SHIP.EXE` draws them at fixed places (100,100 and 140,140) behind the background, at all four steps logged |
| G11 | `XA/STAFFEND.STR` | staff roll burned into the movie | redrawn | 37 cards; "LUNAR WING STAFF" and "Makiko Yayoi Chie Tama" were English already |
| G12 | `XA/LUNA_OP.STR` frames 71-191 | the title logo in the opening movie, the same two Japanese lines as G3 | redrawn | as G3: subtitle in English, the kana reading removed; bubbles before it and the flight after it too |

Already English: `b_end.tim`, `menu.tim`, `T_NEW/T_CONT.TIM`, `MC01/MC02/MCALL.TIM` (LOAD/SAVE), `EPISOD1-5.TIM`,
`start.tim`, BGALL slot 135 ("fin").
No text: the other BGALL slots, SPALL sprites (sheets viewed at half size), `0BW.PAC`, the rest of `FIELD.PAC`,
`SHIPBG/BG_1xx`, `WORLD/BG_*`, `WSE.DAT`. BGALL slot 73 shows two books whose cover lettering is too small to read:
zoom in game.

## Tiled pictures: `title.tim`, `se_logo.tim` (verified: the tiles assemble into the known pictures)
A TIM marked 16bpp whose "palette" block holds colours and whose picture block holds 4bpp 16x16 tiles, each with its own
16 colours. Tile n: page p = n >> 8, r = n & 255; pixels at tile column p*16 + r//16, row r%16; colours in row r of
colour block p (16 words wide). `title.tim`: 32 x 30 tiles = 512x480; `se_logo.tim`: 20 x 15 = 320x240.

## Staff roll movie (verified: exact bit roundtrip, and ffmpeg decodes the new frames to the same picture)
224x80, 15 fps, 4,811 frames, bitstream version 3, qscale 1, 8 or 9 video sectors per frame. White text on black, blended in
a straight ramp with a sepia picture before and after; the text never moves, the picture slides in. So the English
frame = frame + weight * (English card - Japanese card). Only luma blocks under text are encoded again.

## Title in the opening movie (verified: ffmpeg decodes the new frames to the same picture as `tools/mdec.py`)
320x240, 15 fps, 1,478 frames, bitstream version 3, qscale 1-10, 8 or 9 video sectors per frame. The logo is light on black: frames
71-78 bubbles and stars in front of it, 79-184 it stands still (fading in until 109), 185-191 it flies at the viewer
with light trails. `tools/opening.py` has the ring, the subtitle and the upper line measured for each flight frame.
Frames of the still picture have little room: the smallest detail of the changed blocks is dropped where they don't fit.
