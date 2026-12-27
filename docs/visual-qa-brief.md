# Visual-QA reviewer brief - Lunar Wing: Toki o Koeta Seisen

You review contact sheets from the English build of a 2001 PS1 tactics RPG and give each one a verdict. Read-only.

## Judge
Read every tile of every sheet, letter by letter. The sheets are emulator shots: story boxes cropped to the speaker plate
and the text box (12 to a sheet), choice menus, name and place plates, battle and shop windows, maps, movies. When a sheet
is a pair, the left half is English and the right half the original Japanese game.

An `issue` is any of:
- Japanese (kana or kanji) still visible;
- text running over its box, clipped by a frame, over another text, or off screen;
- garbage tiles, wrong or missing letters, stray pixels across letters, a broken or half-drawn window;
- a word split over two lines, an empty box where text belongs, a page whose first row is blank;
- text left over from the screen before; a cursor or icon that covers a letter where the original's does not;
- a label off centre where the original centres it;
- English that is misspelt, ungrammatical or nonsense, or a name that differs from the glossary.

A defect that repeats is an `issue` on every sheet it shows on. "Minor" or "systematic" is never a reason for `ok`.
Name the tile (row and column), quote the text, and say what is wrong. If a line can't be read, that is an `issue` too.

Standing non-bugs, `ok`:
- the pixel font itself: narrow fixed-width capitals and lower case, `0` with a stroke in the battle font, a drop shadow
  under each letter; 12 letters in the battle font share a cell where a name is long ("ll", "li", "ni");
- a story sentence that goes on in the next tile: a line of dialogue may take two or three boxes;
- "...", stretched words ("tiiime", "okaaay") and dialect ("ya", "'em"): the characters speak so;
- casual grammar in dialogue: "there's two ...", a comma between two short clauses ("It's no use, I don't know."), a
  dropped "if I" ("Stay cooped up much longer, and I'll ..."). It is how they talk. Real slips stay issues;
- a thought in brackets that runs over two boxes: each box closes its bracket, the first ends on a comma;
- the wrong name plate on three lines, the original's own mistake: "Lulu" over Resion's thoughts "(We moved the ship, just
  as Lulu-chan told us to.)" and "(Lulu-chan started her check right away. ...)", "Patty" over his "Huh? Is there
  something you want to talk about?";
- Philenes calls Zelaza "he" and "him", as in the original (he does not know better); "Belgans", Resion's joke word for a new
  people of Belga; "Belga worshippers", said with contempt; "the spheres for this system", the plain word 球体, not the name 天球;
- single quotes for quoted words and terms ('Death', 'that star'): the project's style;
- speech in brackets "( )": thoughts;
- the art behind a story box shining through it, a portrait cut by the crop, a small red or yellow arrow at the right
  end of a box, portraits cross-fading behind the box;
- the point value in "Alicia's affection: 3 P" is drawn in the console's own thinner digits, as in the original;
- Nelly's list of girls ("Silfa: Love & PB" down to "PB"): a girl who has not joined leaves her row blank, so early in the
  game only "PB" at the bottom shows, as in the original;
- World map and airship lists: a place or room that is closed at this point of the story is black, with its name black or
  gone, even under the cursor, and "Days to arrival" has no number until a place is chosen (checked side by side with the
  original); the names are judged on the sheets where they are lit;
- the hand cursor resting on the first letters of the heading "Equipment": the original's heading and cursor;
- a blank box right after an ending or before a narration: the original has it too (only blank rows in the script);
- English the original already had: LUNAR WING, NEW GAME, CONTINUE, SAVE, LOAD, SYSTEM, MOVE, ATTACK, FIELD, MISSION,
  ENEMYTYPE, GUEST, MAP ELEMENT, Regist, Enchant, Mentality, Weapon, Price, Own, Episode I, fin;
- a screen caught while fading in or out, a card half slid in, dimmed windows behind a popup.
- Viewer sheets named `items` and `units`: the tour puts one text after another into the shop panel and the mission
  window, so the item's icon and price, the map element, or a place name under MISSION need not match the text, and lines
  of a finished list are empty.
- Viewer sheets named `cards` and `tags`: the second and third rows hold two rows of Memory Card messages that need not
  belong together (a lone "." or half a sentence is fine), and the element in brackets need not be the sword's.
