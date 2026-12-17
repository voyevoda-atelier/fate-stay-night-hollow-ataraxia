# Getting started

How to go from this repository and your own copy of a game to the game
running on an Android phone. Each step links to the page that explains it in
full.

There is no ready-made APK: you build the app yourself, once. Everything here
was done on one arm64 Android phone running Android 17; other devices have
not been tried. The app needs Android 10 or later (`minSdk` 29) and an arm64
device (only `arm64-v8a` is built). The app was only ever built on macOS
(Apple silicon); building on Linux or Windows has not been tried.

## What you need

- An Android phone (arm64, Android 10 or later) with enough free storage
  for the game files: the folders tested took about 8.5 GB (Fate/stay night)
  and about 5 GB (Fate/hollow ataraxia).
- A computer to build the app and prepare the files, with Python 3 and `adb`
  (Android platform tools), and a USB cable.
- Your own copy of the game, in the edition this port targets:
  - **Fate/stay night**: the archives of the original PC game *and* the
    community Ultimate Edition patch;
  - **Fate/hollow ataraxia**: the PC game, with the community English and
    PS Vita voice patches applied to it.

  The exact files are listed per game:
  [Fate/stay night](games/fate-stay-night.md#files-you-provide),
  [Fate/hollow ataraxia](games/fate-hollow-ataraxia.md#files-you-provide).
  This project provides none of them and does not say where to get them.

  The starting point is the game as installed on a PC. For Fate/stay night,
  the files tested came from a PC folder set up with the Ultimate Edition
  installer (base archives and patch), from the patch's v1.1.5 distribution,
  and, for `voice`, `sound` and `bgm`, from the original PC game's archives
  for its three routes (one set per route). For Fate/hollow ataraxia, from
  the PC game with the community patches applied.

## 1. Build the app

Follow [Android: building](android.md#building): it lists the tools, the
Android SDK packages (with the `sdkmanager` command), how to install vcpkg
and which variables to set. Building was only done on macOS (Apple silicon).
In short, from a clone of this repository, with JDK 17, bison 3.8 or later,
CMake 3.31.1 and vcpkg set up:

```bash
source tools/port/android/android-env.sh   # macOS with Homebrew; see android.md otherwise
./platforms/android/gradlew -p ./platforms/android --console=plain \
  -Pkrkr2.androidAbis=arm64-v8a assembleFsnDebug assembleFhaDebug
```

The first build has vcpkg build about a hundred libraries and takes long;
with vcpkg's binary cache already filled, a build from a fresh clone took
about a minute. Plan for several GB of free disk: the native build folder
alone took 2.8 GB.

You get one APK per game in
`platforms/android/out/android/app/outputs/apk/<fsn|fha>/debug/`. Build only
the game you want by naming only its task (`assembleFsnDebug` or
`assembleFhaDebug`).

## 2. Install it

Enable USB debugging on the phone, connect it, then:

```bash
adb install -r platforms/android/out/android/app/outputs/apk/fsn/debug/krkr2-fsn-1.5.0-arm64-v8a.apk
adb install -r platforms/android/out/android/app/outputs/apk/fha/debug/krkr2-fha-1.5.0-arm64-v8a.apk
```

The two games are separate apps, "Fate/stay night" and "Fate/hollow
ataraxia", and install side by side.

## 3. Prepare the game folder on the computer

Put every file the game needs in one flat folder, next to `data.xp3`.

**Fate/stay night**

- From the original PC game: `data.xp3`, `etc.xp3`, `video.xp3`, `voice.xp3`,
  `sound.xp3`, `bgm.xp3` (merged per route if needed, see below;
  [`xp3merge.py`](../../tools/port/README.md)).
- From the Ultimate Edition patch: `patch.xp3`, `patch_hd.xp3`,
  `patch_lang_english.xp3`, `patch_op.xp3`, `patch_vita_ost.xp3`.
- `config.ksc`: the one used in the tests came from the `android/` folder of
  the 2019 Ultimate Edition installer (v0.9.0); the v1.1.5 distribution has
  none. The game was never started without it, and its exact role is not
  established ([details](games/fate-stay-night.md#about-configksc)). Do not
  copy the `config.ksc` of a PC install: it holds an absolute Windows path.
- Only unencrypted archives have been tried. If your copy's archives are
  encrypted, the tools of this project cannot read them, and how the engine
  behaves with them has not been checked.
- If your copy has one `voice`, `sound` and `bgm` archive per route, merge
  each kind into one archive, for example:

  ```bash
  python3 tools/port/common/xp3merge.py voice.xp3 <Fate>/voice.xp3 \
      <Unlimited Blade Works>/voice.xp3 <Heaven's Feel>/voice.xp3
  ```
- Keep `bgm.xp3` even if you plan to use the Vita soundtrack: without it the
  game starts without music.

**Fate/hollow ataraxia**

- Every `.xp3` archive of your PC copy of the game and of the community
  patches applied to it.
- `config.ksc` and `xp3filter.tjs` from the `Android/` folder that comes with
  those community patches.
- The folder tested also held a `settings.tjs`; where it comes from and
  whether it is needed were not established.
- The gallery fix, which you build from your own files (without it the
  gallery crashes when a page is turned on a touch screen):

  ```bash
  python3 tools/port/fha/fha_make_fix_patch.py <game folder> patch_zz_android_fix.xp3
  ```

  Put `patch_zz_android_fix.xp3` in the same folder. Your archives are not
  modified. [Why and how](games/fate-hollow-ataraxia.md#how-patches-are-applied-the-gallery-fix).

## 4. Copy the folder to the phone

Copy the content of the folder to the phone's shared storage, under exactly
this name:

| Game | Folder on the phone |
|---|---|
| Fate/stay night | `/sdcard/FateStayNight/` |
| Fate/hollow ataraxia | `/sdcard/FateHollowAtaraxia/` |

`/sdcard/` is the top of the phone's internal storage, the level where
`Download` and `DCIM` are. Any way of copying files works; with `adb`:

```bash
adb push <game folder>/. /sdcard/FateStayNight/
```

`data.xp3` must end up directly in that folder, not in a sub-folder.

## 5. First launch

Open the app. Because the game sits on shared storage, the app first shows
a "Storage access" message: tap OK, then allow access to all files on the
system screen that opens. When you come back from that screen, the app
restarts by itself and starts the game. This is the Android 11 and later
path, the one tried (on Android 17). On Android 10 the code asks for the
older storage permission instead and does not restart by itself; that case
was not tried.

If the engine's file browser opens instead of the game, the app did not find
`data.xp3`: check the folder name and that the file is directly inside it.
[Where the app looks for the game](android.md#where-the-app-looks-for-the-game).

## Saves and updates

- Saves are written next to the game: `savedata/` for Fate/stay night,
  `fateha_savedata_krkrz/` for Fate/hollow ataraxia. Copy that folder to keep
  a backup.
- Because the game files and the saves are on shared storage, they survive
  uninstalling the app.
- To update, rebuild and run `adb install -r` again. Keep building on the
  same computer with the same debug key: an APK signed with another key
  cannot update the installed app.

## Optional

- **Engine settings** (frame rate, renderer) without rebuilding: put a
  `Kirikiroid2Preference.xml` next to `data.xp3`; examples in
  `tools/port/common/settings/`. The default is 60 frames per second; the
  30 frames per second example keeps the phone cooler, with less even motion.
- **Fully unlocked progress** (galleries, endings, music) built from your own
  save and scripts: see the per-game pages and the
  [tools README](../../tools/port/README.md).

## If something goes wrong

| What you see | Likely cause |
|---|---|
| The engine's file browser instead of the game | `data.xp3` not found: wrong folder name, or files in a sub-folder; or file access was refused or cancelled (grant it in the system settings, then reopen the app) |
| Fate/stay night does not start, with encrypted archives | not supported or not tried: only unencrypted archives were tested |
| Fate/stay night has no music | `bgm.xp3` is missing |
| Fate/hollow ataraxia's gallery crashes when turning a page | `patch_zz_android_fix.xp3` is missing |
| `adb install` refuses to update the app | the APK was signed with a different key than the installed one |

Good to know before playing (visual effects that are not drawn, plugins): see
the [README](../../README.md#good-to-know) and each game's page.
