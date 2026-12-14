# Fate/stay night [Réalta Nua]

The port runs the PC version of *Fate/stay night [Réalta Nua]* with the
community **Ultimate Edition** patch, which adds HD images, the English
translation, the PS Vita openings and soundtrack, and support for
Kirikiroid2-style engines on Android. Tested with Ultimate Edition v1.1.5 and
English patch v3.5.2.

## Files you provide

All in one folder, flat, next to `data.xp3` (on Android:
`/sdcard/FateStayNight/`, see [Android](../android.md)).

| Archive(s) | Comes from | Needed for |
|---|---|---|
| `data.xp3`, `etc.xp3`, `video.xp3` | the original PC game | scripts, system files, videos |
| `voice.xp3`, `sound.xp3`, `bgm.xp3` | the original PC game (one install per route: Fate, Unlimited Blade Works, Heaven's Feel) | voices, sound effects, original music |
| `patch.xp3`, `patch_hd.xp3`, `patch_lang_english.xp3`, `patch_op.xp3`, `patch_vita_ost.xp3` | the Ultimate Edition patch | the patch itself, HD images, English text, openings, Vita soundtrack |
| `config.ksc` | the `android/` folder of the 2019 Ultimate Edition installer (see [below](#about-configksc)) | not established |

Only unencrypted archives have been tried. If your copy's archives are
encrypted, the tools in `tools/port/` cannot read them, and how the engine
behaves with them has not been checked.

### About `config.ksc`

The `config.ksc` used in all the tests is the one found in the `android/`
folder of the 2019 Ultimate Edition installer (v0.9.0); the `Android/` folder
of the v1.1.5 distribution holds only an empty `xp3filter.tjs`. It is a
one-line dictionary that sets `saveDataLocation` to a relative folder name,
yet saves went to `savedata/`, so its exact role is not established. The game
was never started without it. The `config.ksc` written by a PC install holds
an absolute Windows path and should not be copied.

Notes from setting this up:

- When the original game is installed per route, the `voice`, `sound` and
  `bgm` archives exist once per route. `tools/port/common/xp3merge.py` merges
  them into one archive each; there was no name conflict between routes.
  In the copies used here these archives were not encrypted, and `bgm` and
  `sound` were XP3 archives embedded after an executable stub, which
  `xp3lib.py` handles.
- The base game's image archives (`image`, `fgimage`, `bgimage`) are not
  needed in HD mode.
- `bgm.xp3` is needed even though the patch ships the Vita soundtrack: the
  patch's music selection defaults to the original track of the base game and
  only uses the Vita version when it is chosen in the in-game music settings.
  Without `bgm.xp3` the game plays without music.
- With all of the above, the scenario's references resolved as follows:
  sound effects 465/465, music 106/106, voices 28,825/28,874 (see known
  issues).

## How the Ultimate Edition patch works on this engine

- The patch's effective scripts are packed inside `startup.tjs` (and
  `config.tjs`) of `patch.xp3`, as one large dictionary of file names and
  contents. To read them, unpack that dictionary with
  `tools/port/fsn/fsn_unpack_amalgam.py <patch.xp3> <out>`.
- The patch switches to its Android support when `System.osName` starts with
  "android". It then replaces the TYPE-MOON effect DLLs (`util`, `dirlist`,
  `filter`, `resize`, `drawer`, `firespark`, `slideopen`, `wallpaper`,
  `kri18n`) with script stubs. Most visual effects (smudge, noise, contrast,
  haze, sparks, lens, vortex, line drawing) therefore do nothing on Android.
- The patch enables its HD mode only when the engine declares itself
  "Kirikiri Z" (the `kirikiriz` preprocessor value). This fork sets it; without
  it the patch falls back to the base game's images, which are then required.
- Patch options set in the game's menus apply and persist on Android: for
  example, unticking the TYPE-MOON logo on start-up brought the time to the
  title screen to about 4 s.

## Saves and progress

- Saves are in `savedata/` next to `data.xp3`.
- All unlocks are global and live in `savedata/datasu.ksd`, a TJS dictionary
  stored compressed (header `FE FE 02`, zlib).
- What it holds: route ending flags, Last Episode flags, the Tiger Dojo stamps,
  Servant status sheets and the weapon list, flowchart scenes
  (`trail_<flowchart>-NN`), gallery pictures (`displayedPictures`), music,
  sounds, movies, and one "read" mark per page of every scenario file.
- The game caches the layout of its galleries in `sf.imagenames` and
  `sf.imagecount` the first time they are opened and never rebuilds it, so
  pictures unlocked later in other sections stay invisible until that cache is
  removed.
- There are 40 Tiger Dojo stamps; a 41st one makes the endings list crash.
- `tools/port/fsn/fsn_full_save.py` builds a fully unlocked `datasu.ksd` from
  one the game created and from the text scripts extracted from your own
  archives with `tools/port/common/xp3extract.py` and
  `fsn_unpack_amalgam.py` (commands in the
  [tools README](../../../tools/port/README.md)). It also drops the gallery
  cache. Keep a copy of your `savedata/` first. The archives must be
  unencrypted, as the ones tested were; the encrypted archives of the
  original edition are not supported.
- Checked on a computer: from the same input save, the tool run on scripts
  extracted that way writes the same `datasu.ksd`, byte for byte, as the
  earlier version of the tool (the one used for the phone tests) run on an
  earlier extraction converted to UTF-8.

## Verified

On the phone:

- the whole prologue (680 pages) with no missing-file error; voices, sound
  effects and music (checked by ear); the in-game menu, settings, saving,
  loading, the title screen; the opening video plays to the end and returns
  to the title;
- quitting the game (after the fix of the audio thread, see
  [engine changes](../engine-changes.md#stop-the-audio-thread-before-waiting-for-it));
- fully unlocked progress: the galleries, including the "Another" gallery
  (8 pages once the layout cache is dropped);
- an 8-minute Auto Read session: game at 5–19 % of a core while reading,
  zero engine errors. Auto Read stopped once after about 3 minutes; this did
  not happen again in a second 5-minute run and was most likely a touch on the
  screen.

Idle load at the title screen: about 5 % of a core.

On the emulator, with the fully unlocked progress: cleared title screen with
Last Episode, Extra menu, endings list (5 endings, 40 stamps), Status,
Weapons, the three route galleries, Music and Movie menus open without error.

## Known issues and what was not verified

- 49 voice references in the scenario resolve to no file in the archives; the
  cause is unknown (they are not in the adult-content patch either).
- Visual effects replaced by stubs (see above) are not drawn.
- A harmless error is logged at start-up, `config.tjs(103)`, from the patch's
  script loader; it was already there before any change in this fork.
- The flowchart has not been opened with fully unlocked progress.
- The patch's "Scene" menu, disabled in the patch and marked as a test, was not
  enabled.
- Only the `arm64-v8a` build was tested.
