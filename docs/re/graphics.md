# Japanese drawn as graphics

Source of the survey: `python -X utf8 tools/tim.py sweep` (every TIM on the disc, sheets in `work/sweep/`) and one
frame every 2 s of the three movies. Not yet confirmed by a marker-build tour (phase 5/8 must add what it finds).

| ID | File : entry | What | Notes |
|---|---|---|---|
| G1 | `BIN/BGALL.TIM` slot 128-129, also `BIN/BG_128.TIM`, `BG_129.TIM` | prologue narration, 2 screens over planet art | seen in game at NEW GAME; find which copy each program loads |
| G2 | `BIN/BGALL.TIM` slots 130-133 | epilogue narration screens | 132/133 look alike |
| G3 | `BIN/BG_134.TIM` | title logo: small ルナ・ウイング and 時を越えた聖戦 around English LUNAR WING | keep LUNAR WING, redo the two Japanese lines (D5) |
| G4 | `DATA/PACKAGE/EVENT.PAC` : `title.tim`, `se_logo.tim` | title screen with PUSH START (same logo) and publisher logos (guess) | 16bpp pieces in a layout `tim.py` can't assemble; dump VRAM to rebuild |
| G5 | `DATA/PACKAGE/COMMON.PAC` : `common.tim` | character name labels in the battle status window (レシオン ...) | rest of the atlas is English |
| G6 | `COMMON.PAC` : `fm_parts.tim` | formation screen: button help (ステータス, サーチ, 加える, 外す, 情報, 編成終了, 終了) and 敵を殲滅せよ！ | |
| G7 | `COMMON.PAC` : `units.tim` | button help アイテム一覧, ユニット選択, 終了 | |
| G8 | `DATA/PACKAGE/FIELD.PAC` : `title00.tim` .. `title26.tim` | 26 mission cards: place name and objective (144x48 each) | there is no title06 |
| G9 | `DATA/TIM/WORLD/W_PARTS.TIM` | world map: menu (地域移動, ミルカの店, セーブ), 28 place names, 目的地まで N日 | |
| G10 | `DATA/TIM/SHIPBG/S_PARTS.TIM` | airship: room-name buttons, 目的地まで, two ship name cards | |
| G11 | `XA/STAFFEND.STR` | staff roll burned into the movie | D3: English. Re-encoding the movie puts game footage in the patch: prefer drawing over it or re-encoding only text macroblocks; decide in phase 7 |

Already English: `b_end.tim`, `menu.tim`, `T_NEW/T_CONT.TIM`, `MC01/MC02/MCALL.TIM` (LOAD/SAVE), `EPISOD1-5.TIM`,
`start.tim`, BGALL slot 135 ("fin").
No text: the other BGALL slots, SPALL sprites (sheets viewed at half size), `0BW.PAC`, the rest of `FIELD.PAC`,
`SHIPBG/BG_1xx`, `WORLD/BG_*`, `WSE.DAT`. BGALL slot 73 shows two books whose cover lettering is too small to read:
zoom in game.
