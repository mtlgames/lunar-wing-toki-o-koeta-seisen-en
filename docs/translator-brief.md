# Translator brief - Lunar Wing: Toki o Koeta Seisen (PS1, 2001)

You translate part of the Japanese script of Lunar Wing into English for a fan patch. It is an anime-style tactics RPG
with dating-sim events: a young half-Belgard knight, Resion, captains an airship with six heroines aboard. Light and
funny on the ship, serious about prejudice, war and loss in the story. Almost every line is voiced, so it must sound
spoken.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (`A / B` = either form counts; rulings and notes in
   `glossary.md`).
3. `docs/synopsis.md` (main story) and, for blocks 06-15, `docs/synopsis_events.md` - plot, who is who, late reveals.
   Read the parts for your scenes and their neighbours. Don't give a reveal away early; keep callbacks word for word.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`. The speaker column is `#SCENE Speaker` (`-` = Resion's thoughts, no
name plate). Form is dlg | choice | desc | ... Limit is `characters x rows` of the window. Lines are in story order; one
scene follows another, and `#SS_80PA` / `#SS_80RU` .. are alternative versions of one scene for different heroines
(PA Patty, RU Lulu, SE Cecile, SI Silfa, AR Alicia, TI Tirol, NE Nelly, MI Mirka, RE alone). Consecutive lines of one
speaker are one speech split over boxes: make the pieces read in sequence. A few lines are fragments of one sentence.
Lines repeated elsewhere word for word were taken out: yours is written to every copy, so keep it usable anywhere the
same speaker says it.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`. Never use `^ { | } ~` or a
backtick.
- The tool wraps text; don't break lines yourself. A dlg box holds 3 rows of 32 letters, so about 85 letters.
- **Aim for one box.** When the whole meaning can't fit, continue on a second page with `[p]` at a natural pause
  ("First half of the thought,[p]and the rest of it."). Never drop meaning or abbreviate to fit; but don't pad either:
  spoken English is short, and more than about one line in six with `[p]` means you are too wordy.
- `choice`: the options separated by `\n` (backslash n), the same number as in the Japanese, 20 letters each.
- `desc`: 3 rows of 28 letters, about 75 in all, no `[p]`. `name`, `place`, `item`, `unit`: one short row.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a long line with `python -X utf8 tools/batches.py fit "text" --id <id>`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible. JP speech markers carry voice and must turn into English devices, not vanish (see the voice
  table). A line any speaker could have said is a mistake.
- Natural spoken English with contractions. No "It can't be helped", "As expected of...", "That person"; no calques.
- Pauses: keep the hesitation of え……／あ、あの…… ("Uh...", "U-um..."), but not every single `...` of the Japanese.
- Use names and terms exactly as in the glossary. Never abbreviate to fit.
- Honorifics are kept on names (-san, -chan, -sama, -kun); given name first. 「」 -> "...", 『』 -> '...', ・・・ -> `...`,
  ！？ -> `!?`, （）-> parentheses (Resion's thoughts), also when a thought runs over several boxes.
- Full-width numbers become plain digits, spelled out below ten in speech.
- Pronouns: the tables in the synopsis say who is a woman; when a line hides someone's sex or identity, stay as vague.

## Mistakes from earlier reviews
- Aim for 80 letters a box; run `fit` on anything longer, word breaks decide.
- Repair rejected lines with the Edit tool; a hook blocks `sed -i`.
- Glossary terms in the Japanese must stand in the English too: no "it" or "he" for a named person, people or place
  (pronouns may replace a second mention inside the same line).
- Keep 『』 as '...' around quoted terms. クソッ / くそっ is "Damn it!": mild swearing is fine for everyone but Lulu,
  Lululu and Silfana; nothing stronger.
- A line repeated word for word elsewhere is missing from your file, so a conversation can have a hole. To read the
  scene complete: `python -X utf8 tools/dump.py bNN` (block number) or grep the scene in `work/synopsis/bNN.txt`.
- If `check` contradicts the style reference, follow the style reference and report the id.

## Consistency
Never edit `glossary.md`, `tools/` or `script/`. For a recurring name or term not in the glossary, pick a form, use it
consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
