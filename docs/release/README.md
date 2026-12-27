# Lunar Wing: Toki o Koeta Seisen - English translation, v{VERSION}

Unofficial English fan translation of **Lunar Wing: Toki o Koeta Seisen** (PlayStation, Shoeisha, 2001, SLPM-86777).
This archive holds a patch only. You need your own dump of the Japanese disc. Please do not share patched images.

## What is translated

All dialogue and choices, menus, items, units and classes, battle and Memory Card messages, the text drawn as graphics
(title logo, menus, banners, episode cards, prologue and epilogue), the logo in the opening movie and the staff roll.
The voices and songs stay Japanese; there are no subtitles for the opening song.

## Files you need

Your dump must be a single-track `.bin` + `.cue` (MODE2/2352):

```
{BASE}
```

The patched image:

```
{PATCHED}
```

## How to patch

With [xdelta3](https://github.com/jmacd/xdelta-gpl/releases) (or a GUI such as Delta Patcher):

```
xdelta3 -d -B 562643088 -s "Lunar Wing - Toki o Koeta Seisen (Japan).bin" Lunar_Wing_EN_v{VERSION}.xdelta "Lunar Wing (English).bin"
```

Then copy your `.cue` file, name the copy `Lunar Wing (English).cue`, and change its `FILE` line to name the new `.bin`.

## Playing

- Tested in PCSX-Redux with a Japanese BIOS (SCPH-5500). It has not been tested on real hardware.
- Start a new game, or load a Memory Card save, from a cold boot. Do not load an emulator savestate made with the
  Japanese disc: it brings the old text and graphics back.
- PCSX-Redux only: turn on its "8 MB RAM" setting, or it crashes at the opening movie (an emulator bug).

## Known issues

- Three lines show the wrong speaker name plate, as the Japanese game does.
- Report problems (untranslated text, typos, overflow, crashes) on the project's GitHub Issues page, with a save if you can.

## Credits

Translation, hacking and testing by minhnhattonthat, with extensive AI assistance (Claude by Anthropic). Corrections
are very welcome. Lunar Wing is (c) Shoeisha; this project is not affiliated with them.
