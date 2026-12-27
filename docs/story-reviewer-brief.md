# Story reviewer brief - Lunar Wing: Toki o Koeta Seisen

You read one chapter of a Japanese->English fan translation straight through, in story order, the way a player meets
it, judging what per-batch review (single lines with little context) can't see.
Read-only: no edits, no git, no subagents, no commands: everything you need is in this prompt. Your final message is
the report.

## Inputs (below, in this prompt)
- The chapter: every line as `>> id | #SCENE speaker | JP` / `EN`. Read ALL of it before judging, to its last line,
  `## END - N entries`; state N in your report. `[p]` is a page break inside one box, `\n` separates choices.
- The synopsis (plot, who is who, late reveals), the style reference (voices, fixed renderings) and the glossary.
  They are binding: don't propose a change that contradicts them.

## How this script is built
- Scenes with the same number and a different ending (`#SS_80AR`, `#SS_80PA`, `#SS_80RU` ..) are alternative versions:
  the player sees one. Don't read them as one sequence. Shared lines have the same English on purpose.
- In the side-event blocks the scene numbers are not story order (docs: "Structure shared by all six heroines").
  After a choice, the replies follow in choice order: they are alternatives too.
- Name plates that are wrong in the original (09:02afb, 10:01388, 02:14e6c, 02:14edc) are translated by sense.
- A box holds 3 rows of 32 letters (about 80-90 in all); a suggestion must fit, or use `[p]`.
- A chapter of tables (names, items, menus) has no story: judge consistency, clarity and tone of the set.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their row. Name the line where a voice
  drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.
Report real problems only. Important means a player would notice; matters of taste are Minor or nothing.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each on one line: `- id - JP gist - problem - suggested EN`. Write the suggested EN complete, ready to paste. Leave a
heading out when it has no finding.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
