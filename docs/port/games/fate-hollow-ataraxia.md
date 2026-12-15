# Fate/hollow ataraxia

The port runs the PC version of *Fate/hollow ataraxia* that you own, with
the community patches applied to it as tested: the English patch 1.2.0, the
PS Vita voice patch 1.0.0 (about 24,000 `.at9` and 4,700 `.opus` voice
files) and other community patches (`patch_vita`, `patch_op`…). These
community patches already target Kirikiroid2 on Android: they come with an
`Android/` folder for it. In the rest of this page, "the pack" means your
game together with these patches.

## Files you provide

All in one folder next to `data.xp3` (on Android:
`/sdcard/FateHollowAtaraxia/`, see [Android](../android.md)):

- every `.xp3` archive of the game and of the pack's patches;
- `config.ksc` and `xp3filter.tjs` from the pack's `Android/` folder;
- the folder tested also held a `settings.tjs` (112 bytes); where it comes
  from in the pack and whether it is needed were not established;
- `patch_zz_android_fix.xp3`, the gallery fix you build yourself (below).

## Encrypted archives

The archives of this pack are encrypted with the scheme known as "cxdec" (a
per-file key derived from the file's hash). The pack's `xp3filter.tjs`
implements the decryption in TJS script; the engine loads it automatically
when it sits next to `data.xp3`, so the game reads its archives without any
key in the engine.

To read the archives on a computer, `tools/port/fha/cxdec.py` is a Python
transcription of the same generic scheme. Its 4 KiB control table and its two
boundary constants are read at run time from your `xp3filter.tjs`; the tool
contains none of them. `tools/port/common/xp3extract.py --filter
<xp3filter.tjs>` uses it to extract files from the pack's archives.

## How patches are applied: the gallery fix

The pack's start-up script mounts every `patch_*.xp3` found next to
`data.xp3`, in alphabetical order, and a file found in a later archive wins.
That gives a clean way to fix a script without touching the original
archives: put the fixed file in an archive whose name sorts last.

The fix needed on a touch screen:

- **Symptom**: some pictures seemed to be missing. The first page of the
  gallery opened, but the first page turn stopped the script with an
  exception, and the error box stayed in front of the gallery.
- **Cause**: in `gallerymenulayer.tjs`, the variable `_curimage` starts as
  `void`. From reading the script, on a PC the mouse or the keyboard focus
  should set it before the gallery reads it; on the phone nothing had, and
  looking up a table entry with `void` fails with "Not a function or invalid
  method/property type". That message is only in the log: the game's own
  error handler then fails too, and the box on the screen shows its error,
  "Cannot convert the variable type (() to Object)".
- **Fix**: initialise it to -1, the value the script itself uses for "no
  thumbnail selected".
- **Delivery**: `tools/port/fha/fha_make_fix_patch.py <game folder> <out.xp3>`
  reads that script from your own `patch3.xp3`, changes that one declaration,
  encrypts the result the same way as the rest of the pack (the transform is
  a symmetric XOR keyed by the file's adler32) and writes
  `patch_zz_android_fix.xp3`. The archive contains only the corrected script,
  built from your copy. More fixes can be added to the `FIXES` table of the
  script.

Verified: the archive produced by the tool is byte-for-byte identical to the
one installed on the test phone. With it in place, five of the 13 pages of
the "hollow ataraxia" gallery, first and last included, and five pages of
"Another" were opened on the phone without a script error.

## Saves and progress

- Saves go to `fateha_savedata_krkrz/`, in the format of the Kirikiri Z mode
  of the engine, which differs from the PC version's.
- Progress is stored **per ticket** (the game's save slots): `ticket<N>.bmp`
  is a BMP thumbnail followed by a TJS dictionary holding the flowchart
  scenes (`trail_<flowchart>-NN`), gallery pictures (`displayedPictures`),
  music and sounds (`playedMusic`, `playedSE`), wallpapers (`wp-<name>`) and
  story flags.
- The per-page "read" marks are global, in `datasu.ksd`.
- `tools/port/fha/fha_full_save.py` completes a ticket from one the game
  created (optionally writing it to another slot so your own ticket stays
  untouched) and marks every page as read. It reads the text scripts
  extracted from your archives with `tools/port/common/xp3extract.py`
  (command in the [tools README](../../../tools/port/README.md)). Keep a
  copy of your save folder first.
- Checked on a computer: from the same input save, the tool run on scripts
  extracted that way writes the same ticket, byte for byte, as the earlier
  version of the tool (the one used for the phone tests) run on an earlier
  extraction converted to UTF-8, and the same `datasu.ksd` apart from
  `lastPlayDatetime`, which the tool sets to the time of the run.

## Verified

On the phone: menus, English text, the PS Vita voices
(checked by ear), saving and resuming, quitting (after the fix of the audio
thread), both galleries. A fully unlocked ticket in the second slot shows
Completion 100.0 % (251/251). Idle load: 3.5 % of a core.

On the emulator: ticket menu, title, new game, 280 pages of the prologue
without script error, system menu, save and continue; with the unlocked
ticket, the cleared title screen, the Extra menu, and a scene replay.

## Known issues and what was not verified

- Load while reading was never measured. The pack's own notes warn that
  decrypting in script can make text lag on Kirikiroid2; if that shows up,
  decrypting the archives once on a computer would avoid it. Not done.
- The mini-games and the music test were not opened.
- A later HD image patch for this game (2024) exists; it was not used or
  tested with this port.
- Only the `arm64-v8a` build was tested.
