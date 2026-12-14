# The engine: Kirikiri and krkr2

## Kirikiri

Both games run on **Kirikiri** (also written KiriKiri, or TVP, *T Visual
Presenter*), an engine created by W.Dee and widely used for Japanese visual
novels. A Kirikiri game is mostly data:

- **TJS2** scripts (`.tjs`), a JavaScript-like language in which the game's
  systems are written (menus, saves, galleries…);
- **KAG** scenario scripts (`.ks`), the text and stage directions, run by the
  KAG system written in TJS;
- **XP3** archives that hold everything, optionally encrypted by a filter
  specific to each game;
- native plugins (Windows DLLs) for effects, video, fonts and so on.

**Kirikiri Z** is the later branch of the engine. Fate/stay night's Ultimate
Edition patch targets it. **Kirikiroid2** brought Kirikiri games to Android;
both games' community releases ship files meant for it.

## krkr2 and this fork

[krkr2](https://github.com/2468785842/krkr2) (by 2468785842 and contributors)
is a modernised, cross-platform continuation of the Kirikiroid2 code base:
Android, Windows, Linux and macOS, built with CMake, vcpkg and (for Android)
Gradle, on top of cocos2d-x. It runs the original game data unchanged.

This repository forks krkr2 at upstream commit `c8d0e38` (2026-11-07). It
adds twenty engine commits, described in
[engine changes](engine-changes.md); its other commits remove upstream files
(game samples in the test data, CI workflows) and add the tools, the launcher
icons, this documentation and the README. Why krkr2 was chosen is in
[decisions](decisions.md#engine-krkr2).

## How the code is organised

Only the parts that this port touched are listed; upstream's own
documentation (in Chinese) is in [`docs/`](../README.md).

| Path | What is there |
|---|---|
| `cpp/core/tjs2/` | The TJS2 script interpreter |
| `cpp/core/base/` | Script manager, text streams (encodings), storage |
| `cpp/core/visual/` | Windows, layers, fonts (FreeType), video overlay |
| `cpp/core/sound/` | Wave decoders and the sound buffer thread; `libatrac9/` added here |
| `cpp/core/movie/` | FFmpeg-based video decoding |
| `cpp/core/environ/` | Platform layer: start-up (`cocos2d/AppDelegate.cpp`), file back-ends, window and input (`impl/`), the engine's own menus (`ui/`), default preferences (`ConfigManager/`) |
| `cpp/core/utils/` | String helpers |
| `cpp/plugins/` | Native re-implementations of Windows plugins (`windowEx`, and `layerExImage` added here) |
| `platforms/android/` | Gradle project: Java/Kotlin activity, JNI glue (`cpp/krkr2_android.cpp`), resources per flavor |
| `vcpkg/ports/` | Overlay ports for dependencies (`boost-locale` added here) |

## What we learned

These notes are for anyone porting another Kirikiri game with krkr2.

- **Declare Kirikiri Z when the scripts expect it.** Scripts written for
  Kirikiri Z test the `kirikiriz` preprocessor value and use members that
  only exist there (`Window.maximized`…). Missing members show up as script
  exceptions at start-up.
- **Read the log above the second start.** After an exception during
  start-up, the engine silently runs `Initialize.tjs` again; the second pass
  ends in a native stack overflow that hides the real error. The cause is in
  the log above the second "OS : Android" line.
- **Watch memory with big archives.** A file read path that loads whole
  files into memory is invisible with small archives and fatal with a
  multi-gigabyte one.
- **Android's iconv knows only Unicode.** Anything in Shift-JIS or GBK needs
  the engine's own tables.
- **Windows plugins are the main gap.** A game's DLLs either have a native
  re-implementation in the engine, or a script stub provided by the game's
  Android support (effects then do nothing), or nothing (the game fails when
  it calls them). Several were not loaded for these games without blocking
  them: `extrans.dll`, `minizip.dll`, `kri18n`, `KAGParser`, `menu.dll`,
  `layerExSave`.
- **Modal windows** (`showModal`) run in a nested event loop. They work, but
  are a natural suspect if a game freezes.
- **Patches are mounted in order.** Many community releases mount every
  `patch_*.xp3` alphabetically, the last one winning: a fixed script can be
  shipped in an archive that sorts last, without touching the game's own
  archives.
- **Engine settings without a rebuild.** A `Kirikiroid2Preference.xml` next to
  `data.xp3` (`<GlobalPreference><Item key=".." value=".."/></GlobalPreference>`)
  overrides preferences such as `fps_limit` or `renderer`.
- **Early diagnostics.** In the Ultimate Edition, a loose `settings.tjs` next
  to `data.xp3` is evaluated early, but as a single expression: wrap code in
  `(function(){ ... })();`.
- **Debugging on the device.** Temporary log traces (`__android_log_print` or
  `TVPAddLog`) found the font and shutdown bugs; for a hang at exit, tracing
  each exit routine and symbolising its address against the native library
  pointed to the culprit. Remove the traces afterwards and check the built
  library no longer contains them.
