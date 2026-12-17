# Decisions

The choices made during the port, one per entry: context, options that were
considered, the choice, why, and what follows from it. Where the record does
not say which alternatives were weighed, the entry says so rather than
inventing them.

## Engine: krkr2

- **Context**: running Fate/stay night with the Ultimate Edition patch as a
  native Android app.
- **Options**: [krkr2](https://github.com/2468785842/krkr2) (active,
  modernised Kirikiroid2 code base with an Android Gradle build); a stale fork
  of it; krkrsdl2, whose own documentation says commercial games are not
  supported; a web-based scrolling reader for Fate/stay night, which is not a
  Kirikiri engine (its own small scenario interpreter, no TJS, no saves or
  menus).
- **Choice**: krkr2.
- **Why**: the Ultimate Edition patch officially targets Kirikiroid2 on
  Android, so that engine family was the lowest-risk path; krkr2 is its
  maintained successor.
- **Consequences**: the patch's Android support (script stubs for the
  TYPE-MOON DLLs) is used as is; engine gaps are fixed in this fork (see
  [engine changes](engine-changes.md)).

## One app per game

- **Context**: the stock app is a generic launcher with a file browser.
- **Options**: not recorded beyond keeping the file browser.
- **Choice**: one Gradle flavor per game, each with its own application id,
  label and data folder; one native library for all.
- **Why**: the games install side by side and start directly; the native code
  picks the data folder from the package name, so no game-specific build of
  the engine is needed.
- **Consequences**: each app has its own private storage and permission. The
  package names still start with `org.github.krkr2.`.

## The player provides the game files, on shared storage

- **Context**: the games are commercial; their files cannot be shipped.
- **Options**: the app's private folder (`Android/data/<package>/files/game/`,
  no permission) or a folder on shared storage (`/sdcard/<Game>/`, needs the
  all-files permission).
- **Choice**: support both, private folder first.
- **Why**: files pushed into the private folder with `adb` belonged to the
  shell user and could not be read by the app on the emulator without extra
  steps; a folder on shared storage is easy to copy to over USB.
- **Consequences**: the app asks for the all-files permission when it uses
  shared storage, and restarts once it is granted. On a real phone the user
  grants it; it is never granted by a script.

## Fix game scripts next to the game, not inside its archives

- **Context**: the hollow ataraxia gallery crashed on touch screens because
  of one uninitialised variable in a game script.
- **Options**: modify the game's archive, or ship a fixed copy of the script
  in a new archive.
- **Choice**: a new archive, `patch_zz_android_fix.xp3`, which the pack mounts
  last, built by a tool from the player's own `patch3.xp3`.
- **Why**: the original files stay untouched; the fix contains only the
  corrected script, and the published tool contains only the change, not the
  game's script.
- **Consequences**: the player has to build the fix once and copy it next to
  the game. Future script fixes can be added to the same tool.

## No decryption keys in the code

- **Context**: hollow ataraxia's archives are encrypted; reading them on a
  computer helps to study and fix the game.
- **Choice**: `cxdec.py` transcribes the generic algorithm and reads the
  4 KiB table and the two boundary constants from the player's own
  `xp3filter.tjs` at run time. On the phone the engine runs the pack's own
  filter script.
- **Why**: a published tool should not contain any game's key material.
- **Consequences**: the tool is useless without the player's copy. The
  archive tools read unencrypted archives and, through `cxdec.py`, the
  hollow ataraxia pack's archives; the encrypted archives of the original
  Fate/stay night edition are not supported.

## Fully unlocked progress generated from the player's files

- **Context**: rereading favourite scenes, or reaching the extras, without
  replaying both games from the start.
- **Choice**: tools that complete a save the game itself created, using the
  game's own scripts to list scenes, pictures, music and pages, instead of
  distributing save files.
- **Why**: a save file would carry the game's data; the tools carry none.
- **Consequences**: the player needs the text scripts extracted from their
  archives; `tools/port/common/xp3extract.py` and
  `tools/port/fsn/fsn_unpack_amalgam.py` do it (see the
  [tools README](../../tools/port/README.md)). Two pitfalls were found and handled: Fate/stay night's 41st Tiger
  Dojo stamp crashes the endings list (the tool sets 40), and its gallery
  layout cache must be dropped.

## 60 frames per second by default, software renderer

- **Context**: the phone got warm while the game sat idle, so the first
  versions ran at 30 frames per second. That limit later proved uneven to
  the eye, because it does not follow the display.
- **Options**: 30 or 60 frames per second; the engine's `opengl` renderer.
- **Choice**: 60 fps by default; keep the default renderer.
- **Why**: smooth motion matters more than the idle load 30 fps saved (17 %
  of a core instead of 37 %). The `opengl` renderer gave no gain at the
  title screen and drew black boxes behind the title menu text.
- **Consequences**: the 120 Hz display is asked for 60 Hz. Players can still
  change `fps_limit` and `renderer` with a `Kirikiroid2Preference.xml`.

## Optimise the debug build instead of using a release build

- **Context**: the debug variant ran unoptimised native code.
- **Choice**: build native code with `RelWithDebInfo` in the debug variant.
- **Why**: the app keeps the debug signature and the debuggable flag, so an
  update installs over the previous one without uninstalling it (which would
  delete the app's private data).
- **Consequences**: no release signing set up; a signed release build was
  never made.

## Leave memory growth and video decoding alone

- **Context**: memory grew from about 440 MB to 760 MB over the Fate/stay
  night prologue; the openings are heavy to decode.
- **Choice**: no change.
- **Why**: the growth was an image cache that drops back to about 400 MB.
  Video decoding is already multi-threaded, and the patch's openings are
  10-bit H.264 at 1440×1080, which phone hardware decoders do not support; the
  patch's own lower movie quality option is the lever.

## Effects that do not exist on Android

- **Context**: the Ultimate Edition patch replaces TYPE-MOON's effect DLLs
  with script stubs on Android, so smudge, noise, contrast, haze, sparks and
  other effects do nothing.
- **Choice**: not addressed in this version.
- **Why**: re-implementing them natively in the engine would be the way to
  restore them; it has not been done.
- **Consequences**: listed under known limitations.

## Mahoyo (2012 edition) on krkr2: abandoned

- **Context**: the same engine was tried on a Kirikiroid2 package of the 2012
  PC edition of Mahoyo; it booted to its first chapter on the emulator, with
  open questions (translation patch not applied, missing plugins, alpha
  movies).
- **Options**: continue, or use a separate, existing native port of the
  later Steam edition.
- **Choice**: the other port; the `mahoyo` flavor is kept but not
  maintained.
- **Consequences**: the engine changes made for it (Shift-JIS and GBK,
  `layerExImage`) stay, since they help other games.

## Launcher icons use the games' title logos

- **Context**: the launcher icons used on the test phone were composed from
  the games' title screens: the title logo over a heavily blurred crop of the
  title background. The rule of this project is to
  publish no game content, and a first draft of this repository shipped
  upstream krkr2's icon for every flavor instead.
- **Options**: upstream's icon for both apps (two identical icons on the home
  screen, nothing telling the games apart); a neutral icon drawn for the
  project; the games' own title logos.
- **Choice**: the title logos, as the single exception to the no-game-content
  rule. These icons are the only game artwork in the repository: no
  illustration, character art or screenshot is included. The icon composer
  (`tools/port/android/make-icons.py`) contains no image and reads its layers
  from the player's copy.
- **Why**: each app is a launcher for one specific game, and its logo is what
  identifies it on a phone.
- **Consequences**: the logos belong to TYPE-MOON and are used here only to
  identify the games; this project claims no right over them and will replace
  them with neutral icons if the rights holder asks (by opening an issue, as
  the README's "Requests and feedback" section says).

## Testing on emulators and on the phone

- **What happened**: the first changes were tried on an Android 14 emulator
  (12 and 13 November 2026), the next twelve directly on the phone. An
  emulator set up like the phone (2448×1848, 420 dpi, Android 17) was
  created at the end of 13 November or on 14 November (the notes do not say
  which) and served for the later work, hollow ataraxia among it. The
  **Checked** line of each [engine change](engine-changes.md) says where that
  change was verified.
- **Choice**: from then on, changes were to be tried on that emulator before
  the phone. Automated tap loops were kept off the phone where possible: they
  heat it and make it unusable; the game's own auto-read and skip were
  preferred.

## Files removed from the upstream tree

- **Context**: upstream krkr2 keeps sample files for its E-mote
  (motionplayer) work in `tests/test_files/emote/`: a character model
  (`.psb`) with its JSON export and an interface image (`.pimg`) taken from a
  commercial game, and a unit test (`tests/unit-tests/plugins/psbfile-dll.cpp`)
  that opens them, with the value needed to decrypt the model. Upstream also
  ships GitHub Actions workflows that build and publish binaries for every
  platform and need secrets.
- **Choice**: both are removed from the tree in this fork, in two commits of
  their own; the unit test goes with the samples, together with its CMake
  directory (`tests/unit-tests/plugins/`, which held only that test). The git
  history inherited from upstream is not rewritten, so those files remain in
  the old commits.
- **Why**: apart from the launcher icons (see above), this project ships no
  game data, and its own files contain no decryption value taken from a game
  (the upstream documentation of the motionplayer plugin, kept unchanged in
  `cpp/plugins/motionplayer/docs/`, still quotes the one the removed test
  used); the workflows publish artifacts this fork does not produce and are
  not maintained here.
- **Consequences**: the Android build never used the samples (tests are not
  built for Android). On a desktop build, the two test cases that read them
  would fail without them, so their test file is removed; with it goes a
  third, synthetic test case of the same file (texture index parsing). The
  remaining test configuration was checked by reading it, not by building it.
  The manual motionplayer comparisons described in
  `cpp/plugins/motionplayer/docs/` can no longer be run from this repository;
  those upstream pages, kept unchanged, still describe the samples. There is
  no continuous integration; upstream's build guide
  (`docs/guides/building.md`) and `docs/subsystems/android-input.md` still
  refer to upstream's workflows. Upstream's two READMEs, English and Chinese,
  are not kept in this fork because of their build status badges: the README
  links to upstream instead, and two upstream pages (`AGENTS.md`,
  `docs/README.md`) now point to a Chinese README that is no longer there.
  Upstream third-party binaries (Java SDK archives under
  `platforms/android/libcocos2dx/java/libs/`, a font in `assets/`) are kept
  as upstream ships them.
