# Fate/stay night & Fate/hollow ataraxia on phones

Play the PC visual novels **Fate/stay night [Réalta Nua]** (with the
community *Ultimate Edition* patch) and **Fate/hollow ataraxia** (with the
community English and PS Vita voice patches) on a phone, each as its own
app, using **your own copy of the games**. No APK and no game file is
provided, and none will be sent on request.

**Platforms:** Android today (tested on a foldable phone). iOS: not done.

> **Unofficial fan project, not affiliated with or endorsed by TYPE-MOON.**
> The current tree contains no game files and links to none: it holds an
> engine and tools only, and archives, scripts, images, sounds and videos come
> from the copy of the games you own. The one exception is the launcher
> icons, composed from the two games' title screens (the logo over a blurred
> background), which belong to TYPE-MOON
> (see [decisions](docs/port/decisions.md#launcher-icons-use-the-games-title-logos)).
> The git history inherited from upstream
> krkr2 does contain upstream's test samples, among them files from a
> commercial game, which this fork removed from the tree (see
> [decisions](docs/port/decisions.md#files-removed-from-the-upstream-tree)).

Both games are long visual novels, almost all reading, which suits a phone;
their PC editions run on Windows. This project runs the PC files you already
own on a phone, unchanged.

**Buying the games.** The current official editions are
[Fate/stay night REMASTERED](https://store.steampowered.com/app/2396980/Fatestay_night_REMASTERED/)
and
[Fate/hollow ataraxia REMASTERED](https://store.steampowered.com/app/2396990/Fatehollow_ataraxia_REMASTERED/)
(TYPE-MOON, published by Aniplex, on Steam). This port is not a replacement
for them: it expects the files of the original PC editions
(Fate/stay night [Réalta Nua] and Fate/hollow ataraxia) that you own, and has
not been tried with the REMASTERED editions.

The games on VNDB: [Fate/stay night](https://vndb.org/v11),
[Fate/hollow ataraxia](https://vndb.org/v50).

Under the hood it is a fork of [krkr2](https://github.com/2468785842/krkr2),
the cross-platform Kirikiri (KiriKiri 2 / Kirikiri Z) engine by 2468785842 and
contributors; the engine work is documented in
[`docs/port/`](docs/port/README.md).

## Getting started

There is no ready-made APK: you build the app once, then copy your own game
files to the phone. In short:

1. Build the app for your game (`assembleFsnDebug`, `assembleFhaDebug`).
2. Install it with `adb install`.
3. Gather the game's files in one folder (and, for hollow ataraxia, build
   the gallery fix from your own files).
4. Copy that folder to `/sdcard/FateStayNight/` or
   `/sdcard/FateHollowAtaraxia/` on the phone.
5. Open the app and grant file access when asked.

The step-by-step guide, with the exact file lists and a troubleshooting
table, is [`docs/port/getting-started.md`](docs/port/getting-started.md).

## Contents

- [Getting started](#getting-started)
- [Games](#games)
- [What you need to provide](#what-you-need-to-provide)
- [Building (Android)](#building-android)
- [What this fork changes in the engine](#what-this-fork-changes-in-the-engine)
- [Tools](#tools)
- [Known limitations](#known-limitations)
- [Requests and feedback](#requests-and-feedback)
- [Credits and licences](#credits-and-licences)
- [Upstream documentation](#upstream-documentation)

## Games

One code base, one app per game. On Android each game is a Gradle flavor with
its own application id, name and data folder, so the games install side by
side.

| Game | Android flavor | Android package | Android data folder | Status |
|---|---|---|---|---|
| Fate/stay night [Réalta Nua] + Ultimate Edition patch | `fsn` | `org.github.krkr2.fsn` | `/sdcard/FateStayNight/` | Playable from start to finish |
| Fate/hollow ataraxia + community English and PS Vita voice patches | `fha` | `org.github.krkr2.fha` | `/sdcard/FateHollowAtaraxia/` | Playable (text, voices, menus, saves, galleries); mini-games not tried |
| Mahoyo (2012 PC edition) | `mahoyo` | `org.github.krkr2.mahoyo` | `/sdcard/Mahoyo/` | **Abandoned**: boots to chapter 1 on an emulator, not maintained |

Tested on a foldable Android phone (Android 17, arm64, 2448×1848 inner
display), and partly on Android emulators: how each change was checked is in
[engine changes](docs/port/engine-changes.md) and
[Android notes](docs/port/android.md#testing). The `fsn` and `fha` flavors
each show a launcher icon built on their game's title logo; `mahoyo` shows
the `fsn` one.

## What you need to provide

Your own, legally obtained copy of each game, copied to the phone.

**Android:** the app first looks for `game/data.xp3` in its own folder
(`Android/data/<package>/files/game/`, no permission needed), then for
`data.xp3` in the folder of the table above. In the second case it asks for
all-files access on first launch (grant it in the system settings) and then
restarts. After an `adb push` into `Android/data/…`, make the files readable
by the app (`chmod -R a+rwX`).

**Fate/stay night** — in `/sdcard/FateStayNight/`, all flat next to
`data.xp3`:

- the archives of the original PC game: `data.xp3`, `etc.xp3`, `video.xp3`,
  and `voice.xp3`, `sound.xp3`, `bgm.xp3` (if yours come as one archive per
  route, [`xp3merge.py`](tools/port/common/xp3merge.py) joins them);
- the archives of the Ultimate Edition patch (tested with v1.1.5 and English
  v3.5.2: `patch.xp3`, `patch_hd.xp3`, `patch_lang_english.xp3`,
  `patch_op.xp3`, `patch_vita_ost.xp3`, plus any optional patch archive you
  use), and the `config.ksc` used in the tests (see
  [its origin](docs/port/games/fate-stay-night.md#about-configksc)).

Only unencrypted archives have been tried; the tools cannot read encrypted
ones, and how the engine behaves with them has not been checked. In HD mode
the base game's image archives are not needed. Saves go to `savedata/` in the
same folder.

**Fate/hollow ataraxia** — in `/sdcard/FateHollowAtaraxia/`: every archive of
your PC copy of the game and of the community patches you applied to it
(English, PS Vita voices…), the `config.ksc` and `xp3filter.tjs` that those
community patches provide for Kirikiroid2 (in an `Android/` folder), and the
gallery fix you build yourself (the folder tested also held a `settings.tjs`
whose origin and use were not established):

```bash
python3 tools/port/fha/fha_make_fix_patch.py <game folder> patch_zz_android_fix.xp3
# then copy patch_zz_android_fix.xp3 next to data.xp3
```

The script reads one script from your `patch3.xp3`, changes one declaration
and writes it back encrypted like your other archives; your archives are not
modified. Saves go to `fateha_savedata_krkrz/`.

Details per game (data layout, saves, unlocking everything, known issues):
[`docs/port/games/`](docs/port/README.md#games).

## Building (Android)

Building was only done on macOS (Apple silicon); Linux and Windows were not
tried. You need: git, JDK 17, the Android SDK with NDK `28.0.13004108` and
CMake exactly `3.31.1`, ninja, bison 3.8 or later (macOS's own `bison` is
2.3, too old), yasm, python3, a host C/C++ compiler (vcpkg also builds a few
tools for the computer itself; on macOS, Xcode or its Command Line Tools) and
[vcpkg](https://learn.microsoft.com/vcpkg/) at commit
`7cc5ff8668babd02224d51af40d32f5e0b07868c`. The exact steps, including the
`sdkmanager` packages, are in
[`docs/port/android.md`](docs/port/android.md#building); in short:

```bash
git clone <this repository> && cd <its folder>
# JDK 17, bison >= 3.8, CMake 3.31.1 and vcpkg on PATH; for example on macOS
# with Homebrew (set VCPKG_ROOT first if vcpkg is not in ~/vcpkg):
source tools/port/android/android-env.sh

./platforms/android/gradlew -p ./platforms/android --console=plain \
  -Pkrkr2.androidAbis=arm64-v8a assembleFsnDebug assembleFhaDebug
adb install -r platforms/android/out/android/app/outputs/apk/fsn/debug/krkr2-fsn-1.5.0-arm64-v8a.apk
```

More in [`docs/port/android.md`](docs/port/android.md).

## What this fork changes in the engine

Twenty engine commits on top of upstream `c8d0e38`, one chapter each in
[`docs/port/engine-changes.md`](docs/port/engine-changes.md). The fork's
other commits remove upstream files (the test samples taken from a
commercial game, and the CI workflows, which this fork does not maintain) and
add the tools, this README, the documentation and the launcher icons.

- **Ultimate Edition start-up**: local files streamed instead of loaded whole
  into memory (a 1.7 GB archive got the app killed), `kirikiriz` flag,
  `Window.maximized`, `System.getMonitorInfo` and `System.getCursorPos`.
- **One app per game**: direct start when `data.xp3` is found, file access
  asked only when needed, Gradle flavors `fsn`, `fha` and `mahoyo`.
- **`vomMFEVR` video**: asynchronous statuses as with Media Foundation and a
  `VideoOverlay.window` property (the game waited forever on a blank screen
  at the end of the prologue); no more green band under videos.
- **Heat and speed**: 30 fps by default, optimised native code in the debug
  variant, 60 Hz display refresh requested.
- **Touch, keyboard and menus**: no "ghost" hover or tooltip left after a
  touch, engine menu readable in landscape, physical keyboard keys forwarded.
- **Fonts**: names with spaces found again, right face index in `.ttc`
  collections, fonts added by `System.addFont` found, ascender capped at
  0.88 em.
- **Encodings**: Shift-JIS and GBK scripts read with built-in tables
  (Android's iconv only knows Unicode).
- **`layerExImage` plugin**: `Layer.light`, `Layer.colorize`, `Layer.noise`.
- **ATRAC9** (hollow ataraxia voices): `.at9` decoder built on LibAtrac9.
- **Hang on quit**: the audio thread is stopped before it is waited for.
- **Build**: vcpkg `boost-locale` port fixed for CMake 4.5.

## Tools

[`tools/port/`](tools/port/README.md), Python 3 and zsh, no game files and
no keys: XP3 archives (inspect, extract, merge), a fully unlocked progress
file for each game built from your own saves and scripts, the hollow ataraxia
gallery fix, an offline reader for its encrypted archives that takes its keys
from your own `xp3filter.tjs`, and (in `android/`) emulator and phone test
helpers. Encrypted archives of the original Fate/stay night edition are not
supported.

## Known limitations

- The games' own effect DLLs do not exist on Android; the Ultimate Edition
  patch replaces them with script stubs (effects such as `FireSpark`,
  `Smudge`, `Noise`, `Haze`), so those effects are not drawn.
- A few Windows plugins are not loaded (`extrans.dll`, `minizip.dll`,
  `menu.dll`, `layerExSave`…); this does not block the games.
- Fate/stay night: 49 voice references in the scenario resolve to no file in
  the archives (cause unknown); the flowchart has not been checked with fully unlocked progress.
- Fate/hollow ataraxia: mini-games and music test not opened; reading speed
  with the script-side decryption filter not measured.
- Only the `arm64-v8a` ABI has been tested.

## Requests and feedback

This is a hobby project, done in spare time, with no promise of support.

- **Something does not work**: open an issue and say which edition of the
  game you have, your phone and Android version, and what you see.
- **Another platform** (iOS, or a desktop build): open an issue. The engine
  is cross-platform, and other targets can be looked at if there is
  interest.
- **Another visual novel** you would like to play on a phone: requests are
  welcome as issues too. Whether it is feasible depends on the game's
  engine.
- **Rights holders**: to have something removed from this repository (for
  example the launcher icons), open an issue saying what and why; it will be
  handled promptly.

Please do not post game files, download links or keys in issues. This
project provides no APK and no game file, and will not send any on request.

## Credits and licences

- Kirikiri / Kirikiri Z engine: W.Dee and contributors; krkr2:
  [2468785842](https://github.com/2468785842/krkr2) and contributors; parts
  come from Kirikiroid2. This repository keeps upstream's
  [`LICENSE`](LICENSE) file unchanged (the Kirikiri licence followed by the
  licences of bundled libraries; upstream's README says "MIT", but
  the file itself holds those texts); some upstream files carry their own
  licence header whose text is not in `LICENSE`: the video player code
  derived from XBMC/Kodi (GPL v2 or later) and the font
  `assets/NotoSansCJK-Regular.ttc` (SIL Open Font License).
- This fork's changes follow the licence of the file they modify: the
  Kirikiri licence (top of [`LICENSE`](LICENSE)) for the engine; GPL v2 or
  later for the video player file derived from XBMC/Kodi that commit
  `b2b649f` changes (`cpp/core/movie/ffmpeg/VideoCodecFFmpeg.cpp`); for the
  vcpkg overlay port, the licences of the files it copies and patches (vcpkg's
  port files, MIT; Boost.Locale's `CMakeLists.txt`, Boost Software License).
  New files (the tools, the documentation, the `layerExImage` plugin, the
  ATRAC9 decoder glue, the flavors' string resources) are under the Kirikiri
  licence. LibAtrac9 keeps its own licence (below), and the launcher icons
  are TYPE-MOON's artwork (below).
- [LibAtrac9](https://github.com/Thealexbarney/LibAtrac9) (Alex Barney, MIT),
  vendored unmodified (commit `efca2e3`) in `cpp/core/sound/libatrac9/` with
  its licence.
- vcpkg port `vcpkg/ports/boost-locale/`: registry port 1.91.0 plus a small
  patch for CMake 4.5.
- The `layerExImage` plugin was written for this fork from its public
  interface.
- Fate/stay night and Fate/hollow ataraxia are works of TYPE-MOON. Fate/stay
  night, Fate/hollow ataraxia and their logos are trademarks of their
  owners; they are named here only to identify the games this port runs.
  The Ultimate Edition patch, the English patches and the hollow ataraxia
  community patches are the work of their fan authors; this project only
  makes the engine run them on Android.
- *Fate/stay night [Réalta Nua]* is the all-ages version of the game. The
  Ultimate Edition patch has an optional archive (`patch_h.xp3`) that brings
  back the adult scenes of the original 2004 release; this repository
  contains no such content.
- This is a personal hobby project. Its author chose what to port, provided
  the games, took the decisions recorded in
  [`docs/port/decisions.md`](docs/port/decisions.md) and checked the results
  on the phone; an AI assistant did much of the investigation and wrote most
  of the engine changes, the tools and the documentation, under the author's
  direction.

## Upstream documentation

This repository is a fork and keeps upstream's files. For the engine itself
(other platforms, build tools, code formatting, plugins), see the README of
[krkr2](https://github.com/2468785842/krkr2) and the documentation index kept
in this tree, [`docs/README.md`](docs/README.md), most of which is written
in Chinese (its first link points to upstream's Chinese README, which is not
kept here). Upstream's two READMEs are not kept here: they carry build
status badges for upstream's own continuous integration, and this fork runs
none.
