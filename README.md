# Lunar Wing: Toki o Koeta Seisen English translation

Unofficial English fan translation of **Lunar Wing: Toki o Koeta Seisen** (PlayStation, Shoeisha, 2001): the source
text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and choices | Translated |
| Menus, items, units, battle and Memory Card messages | Translated |
| Title logo, menus, banners, episode cards, prologue and epilogue drawn as graphics | Translated |
| Opening movie logo, staff roll | Translated |
| Name entry | None in the game |
| Voices and songs | Japanese (no subtitles for the opening song) |

Known issues: three lines show the wrong speaker name plate, as the Japanese game does. See also
[Issues](../../issues). Tested in PCSX-Redux, not on real hardware.

The Japanese dump: one `.bin` of 562,643,088 bytes, CRC32 76009965, MD5 ea91b227ef85d38ed1d25395aef8c79d, SHA-1
7becfc789a2109089c0beb555e4748910e1fdcbf.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/lunar-wing-toki-o-koeta-seisen-en
cd lunar-wing-toki-o-koeta-seisen-en
# copy your dump to: rom/Lunar Wing - Toki o Koeta Seisen (Japan).bin (and its .cue)
#   (562643088 bytes, SHA-1 7becfc789a2109089c0beb555e4748910e1fdcbf; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/lunar_wing_en.cue + .bin
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Shoeisha's and is included only so
the translation can be checked against it. Lunar Wing is (c) Shoeisha; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
