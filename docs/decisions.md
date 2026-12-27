# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order, given name first (owner's standing answer) |
| D2 | 2026-12-28 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons (owner's standing answer) |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English (owner's standing answer) |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | Default: full names and terms, engine work before shortening |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the original logo stays only if it has no official English version (owner's standing answer) |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved, every checkpoint too. Never `gh release create`, never change the repo's visibility: the run ends at a built and verified release zip |
| D7 | 2026-12-28 | Saves the user already has | - | None provided; build the debug tool as usual |
| D8 | 2026-12-28 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` (the harness's setting) |
| D9 | 2026-12-28 | Two small Japanese lines on the title logo | translate both; translate one; keep | Subtitle becomes "The Holy War Across Time"; ルナ・ウイング only gives the reading of LUNAR WING, so it is removed (agent's default under D5, D6) |
| D10 | 2026-12-28 | Staff roll in a movie | redraw text in the frames; replace the movie; keep | Text redrawn in the original frames, only the blocks under it encoded again, so picture and sound stay (agent's default under D3) |
| D11 | 2026-12-28 | Staff names with several possible readings | leave Japanese; most usual reading | Most usual reading, given name first. A web search found nothing for them, so these are guesses: Yoshio Shiima, Masakazu Ueshima, Sadamasa Nagase, Hideaki Maetomo, Hiroshi Fujioka, Koji Murai, Masatake Miura, Jun Taniuchi, Naoto Zenpo, Soichi Aoyama. ゼクシズ is no guess: ZEXCS, as the studio's own site spells it (https://www.zexcs.co.jp/company/, D2) |
| D12 | 2026-12-28 | Long lines of dialogue | shorten; extra page | Extra page (`[p]`), never cut meaning to fit (follows D4) |
| D13 | 2026-12-28 | Review findings not taken | - | Kept against the reviewer: "Captain Hiiro" (replaced by D16), "Gold Bullion", the skill name "Mikazuchi", "Lecture Lady" (they are the names used elsewhere); ヤルクート山 is Mt. Yarkut, apart from Mt. Kruyart |
| D14 | 2026-12-28 | 作画監督 beside アニメーション監督 on one staff card | Animation Director for both; Art Direction; Animation Lead | "Animation Lead, Storyboards & Direction" (Okuno). The usual English for 作画監督 is Animation Director, but Takeuchi (アニメーション監督) has that title on the same card; Art Direction is another job, 美術監督 |
| D15 | 2026-12-28 | Title logo in the opening movie | redraw it as D9; keep | As D9, in every frame that shows it, the bubbles before and the flight after included (agent's default under D5, D9, D10) |
| D16 | 2026-12-28 | Names in the item and unit tables | reviewer's wording; keep | 小隊長ヒイロ is "Captain Scarlet": his squad is all colours and the name appears nowhere else. アクアプレス stays "Aqua Breath": プレス is the original's typo, its description is a sea dragon's breath and its four sister skills are ブレス. In 16 letters the name stays whole and the rank gives way: "Junior Jacob" for 下級騎士 (not Squire, he is a knight; then "Knight Jacob", then "Elite Jacob" as he is promoted), "Raid Lead Samson". The three summons are a family: "Call Apostle" (clay giant), "Call Demon Beast" (dragon), "Call Archapostle" (phoenix). ベルガード兵１ is "Belgard Unit 1": "Belgard Soldier 1" is over the plate's 14 letters. Names from poisons and fungi take the source's spelling (D2): "Claviceps", "Tricholoma", "Galerina"; "Rhodofilus" only because Rhodophyllus is too long. The shop says "bullion", as the item name Gold Bullion does |
