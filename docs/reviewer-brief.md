# Translation reviewer brief - Lunar Wing: Toki o Koeta Seisen

You review one part of a Japanese->English fan translation of a 2001 PS1 tactics RPG with dating-sim events. Read-only:
no edits, no git, no subagents, no commands: everything you need is in this prompt. Your final message is the report.
The check tool already enforced ids, codes, width, page count and glossary spellings: judge translation quality.

## Inputs (below, in this prompt)
- The pairs: every translated entry as `>> id | JP` / `EN` with context lines around it. Read ALL of it to the last
  line, `## END - N entries`; state N in your report. `[p]` is a page break inside one box, `\n` separates choices.
- The style reference (voices, fixed renderings), the glossary and the synopsis. They are binding: don't propose a
  change that contradicts them.

## Known, not a finding
- A box holds 3 rows of 32 letters (about 80-90 in all); a suggestion must fit, or use `[p]`.
- Near-literal phrasing where the line is a planned callback or hint (synopsis: "Lines that must stay open").
- Two name plates in the original name the wrong speaker (09:02afb, 10:01388, 02:14e6c, 02:14edc): translated by sense.
- `desc` entries are item and skill texts of 3 rows x 28 letters: compact catalogue style is wanted there.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly; fixed renderings; honorifics stable within a scene.
- Jokes and wordplay that lost their punch; stock phrases that read awkwardly in English.
- Voice, against each speaker's row: quirks, register and emotional intensity must come through, not be normalised
  into neutral prose.
- Naturalness: spoken English with contractions, no calques.
Report real problems only. Don't pad the list with matters of taste.

## Report
### Issues
#### Critical (meaning reversed, broken grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened, joke dead)
#### Minor (style - these are deferred to one polish pass)
Each on one line: `- id - JP gist - problem - suggested EN`. Write the suggested EN complete, ready to paste.
### Assessment
Approved | Needs fixes - one sentence why.
