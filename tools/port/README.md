# Port tools

Small tools written while porting Fate/stay night and Fate/hollow ataraxia.
They contain **no game files**: the tools that read game data (archives,
scripts, decryption filter, image layers) take it from **your own copy** of
the games, given as an argument or through an environment variable.

Requirements: Python 3 (standard library only); for `android/`, also `zsh`,
`adb`, `ffmpeg` (icons) and `sips` (macOS, screenshots).

```
tools/port/
├── common/    XP3 archives, engine settings examples (any platform)
├── fsn/       Fate/stay night
├── fha/       Fate/hollow ataraxia
└── android/   Android only: build environment, emulator and phone scripts, launcher icons
```

## `common/`

| Tool | Purpose |
|---|---|
| `xp3lib.py` | Minimal XP3 reader module, including archives wrapped in an executable (`MZ`). It decrypts nothing. Used by the other tools. |
| `xp3inspect.py <archive.xp3>…` | Archive summary: number of entries, protected, compressed, extensions, first bytes of a few entries as stored. |
| `xp3extract.py [--filter xp3filter.tjs] [--ext …] [--all] OUT <archive.xp3>…` | Extracts each archive to `OUT/<archive name>/`, by default only the text scripts the progress tools read (`.ks .tjs .fcf .txt .csv .ksc`), written exactly as stored. `--filter` decrypts "cxdec" archives with the game's own `xp3filter.tjs` (see `fha/cxdec.py`). |
| `xp3merge.py [--dry] OUT IN1 IN2…` | Merges several XP3 archives into one (segments copied verbatim, the first input wins on a name clash); used to join `voice`/`sound`/`bgm` archives shipped once per route. |
| `settings/Kirikiroid2Preference-fps30.xml`, `…-fps30-opengl.xml` | Examples of engine settings that need no rebuild: rename to `Kirikiroid2Preference.xml` and put it next to `data.xp3`. |

## `fsn/` — Fate/stay night

| Tool | Purpose |
|---|---|
| `fsn_unpack_amalgam.py <patch.xp3> <out>` | The Ultimate Edition patch keeps most of its scripts packed in one dictionary inside `startup.tjs` (and `config.tjs`) of `patch.xp3`; this writes each of them to `<out>/<name>`. |
| `fsn_full_save.py <scripts> <datasu.ksd in> <datasu.ksd out>` | Fully unlocked progress (Ultimate Edition), built from a `datasu.ksd` the game created and from the text scripts extracted from your archives: endings, the 40 Tiger Dojo stamps (a 41st one crashes the endings list), status sheets, flowchart scenes, galleries, music, movies, pages read. Also drops the gallery layout cache (`imagenames`, `imagecount`). Uses the TJS dictionary reader from `fha/fha_full_save.py`. |

Scripts folder for `fsn_full_save.py`, from your own copy (`G` = the game folder):

```sh
python3 common/xp3extract.py scripts $G/data.xp3 $G/etc.xp3 $G/patch.xp3 $G/patch_lang_english.xp3
python3 fsn/fsn_unpack_amalgam.py $G/patch.xp3 scripts/amalgam/patch
```

These archives must be unencrypted, as were the ones this port was tested
with. The encrypted archives of the original edition are not supported.

## `fha/` — Fate/hollow ataraxia

| Tool | Purpose |
|---|---|
| `fha_make_fix_patch.py <game folder> <out.xp3>` | Builds `patch_zz_android_fix.xp3`, the touch-screen gallery fix: reads `gallerymenulayer.tjs` from **your** `patch3.xp3`, initialises `_curimage` to -1 (the value the script already uses for "no thumbnail") and writes it to a small archive encrypted like the others. Put the result next to `data.xp3`. |
| `fha_full_save.py <scripts> <save in> <save out> [ticket] [target ticket]` | Fully unlocked progress: completes a ticket (`ticket<N>.bmp` = BMP thumbnail followed by a TJS dictionary) and marks every page as read in `datasu.ksd`. Holds the TJS dictionary reader/writer (`parse`, `dump`, `read_text`, `write_text`). |
| `cxdec.py` | Offline reader for the "cxdec"-encrypted archives: a Python transcription of the generic cxdec scheme. The 4 KiB table and the two boundary constants are read **at run time** from the pack's `xp3filter.tjs`; nothing is copied here. |

Scripts folder for `fha_full_save.py`, from your own copy of the game with
its community patches:

```sh
python3 common/xp3extract.py --filter $G/xp3filter.tjs scripts $G/data.xp3 \
    $G/patch.xp3 $G/patch2.xp3 $G/patch3.xp3 $G/patch_lang_english.xp3
```

Both progress tools read scripts as the game stores them (UTF-16 with a byte
order mark, or Kirikiri's `FE FE` text modes) as well as UTF-8.

Keep a copy of your saves before replacing them.

## `android/` — Android only

`zsh` scripts; they source `android-env.sh` when it is present. Device: the
only one adb sees, otherwise `ANDROID_SERIAL=<serial>` (or `DEV=<serial>`).
Screenshots and logs go to `OUT` (default `./logs/runs`).

| Tool | Purpose |
|---|---|
| `android-env.sh` | Variables to build the engine on macOS with Homebrew (JDK 17, SDK and NDK 28.0.13004108, CMake 3.31.1, bison, vcpkg). Every path can be overridden by setting the variable before sourcing the file (`KRKR2_JAVA_HOME`, `ANDROID_HOME`, `ANDROID_NDK`, `VCPKG_ROOT`, `ANDROID_AVD_HOME`). Source it from the repository root: `source tools/port/android/android-env.sh`. |
| `run-test.sh <label> [wait]` | Emulator: installs the APK of flavor `FLAVOR` (`fsn` by default, or `fha`), grants all-files access with `appops` (**emulator only**: on a real phone the user grants it in the app), starts the game, takes a screenshot and summarises the log. |
| `fold-shot.sh <label> [x y] [wait]` | Optional tap, then a screenshot of the **active** display (foldable phones with two displays need `screencap -d`). |
| `fold-tap.sh <gx> <gy>` | Taps at game coordinates (800×600), converted for the active display. |
| `fold-cpu.sh <label>` | Idle load of the game, memory, temperatures (`PKG` picks the app). |
| `fold-thermal.sh [minutes]` | Minute-by-minute log (temperatures, load, pages read) without sending any input to the phone. |
| `fold-soak.sh [log] [max temp.]` | Fate/stay night: runs through the prologue with **bursts of taps** for an endurance test. Emulator only, or a short test you watch (the phone heats up). |
| `make-icons.py [--export]` | Composes launcher icons for both games from their title screens. The title-screen layers **are not provided**: extract them from your own copy into the folder named by `ICON_SRC` (expected names at the top of the script). Without `--export` only previews are written; with it, the icons are copied into `platforms/android/app/res` and `res-fha`. |

The launcher icons this script produced are committed in
`platforms/android/app/res` and `res-fha`; they are the only game artwork in
the repository (the two title logos, which belong to TYPE-MOON).
