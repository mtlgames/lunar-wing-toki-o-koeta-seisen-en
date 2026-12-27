# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/letters.py` | Drawn for this project | MIT | yes | Story, battle and save menus, small help labels (G5-G7) | Five-dot bitmap expanded to 6×12 or 8×15 cells |
| `fonts/LiberationSans-Bold.ttf` | Liberation Sans Bold 2.1.5, https://github.com/liberationfonts/liberation-fonts, taken 2026-12-28 | SIL OFL 1.1 (`fonts/LICENSE-Liberation.txt`) | yes, only drawn into pictures | Narration, mission cards, ship names, publisher line, staff roll | none |
| `fonts/LilitaOne-Regular.ttf` | Lilita One, https://github.com/google/fonts/tree/main/ofl/lilitaone, taken 2026-12-28 | SIL OFL 1.1 (`fonts/LilitaOne-OFL.txt`) | yes, only drawn into pictures | World map and airship buttons (G9, G10) | none |
| `fonts/Cinzel-wght.ttf` | Cinzel (variable weight, used at 600), https://github.com/google/fonts/tree/main/ofl/cinzel, taken 2026-12-28 | SIL OFL 1.1 (`fonts/Cinzel-OFL.txt`) | yes, only drawn into pictures | Title subtitle (G3, G4) | none |
