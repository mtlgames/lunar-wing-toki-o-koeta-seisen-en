# Bugs

Agent playtest of the release candidate, 2026-12-28: six playtesters over every chapter (sessions in
`work/playtest/`, brief `docs/playtester-brief.md`). No blocker, Japanese text or overflow was reported.

- [x] p1 step 0004 - text - LOAD screen - "M" read as "H" and "m" as a solid block - fixed: MCARD's second renderer drew
  each letter twice, a pixel apart (`tools/letters.py`)
- [x] p1 0024, p5a 0008, p6b 0004 - wording - equipment screen "Regist" - waived: the original game's own English,
  already ruled (D22, `docs/visual-qa-brief.md`)
- [x] p2b 0012, p3c 0012 - wording - affection box: number drawn thin, "P" unexplained, "Increased." on its own line -
  waived: the game inserts the digits and the P itself in the console's kanji font, as in Japanese; the wording is D18
- [x] p5a 0002 - wording - Buried Library: a sentence split over two boxes - waived: the original's two messages split it
- [x] p6b 0002 - wording - "!? B-Big Brother!" opens with punctuation - waived: the original's "！？" (surprise first)
- [x] p6d 0002 - wording - epilogue "That was a myth." can read as "that was untrue" - waived: it answers the prologue's
  "That was history.", as それは、神話でした answers それが歴史だった

Not reached by the playtesters and covered by the tours only: Mirka's shop (closed in their warp states), winning a
battle, the staff roll.
