# How the translation works (for software engineers)

This document assumes you can program but have never modified a game. Each section explains a console- or
game-specific idea in terms of ordinary software and then says what we did with it. Exact addresses and formats are
in [technical.md](technical.md); the player-facing summary is in [overview.md](overview.md).

## 1. The starting point: one executable, one big archive

A PSP game disc (UMD) is an ordinary ISO 9660 filesystem image, like a CD-ROM. This game keeps almost everything in
two places:

- `PSP_GAME/SYSDIR/EBOOT.BIN` — the program, a 3 MB MIPS executable. On the disc it is **encrypted and signed** (think
  of a code-signed binary the OS refuses to run if modified). PPSSPP can write out the **decrypted** version while the
  game boots; that dump is a plain static ELF, which is what we patch.
- `PSP_GAME/USRDIR/X_DATA.BIN` — a 100 MB **archive** in CRI's AFS format: a header with a table of (offset, size)
  pairs followed by 1,737 entries, each padded to 2 KB sectors. Think of it as an uncompressed tar file with an index
  but no file names: everything is addressed by **index number**.

Many AFS entries are themselves small containers ("packs") whose sub-files are compressed with the game's own LZ
variant. The tools in `tools/xdata` unpack all of it into numbered files (`<entry>_<subfile>.bin`) and can put changed
sub-files back, recompressing them and recomputing sector counts, while copying unchanged data byte-for-byte.

**How we found the formats:** by looking at the bytes (headers, repeating sector counts) and, for the compression,
by reading the decompression routine in the executable and porting it to Python. The port is checked by rebuilding
every one of the 1,341 packs unchanged and comparing byte-for-byte.

## 2. Text: Shift-JIS strings and pointer tables

Japanese games of this era store text in **Shift-JIS**, a variable-width encoding where ASCII is one byte and
Japanese characters are two bytes. English fits in the ASCII range, so an English string is usually *shorter in
bytes* than the Japanese one it replaces — but not always shorter on screen.

Strings are found through **pointer tables**: arrays of offsets, exactly like an array of `char*` into a string pool.
If you change a string's length you either keep it inside its old slot or move it and update every pointer to it.

- **Missions (300 files):** each file has a small header, a table of 10 pointers (mission arc, name, three win and
  three lose conditions, two briefing lines) and a packed string pool. We rewrite the pool with the English strings
  back to back and rewrite the 10 pointers. Translations are keyed by *(archive index, slot)*, so the repository never
  needs the Japanese text.
- **Unit descriptions (2 files):** also a pointer table, but here moving strings made Arcade mode crash. We found
  that by **bisecting**: building patches with half of the changes reverted until the crash disappeared, then
  narrowing down. The game evidently relies on the original offsets, so every English string is written over its
  original slot (truncated if needed). These translations are keyed by a SHA-1 hash of the original Japanese bytes:
  the inserter hashes each original string at build time and looks the hash up. Hashes let us match without
  publishing the source text.

  A bug worth knowing about: in v0.4.1 the inserter treated a pointer value of 0 as "a string at offset 0". In
  one file the first bytes of the pointer table are zero, so the inserter thought it had found an empty string
  there and blanked it, wiping the whole table. Every pointer then pointed at an empty string, and the ZAFT-side
  descriptions would show as blank. It is the classic mistake of not telling a NULL pointer apart from a valid
  offset 0. v0.4.2 skips empty strings and keeps the table.
- **Executable strings (~1,000):** menu text, memory-stick messages, network errors, names and battle dialogue live
  inside the EBOOT. Each was rewritten **in place** within its original byte budget, so no code pointers had to move.

Line lengths: the boxes these strings appear in have fixed pixel widths. We measured the real widths in the emulator
and rewrote 101 mission lines that overflowed. In v0.4.4 every line was measured again with the exact metrics of the
PSP system font (the same per-letter widths the game's renderer uses, read from the font file PPSSPP ships), which is
like replacing an estimate with the real `measureText()`; 11 more lines were shortened.

A data-mapping lesson from the same pass: the old pipeline translated each distinct Japanese string once. The game
uses the same phrase for "destroy the Strike" (a win condition) and "the Strike is destroyed" (a lose condition), so
27 lose conditions read like orders. The fix was to translate by slot (meaning in context), not by string.

## 3. Fixed-width vs. variable-width text (VWF)

Japanese text renderers usually advance every character by the same amount ("monospace"), because kana and kanji are
square. Latin letters are not: an `i` is a quarter of the width of a `W`. Printed through a fixed-width renderer,
English looks like `H e l l o`. Fixing that is called adding a **variable-width font (VWF)**: for each character, look
up its real width and advance the pen by that instead.

The game has several independent text systems, and each needed its own fix:

| System | Original behaviour | Fix |
|---|---|---|
| System text (menus, messages) via the PSP font library | every glyph advanced a full cell except the space | 59 instructions rewritten so ASCII advances by the glyph's real metrics from the font library |
| Name tags (pilot/unit names) | full-width letters from a glyph sheet, fixed advance | width tables + new advance code in a code cave |
| Message box | its ASCII path passed a constant space character, so English Yes/No labels were blank | rewritten to measure and draw ASCII; labels centred |
| Battle dialogue, tutorial captions | text drawn from a texture atlas, two bytes per lookup | single-glyph atlas + width table + rewritten line converter and drawer |
| Pilot-select big name | fixed 17.75 px per slot | proportional pen per slot |

**Width estimates (item C, v0.4.4).** Drawing proportionally is half the job; some screens *estimate* a string's width
before drawing it, to centre it or to shrink it to a box, and they do it as `strlen(s) * 7` pixels — correct for
Japanese, where every character is 2 bytes and 14 px wide. An English letter is 1 byte but about 9 px, so the estimate
is ~25 % short: centred messages drifted right, and the mission info panel let titles and objectives run past their
boxes (its "shrink to fit" only kicked in at 30 bytes). Instead of padding strings, we replaced the `strlen` call at
those nine sites with a small function that measures the real width and returns it in the units the caller expects
("how many Japanese bytes would be this wide"). It is the classic fix of replacing a byte-count heuristic with a real
text-measure call, done at the call sites so every other user of `strlen` is untouched; Japanese strings return
exactly their old value.

Patching machine code: we write small MIPS routines, assemble them at a fixed address (`llvm-mc`), and either
overwrite a function in place or put the new code into a **code cave** — a region of the executable that is never
executed or read in practice. Our caves are debug error-message strings of the CRI audio middleware and lookup
functions made dead by our own rewrites. The routines were tested with **Unicorn** (a CPU emulator library) by
calling the patched functions directly with fake inputs, like unit-testing a function in isolation, before testing
in PPSSPP.

A trap we hit: one "unused" string region contained the literal text `AFS\0`, which the audio loader compares
against when opening archives. Overwriting it gave a black screen at boot. Bisection found it; the build tools now
refuse to touch those 4 bytes.

## 4. Text that is a picture: textures, palettes, sprite pieces

Much of the menu text is not text at all but **images** (GIM, the PSP's texture format). They are 8-bit **indexed**
images — each pixel is an index into a 256-colour palette, like a GIF — stored **swizzled** (in 16×8-byte tiles,
the order the GPU reads fastest).

For each picture, a JSON spec (`tools/images/specs`) lists the regions to replace: a box in texels, how to erase the
Japanese (make transparent, fill, or inpaint from surrounding pixels), the English text, font, size and colour. The
builder renders the English from real fonts at build time (4× supersampled, then downsampled, which gives natural
letter spacing at tiny sizes), quantises the result into the picture's *existing* palette and writes the pixels back
into the original file layout without changing headers. So the repository holds only coordinates, words and style
settings — never pixels from the game.

**Sprite pieces:** many labels are drawn at runtime by cutting fixed rectangles out of a texture and placing them
side by side (for example "Back to" + "Title" from separate pieces). The English for each piece must fit *its own*
rectangle exactly, or letters get clipped. We inferred the rectangles from gaps between Japanese glyphs and checked
them on screen. Stage names are drawn as three 62-pixel slices placed next to each other, so the English name is
rendered as one line and cut into three slices.

**Texture atlases:** battle dialogue and tutorial captions are drawn from a texture full of glyph cells (a sprite
sheet of characters). Version 0.3 used a trick that needed no code changes: since the game looks up two bytes at a
time, every *pair* of English letters ("He", "ll", "o ") became one atlas cell. It worked but was cramped and ran out
of cells. Version 0.4 replaced it with one letter per cell plus a width table and a rewritten drawer (a real VWF).

**3D label models:** the big suit names on the select screens are flat 3D quads (PMF2 models) with texture
coordinates pointing into a label texture. We re-packed the label texture with English names and adjusted the quads'
width and UV coordinates to match.

**Layouts are data (PMF2 quads, v0.4.4–v0.4.6).** Many menus and messages are not drawn by code at all. Each screen
has a layout model (PMF2): a list of named objects, each a short GPU display list of textured rectangles ("quads").
A quad says "cut this rectangle (UV) out of texture slot N and draw it at this position (XY)". A message like
"Start the battle with these members?" was several word pieces (*with these members* + *battle* + *start* +
*is that OK?*) placed left to right in Japanese order, so drawing English into the same pieces gave sentences in
Japanese word order. The fix needs no code: draw the whole English sentence into free space of the texture and rewrite
that object's quads in place to point at it — same number of quads and bytes, extra quads collapsed to zero area so
nothing is drawn. Think of editing the coordinates in a sprite-sheet layout file rather than the program. Texture
slots matter: the quad's texture index selects which picture of the texture file it samples, and several screens
share a picture, so a redraw is checked against every object that references it.

**Rounds as overlays.** The picture fixes after v0.4.2 were made in rounds (v0.4.4 rounds 1–2, v0.4.5 rounds 3–4, v0.4.6
rounds 5–6), each built on the previous round's version of a file, like layered patches: a round changes only its own
sub-files inside an archive entry and keeps every other byte. The build step `polish` replays the rounds in order
(`tools/images/polish/run.py`) and the newest version of each entry wins.

**Pilot and unit names** use a converter that maps each 2-byte Shift-JIS character to a cell in a glyph sheet. We
replaced the kana cells with Latin letters in all 9 copies of the sheet and pointed the name tables at full-width
English names (one Latin letter per 2-byte cell).

**The name keyboard (v0.4.7)** is three separate things that only agree by position: a picture layout (80 quads, each cutting one glyph
from the sheet), a table in the executable with the character each key types, and the cursor code. The original counts columns from the
right, because Japanese is read that way. We kept every key where it was and changed what is on it: the picture and the table are generated
from one file (`translations/keyboard.json`), so they cannot disagree. Three instructions changed: the start column (two places) and a
special case that skipped two dead keys. The voicing keys (which turn *ka* into *ga*) appear only when the last typed letter is in a small
list; that list was filled with a value no letter has. Trade-off: symbols such as "&" now live where kanji were, so a name typed with
kanji in the Japanese version shows symbols or blanks.

**Checking the text on screen (v0.4.8).** In short, all but 122 strings (110 apparently unused) and 12 pictures were seen, mostly by forcing the screen. Reading the files cannot show whether a line fits: only the game's own drawing code decides that.
So for v0.4.8 the running game was driven like a UI test. A saved emulator state puts it on a screen; a script then writes a new pointer
(or calls the game's own "show this message" routine) so that the next line appears there, takes a screenshot and checks it: text inside
its box, nothing clipped, expected width, not the same picture as before. Pictures are proven the other way round: blank the picture's
memory, take the frame again, and the pixels that changed are the ones it draws. A person still reads the contact sheets. The main
traps were false alarms of our own making: overwriting a string while the game is still drawing it gives mixed text, so each
write goes to a second buffer first. This found five faults that file checks had passed, for example a letter "T" on the wrong row,
because the redraw had assumed one tall label where the game cuts two sprites from the sheet.

## 5. Putting it back on the disc

The rebuilt archive can be larger than the original because recompressed files change size. The ISO filesystem
stores each file's start sector and length in a **directory record** (like an inode). If the new `X_DATA.BIN` does not
fit its old place, the builder writes it into the space of a large padding file (`DUMMY.BIN`) and edits the directory
records to point there — no other file moves. The decrypted EBOOT replaces the encrypted one in place; PPSSPP accepts
an unencrypted EBOOT.

For real hardware (v0.4.3) the EBOOT is **re-signed**. A retail PSP only runs executables wrapped in Sony's encrypted,
signed container (like a code-signed binary). Custom firmware and the Vita's PSP emulator also accept a container
signed with a publicly known key, which the open-source tool `sign_np` produces. The signed file is a few hundred bytes
bigger but still fits the sectors the old file used, so only its length in the directory record changes. The same
tool can also wrap the whole disc image in the format PSN downloads use (`EBOOT.PBP`, a container holding the
compressed, encrypted ISO plus the menu icon and title), which is what goes in `PSP/GAME/<id>/` on a memory stick
or becomes a Vita LiveArea bubble. The menu title comes from `PARAM.SFO`, a small key/value file (like a package
manifest); the English title is written into the existing fixed-size slot, so nothing moves.

Optionally the ISO is converted to **CHD**, a compressed disc-image format (per-2 KB-block zlib, deduplication of
repeated blocks) that PPSSPP reads directly. The repo's writer is pure Python and its verifier decompresses every
block and compares with the ISO.

## 6. Keeping the repository free of game data

- Translation files contain English only, keyed by archive index + slot, file offset, or SHA-1 of the original bytes.
- The EBOOT patch is a list of byte runs `{offset, sha1 of the bytes being replaced, new bytes}`. The new bytes are
  our code, tables and English text; the hash makes the patcher refuse a wrong input without storing the original.
- Pictures are regenerated from fonts against the user's own files; nothing rendered is committed.
- `scripts/scrub_check.sh` fails the build of a commit if Japanese characters, private paths, raw original bytes,
  large files or game-file extensions appear.

## 7. Trade-offs

- **In-place over relocation.** Rewriting strings in place keeps every pointer valid and avoids crashes like the
  Arcade one, at the cost of tight byte budgets (hence abbreviations, and the 8-character name tags).
- **Emulator first.** PPSSPP is the test target. Hardware support uses a third-party signing tool (sign_np) that is
  not shipped here, and has not yet been confirmed on a real PSP or Vita.
- **Reproducible vs. identical.** The EBOOT build reproduces the tested executable bit for bit, and the mission and
  unit text are byte-identical too. The pictures are regenerated, so a different font version or a single-pass build
  can change a few anti-aliased pixels; the tested release itself was produced in several incremental passes. For
  v0.4.6 the repo build matches 1,723 of the 1,737 archive entries exactly; the other 14 differ by at most a few
  percent of one picture's pixels (details in technical.md §7). Making them identical would mean publishing the
  tested pixels, which are derived from the game.
- **Emulator only for now.** v0.4.4–v0.4.6 were tested with the unsigned executable in PPSSPP; the v0.4.3 signing step
  for real hardware has to be rerun and tested on the new EBOOT.
