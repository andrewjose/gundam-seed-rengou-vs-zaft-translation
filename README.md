# Gundam SEED: Rengou vs. Z.A.F.T. Portable — English fan translation (v0.4.8)

An English translation patch for the Japanese PSP game **Kidou Senshi Gundam SEED: Rengou vs. Z.A.F.T. Portable**
(game ID **ULJM05238**), built from your own copy of the game.

This repository contains **only** tools, English text and our own patch code. It contains no game data: no ISO,
no EBOOT, no archive entries, no textures, no Japanese script. Every game-derived file is produced on your machine
from your own legally obtained copy and stays in the git-ignored `work/` folder.

| | |
|---|---|
| Status | v0.4.8 — playable start to finish in **PPSSPP** (emulator only: v0.4.4+ use the unsigned EBOOT; the v0.4.3 signing step for CFW/HEN PSP and Vita has to be rerun) |
| Translated | 300 mission files (names, objectives, briefings), 257 unit descriptions, ~1000 EBOOT strings (menus, memory-stick messages, network text, battle dialogue, tutorial captions, unit/pilot names), ~113 menu/HUD pictures plus the v0.4.4–v0.4.6 polish (help bars, Options, VS. SETTINGS, Pause > Buttons, ad hoc lobby and link screens as whole English sentences, English copyright line), select-screen label models |
| Engine work | proportional font for the system text renderer, variable-width text for name tags, pilot-select names, message boxes, battle dialogue and tutorial captions, real-width centring/fitting for the mission info panel and network/lobby messages (item C) |

> **Help wanted: playtesting.** This needs more people playing it. If you find a bug, crash or anything that looks wrong, please [open an issue on GitHub](https://github.com/andrewjose/gundam-seed-rengou-vs-zaft-translation/issues) and include the patch version, your PPSSPP version and device, where it happened (mode and mission), and a screenshot of any untranslated, cut-off or garbled text.

## How to install and play

There is no ready-made patch to download yet: you build the English game yourself from your own copy, with one command. In short:

1. Get your own ISO of the Japanese game (**ULJM05238**, MD5 `0d4dd06ba223f7ff60e05d9f61483905`).
2. Install [Python](https://www.python.org/) 3.10 or newer, then run `pip install -r requirements.txt` and `scripts/fetch_fonts.sh` in this folder.
3. In [PPSSPP](https://www.ppsspp.org/), turn on *Settings → Tools → Developer tools → "Dump decrypted EBOOT.BIN on game boot"* and start the unmodified game once.
4. Run `python3 build/build.py --iso your.iso --eboot-dump PSP/SYSTEM/DUMP/ULJM05238.BIN --workdir work --chd`.
5. Load the ISO or CHD from `work/out/` in PPSSPP (1.17 or newer) on PC, Android or a handheld. It won't run on a real PSP yet.

[What you need](#what-you-need) and [Building](#building) below have the details.

Documentation comes in three levels:

- [docs/overview.md](docs/overview.md) — what the patch does, in plain language
- [docs/engineering.md](docs/engineering.md) — for software engineers new to ROM hacking: how the game stores
  things and how each problem was solved
- [docs/technical.md](docs/technical.md) — for ROM hackers: offsets, routines, formats, commands, dead ends
- [CHANGELOG.md](CHANGELOG.md) — version history
- [translations/glossary.md](translations/glossary.md) — canonical English names

## What you need

- Python 3.10+ and `pip install -r requirements.txt`
- Your own ISO of the game. It must be the retail image of **ULJM05238** with MD5
  `0d4dd06ba223f7ff60e05d9f61483905` (the build refuses other images unless you pass `--skip-md5`).
- [PPSSPP](https://www.ppsspp.org/) (1.17 or newer; tested with 1.20.4) to dump the decrypted EBOOT and to play.
- Fonts: Roboto Condensed is included (`fonts/`, OFL). DejaVu Sans 2.37, Inter 4.0 and Poppins are downloaded by
  `scripts/fetch_fonts.sh` into `fonts/fetched/` (or install them system-wide, e.g. Debian/Ubuntu
  `fonts-dejavu-core fonts-inter`).

## Building

1. **Dump the decrypted EBOOT.** In PPSSPP: *Settings → Tools → Developer tools → "Dump decrypted EBOOT.BIN on game
   boot"*, then start the unmodified game once. PPSSPP writes `ULJM05238.BIN` into its `PSP/SYSTEM/DUMP/` folder.
   The build checks its SHA-1 (`4c3a90ff39a817f9087019eb0dc1450ce00a6f24`).
2. **Fetch fonts:** `scripts/fetch_fonts.sh`
3. **Build:**

   ```sh
   python3 build/build.py --iso /path/to/your/ULJM05238.iso \
                          --eboot-dump /path/to/PSP/SYSTEM/DUMP/ULJM05238.BIN \
                          --workdir work --chd
   ```

   The patched image is written to `work/out/` as an ISO (and a CHD with `--chd`). A full run takes 1–2 minutes.
   Paths can also be set once in `config.local.toml` (copy `config.example.toml`) or with the environment
   variables `GSEED_WORK`, `GSEED_XDATA`, `GSEED_EBOOT`, `GSEED_FONTS`.
4. **Play** the ISO or CHD in PPSSPP.

Run single steps with `--steps`, e.g. `--steps text,xdata,iso` after editing mission text.
Steps: `extract, eboot, text, unpack, glyph, images, atlas, polish, xdata, iso, chd`. `--no-itemC` builds the EBOOT
without item C (for bisecting a display problem).

### What is automated and what is not

| Step | Automated | Reproduces the tested build |
|---|---|---|
| EBOOT (strings + all code patches) | yes | expected MD5 for v0.4.8 `53ad936b1d7cb1ed680de802417f3baf` (the full `build.py` run has **not** been repeated for v0.4.8); earlier stages: v0.4.7 `c0331d1f7f5bb7dbc74c8551646f6375`, v0.4.6 `d8de64db99dae4ad07e8cae7bbf56bd2` (v0.4.1 stage `1667c483…` on the way) |
| Mission text (AFS 174–473), unit text AFS 172/173 | yes | byte-exact |
| Label models (AFS 12, 140), pilot-name glyph sheets (AFS 2, 11, 124, 129, 130, 134, 135, 137, 138) | yes | byte-exact (with the font versions above) |
| ~113 menu/HUD pictures, glyph bases and the v0.4.4–v0.4.6 polish rounds | yes | 1,723 of 1,737 archive entries byte-exact; 13 picture entries differ in a few anti-aliased pixels (≤ 1.8 % of one picture) because the tested build was made in incremental passes; the xdata step prints the comparison. The X_DATA MD5 is therefore not reproduced (docs/technical.md §7) |
| VWF glyph atlases (AFS 10, 1677) | yes | the 96 glyph cells match; unused parts of the textures differ |
| Dumping the decrypted EBOOT | **manual** (PPSSPP) | — |
| Playtesting | **manual** | — |
| Re-signing the EBOOT, English XMB title, EBOOT.PBP | yes, as a post-step (`tools/psp/psp_hw.py`, needs sign_np) | v0.4.3 only; not rerun on the v0.4.4+ EBOOT yet |

### From a finished v0.4.6 or v0.4.7 image

`python3 build/update_v047_to_v048.py v047.iso jp.iso out.iso --workdir work` applies only the v0.4.8 changes; it takes the untouched
pixels of two pictures from the original disc. The tested v0.4.8 was made this way (ISO MD5 `85cddc0cef68096477f269189442b87c`).

`python3 build/update_v046_to_v047.py v046.iso out.iso --workdir work` applies only the v0.4.7 changes. This is how the tested v0.4.7
was made (ISO MD5 `f8f976d88d56c5e1f8f0ac9f9a7b0fcf`); the full `build.py` run has not been repeated for v0.4.7 yet.
`--no-keyboard` (both scripts) keeps the v0.4.6 key order (untested; its kanji keys would show symbols or blanks).

### Real PSP / Vita (optional)

*Not yet redone for v0.4.4+: the steps below were made and checked for v0.4.3; run on a v0.4.6 ISO they should work the
same way but are untested.*

The pipeline's ISO carries the decrypted EBOOT, which PPSSPP runs. For a CFW/HEN PSP or Vita Adrenaline, build
[sign_np](https://github.com/swarzesherz/sign_np) (`make`, needs zlib) and run, on a copy of the ISO:

```sh
python3 tools/psp/psp_hw.py work/out/game.iso \
    --title "Mobile Suit Gundam SEED: Alliance vs. Z.A.F.T. Portable" \
    --sign-np /path/to/sign_np --pbp work/out/PSP/GAME/ULJM05238/EBOOT.PBP
```

Put the ISO in `ms0:/ISO/`, or copy the `PSP` folder to the root of the memory stick for the EBOOT.PBP. The script
prints the changed byte ranges for `tools/chd/chdsplice.py`. A CHD is for emulators only; a PSP cannot read CHD.

### Editing the translation

- Missions: `translations/missions.json` — AFS index → 10 slots (arc, name, 3 win and 3 lose conditions,
  2 briefing lines). Keep each line inside the measured box width (see docs/technical.md).
- Unit descriptions: `translations/units.json` — keyed by SHA-1 of the original Shift-JIS string.
- EBOOT text: `translations/eboot_strings.json` — keyed by file offset, each with a byte budget. Changes since
  v0.4.4 are in `translations/eboot_strings_v044.json` (applied on top of the v0.4.1 EBOOT by `tools/eboot/insert_v044.py`). Battle-dialogue and
  tutorial lines are re-laid out by the VWF code patch, so editing them also needs the generators in `tools/vwf/item3`
  (developer route, docs/technical.md).
- Menu pictures: `tools/images/specs/*.json` (box, English text, font and style per region); the v0.4.4–v0.4.6 rounds
  are scripts in `tools/images/polish/` (words, fonts and rects inside each `fix_*` function).
- Name tags: `tools/glyph/pilotname/names_fw.py` (8 characters max); select-screen labels: `tools/glyph/labels/names.py`.

## Repository layout

```
build/build.py          one-command pipeline
gseed/                  shared helpers: config/paths, font lookup, hash-verified patching
patches/eboot_v041.json EBOOT code/data patch (runs verified by SHA-1 of the bytes they replace)
patches/release_v048_xdata.json  SHA-1 of every AFS entry of the tested v0.4.8 X_DATA (reproducibility report)
patches/stages/         developer stage (v0.3.2 EBOOT) for regenerating the VWF patches
translations/           English text only, keyed by AFS index/slot, file offset or SHA-1
tools/core              AFS reader, mission parser, ISO patching (ISO9660 record relocation)
tools/xdata             pack container + LZ codec, unpack/repack, GIM reader
tools/text              mission/unit text inserter
tools/eboot             string inserter, patch applier, proportional-font patch
tools/images            menu-picture builder (specs → redrawn GIMs); polish/ = v0.4.4–v0.4.6 picture and PMF2 layout rounds
tools/glyph             PMF2 label models, pilot-name glyph sheets, name-table EBOOT generator
tools/vwf               variable-width-font items (name tags, message box, dialogue, tutorial, pilot select, itemC width estimate)
tools/chd               pure-Python ISO → CHD v5 writer and verifier
tools/psp               PARAM.SFO title, EBOOT signing and EBOOT.PBP packaging (uses sign_np)
scripts/                fetch_fonts.sh, scrub_check.sh (pre-publish check)
```

## Known issues (v0.4.8)

- **Emulator only:** v0.4.4–v0.4.8 were built and tested with the unsigned decrypted EBOOT. Rerunning the v0.4.3
  signing / EBOOT.PBP step (`tools/psp/psp_hw.py`) on the v0.4.6 EBOOT has not been done or tested yet.

- Real hardware not tested yet: the signed ISO and EBOOT.PBP boot in PPSSPP; reports from CFW/HEN PSPs and Vita
  Adrenaline are welcome. A PSP on stock firmware cannot run them.
- On-screen check for v0.4.8: all but 122 strings (110 apparently unused) and 12 pictures were seen, mostly by forcing the screen (making the
  game show the text on demand), so most were not met in ordinary play.
- Ad Hoc multiplayer untested.
- Unit/pilot name tags are limited to 8 characters, so some names are abbreviated.
- Saves made with the Japanese version show wrong letters in player names entered in kana.
- The title-screen copyright picture is English since v0.4.4; the copyright string in the EBOOT (id 958) is still Japanese.
- Ad Hoc lobby, VS prompts and network messages were checked on screen, but without a second console.
- ZAFT-side unit descriptions ("New unit received...", upgrade notes; AFS 173) were blank in v0.4.1 because of an
  insertion bug, and are fixed in v0.4.2. The fix is checked byte-for-byte and all of these messages were shown on
  the Change MS screen for v0.4.8.

## Credits

- Translation, reverse engineering and tooling: andrewjose, with Claude (Anthropic) doing the translation,
  analysis and code.
- Fonts: Roboto Condensed (Google, SIL OFL 1.1, `fonts/RobotoCondensed-OFL.txt`), DejaVu Sans (Bitstream Vera
  licence / public domain changes), Inter (Rasmus Andersson, SIL OFL 1.1), Poppins (Indian Type Foundry, SIL OFL 1.1).
  Only Roboto Condensed is redistributed here; the others are downloaded with their licence files.
- CHD format: compatible with MAME `chdman` / libchdr (no code from them is included).
- Licence for the code in this repository: to be decided by the author (none granted yet).

## Disclaimer

This is an unofficial fan project, not affiliated with Bandai Namco, Sunrise or Sony. No game data is included or
distributed. Please buy and support the official release; build the patch only from a copy you own.
