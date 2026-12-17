# Engine changes

Twenty engine commits on top of upstream krkr2 `c8d0e38` (2026-11-07), in the order
they were made. Each chapter gives the symptom, the cause that was found, the
fix, the files it touches, the commit in this repository and how it was
checked. "The phone" is a foldable Android phone (Android 17, arm64). The
first two changes were checked on an Android 14 emulator (12 and 13 November
2026); the next twelve directly on the phone; an emulator set up like the
phone (2448×1848, 420 dpi, Android 17) only existed from the end of 13
November or 14 November. Each **Checked** line names where its change was
verified. Measurements are single runs on the phone, not benchmarks.

Most of these changes are not specific to the two games: they fix the engine
for any Kirikiri game on Android.

## Contents

1. [Run the Ultimate Edition patch at all](#run-the-ultimate-edition-patch-at-all)
2. [A dedicated app that starts the game directly](#a-dedicated-app-that-starts-the-game-directly)
3. [vomMFEVR video playback](#vommfevr-video-playback)
4. [Frame rate: 30, then 60 by default](#frame-rate-30-then-60-by-default)
5. [Optimised native code in the debug variant](#optimised-native-code-in-the-debug-variant)
6. [No green band under videos](#no-green-band-under-videos)
7. [No hover left behind after a touch](#no-hover-left-behind-after-a-touch)
8. [A readable engine menu in landscape](#a-readable-engine-menu-in-landscape)
9. [Physical keyboard keys](#physical-keyboard-keys)
10. [Fonts with tall ascenders](#fonts-with-tall-ascenders)
11. [60 Hz display refresh](#60-hz-display-refresh)
12. [Font names with spaces](#font-names-with-spaces)
13. [Font face index and late-registered fonts](#font-face-index-and-late-registered-fonts)
14. [Engine menu rows at full width](#engine-menu-rows-at-full-width)
15. [boost-locale with CMake 4.5](#boost-locale-with-cmake-45)
16. [Shift-JIS and GBK without iconv](#shift-jis-and-gbk-without-iconv)
17. [The layerExImage plugin](#the-layereximage-plugin)
18. [ATRAC9 voices](#atrac9-voices)
19. [One app per game](#one-app-per-game)
20. [Stop the audio thread before waiting for it](#stop-the-audio-thread-before-waiting-for-it)

---

## Run the Ultimate Edition patch at all

Commit `98dcf9c`.

- **Symptoms**: with the patch's HD archive present (1.7 GB) the process
  grew past 2 GB and was killed by Android's low-memory killer; without the
  `kirikiriz` flag the patch's main window script hit undeclared members; the
  patch read `Window.maximized`, `System.getMonitorInfo` and
  `System.getCursorPos`, which were missing or returned nothing.
- **Causes**: reads of ordinary local files went first through the reader
  for packaged resources, which loads the whole file into memory and copies
  it again. The `kirikiriz` preprocessor value was commented out in the
  engine, and the patch turns on its HD mode only under it. The other members
  belong to Kirikiri Z and had not been implemented.
- **Fix**: stream regular local files from disk; set `kirikiriz`; add a
  `maximized` property to `Window` (reads 0, writes ignored); make
  `getMonitorInfo` and `getCursorPos` return dictionaries describing the
  single display.
- **Files**: `cpp/core/environ/MobileFileBackend.cpp`,
  `cpp/core/base/ScriptMgnIntf.cpp`, `cpp/core/visual/WindowIntf.cpp`,
  `cpp/plugins/windowEx.cpp`.
- **Checked**: on the Android 14 emulator the patch then boots into the prologue in HD
  with English text at about 400 MB of memory.

## A dedicated app that starts the game directly

Commit `e0b228d`.

- **Symptom**: the stock app opens a file browser; the game had to be picked
  by hand at every launch.
- **Fix**: at start-up, look for `data.xp3` first in the app's own external
  files folder (`game/`), then in a fixed folder on shared storage; start it
  directly when found, otherwise fall back to the file browser. Ask for the
  all-files permission only when the game is not in the app's own folder, and
  restart the app once it is granted. Rename the app and change its
  application id so it installs next to stock krkr2.
- **Files**: `cpp/core/environ/cocos2d/AppDelegate.cpp`,
  `platforms/android/app/java/org/github/krkr2/MainActivity.kt`,
  `platforms/android/app/build.gradle`, `platforms/android/app/res/values*/strings.xml`.
- **Checked**: both locations on the Android 14 emulator; the permission
  dialog and the restart on the phone.

## vomMFEVR video playback

Commit `5bd368e`.

- **Symptom**: at the end of the Fate/stay night prologue the game waited
  forever on a blank screen.
- **Cause**: Kirikiri Z scripts such as the Ultimate Edition patch play
  `.mp4` files in `vomMFEVR` mode and wait for the asynchronous "ready" and
  "play" statuses that Media Foundation reports on Windows. The engine's
  FFmpeg player opens synchronously and never posted them, and Play, Stop and
  Pause skipped the status update in that mode. The patch's movie script also
  reads a `window` property of the video overlay to size the video.
- **Fix**: report "ready" asynchronously after opening, and play, stop and
  pause asynchronously, in `vomMFEVR` mode; expose the owner window as a
  read-only `VideoOverlay.window`.
- **Files**: `cpp/core/visual/VideoOvlIntf.cpp`, `cpp/core/visual/VideoOvlIntf.h`,
  `cpp/core/visual/impl/VideoOvlImpl.cpp`.
- **Checked**: on the phone the opening movie plays to the end and the game
  returns to the title screen.

## Frame rate: 30, then 60 by default

Commits `2482af5` (30), `5ca6904` (back to 60).

- **Symptom**: the phone got warm while the game sat idle.
- **Cause**: the software renderer redraws continuously; at the default
  60 fps a visual novel kept about 37 % of a core busy while idle.
- **Fix**: default frame-rate limit lowered to 30 fps. The `fps_limit`
  preference still overrides it.
- **Files**: `cpp/core/environ/ConfigManager/PreferenceDefaults.inc`,
  `cpp/core/environ/cocos2d/AppDelegate.cpp`, `cpp/core/environ/cocos2d/MainScene.cpp`.
- **Checked**: on the phone, idle load in game went from about 37 % to about
  17 % of a core and surfaceflinger from 12 % to 4 %.
- **Back to 60**: while playing another game on this engine, the limit of 30
  turned out to look uneven. Below 60, cocos2d-x keeps the pace with
  `Thread.sleep` (`Cocos2dxRenderer.java`), which does not follow the
  display: 28.6 to 29.5 pictures per second measured on an emulator, each
  shown for two refreshes, sometimes three or one. At 60 the sleep is
  skipped and the display sets the pace, at the cost of the higher load
  above.

## Optimised native code in the debug variant

Commit `8637280`.

- **Symptom**: slow start (32–36 s to the title screen) and high idle load.
- **Cause**: the debug variant built the engine with
  `CMAKE_BUILD_TYPE=Debug`, i.e. without optimisation: the TJS interpreter,
  the software renderer and the video decoder all ran unoptimised.
- **Fix**: the debug build type passes `RelWithDebInfo` to CMake, keeping the
  debug signature and the debuggable flag.
- **Files**: `platforms/android/app/build.gradle`.
- **Checked**: on the phone with Fate/stay night, start-up to the title
  32–36 s → 21 s, idle load at the title 13 % → 4.6 % of a core, APK
  86 → 58 MB.

## No green band under videos

Commit `b2b649f`.

- **Symptom**: a thin green line at the bottom of videos.
- **Cause**: the decoder wrapper overwrote the frame size with the codec's
  coded size. Current FFmpeg already reports the cropped display size in the
  frame, so a 1080-line H.264 video was shown as 1088 lines, the extra 8 being
  macroblock padding.
- **Fix**: use the coded size only when the frame has no size.
- **Files**: `cpp/core/movie/ffmpeg/VideoCodecFFmpeg.cpp`.
- **Checked**: on the phone.

## No hover left behind after a touch

Commit `32aa11c`.

- **Symptom**: button tooltips stayed on screen after a tap.
- **Cause**: a finger leaves no cursor behind, but the layer under the last
  tap stayed "hovered", so scripts kept its hint visible.
- **Fix**: in direct touch mode, post mouse-out and mouse-leave after a touch
  is released, and report the cursor as outside the window 300 ms after the
  last contact, so hint timers and hover checks that poll the position find
  nothing. A real mouse and the virtual mouse mode are unaffected.
- **Files**: `cpp/core/environ/impl/TVPWindow.cpp`, `cpp/core/environ/impl/TVPWindow.h`.
- **Checked**: on the phone.

## A readable engine menu in landscape

Commit `32527fc`.

- **Symptom**: the engine's own in-game menu showed raw Windows accelerator
  markers (`&File`) and huge rows, four entries per screen in landscape.
- **Cause**: captions were shown verbatim; row height and font size were
  derived from the row width.
- **Fix**: strip the markers; in landscape, lay rows out at half the screen's
  short side.
- **Files**: `cpp/core/environ/ui/InGameMenuForm.cpp`.
- **Checked**: on the phone. Refined by [engine menu rows at full width](#engine-menu-rows-at-full-width).

## Physical keyboard keys

Commit `ea4bead`.

- **Symptom**: with a keyboard attached, only Back, Menu, the D-pad, Enter and
  Play/Pause reached the game.
- **Fix**: also forward Ctrl, Shift, Space, Escape, Tab, Page Up and Page
  Down, which visual novels use for skipping and paging.
- **Files**: `platforms/android/app/java/org/tvp/kirikiri2/KR2Activity.java`,
  `platforms/android/cpp/krkr2_android.cpp`.
- **Checked**: on the phone, holding Ctrl skips read text at about 6.7 pages
  per second.

## Fonts with tall ascenders

Commit `ae35fab`.

- **Symptom**: text in fixed-height fields (save screens) was clipped at the
  bottom.
- **Cause**: those fields were drawn with the fallback font (Noto Sans CJK,
  ascender 1.16 em), which puts the baseline far below where layouts designed
  for fonts like MS Gothic (0.86 em) expect it. Why the fallback font was used
  at all was found later: see [font names with spaces](#font-names-with-spaces).
- **Fix**: cap the ascender used for the baseline, underline and strike-out
  at 0.88 em.
- **Files**: `cpp/core/visual/FreeType.cpp`, `cpp/core/visual/FreeType.h`.
- **Checked**: on the phone.

## 60 Hz display refresh

Commit `aebbcab`.

- **Symptom**: none observed on its own; a preventive change made in the
  series that lowered heat and load.
- **Cause**: the engine then drew 30 frames per second; a 120 Hz panel would
  refresh four times per frame. At 60 frames per second this setting also
  gives one refresh per picture.
- **Fix**: the game window asks for a 60 Hz refresh rate.
- **Files**: `platforms/android/app/java/org/github/krkr2/MainActivity.kt`.
- **Checked**: on the phone, with the other changes of the same series; no
  separate measurement of this change.

## Font names with spaces

Commit `8938a66`.

- **Symptom**: every font whose name contains a space (for example
  "MS UI Gothic") was reported missing and replaced by the default font.
- **Cause**: `ttstr_find_first_not_of` and `ttstr_find_last_not_of` tested
  the inverse condition, and the reverse scan started on the terminator.
  Their only users are the `Trim()` calls in `FontSystem::GetBeingFont`, so
  trimming "MS UI Gothic" gave " UI ".
- **Fix**: correct both scans.
- **Files**: `cpp/core/utils/StringUtil.h`.
- **Checked**: on the phone, save-screen fields and yes/no dialogs are drawn
  with the font the game asks for; the in-game text font is unchanged. Found
  with temporary log traces in `FontSystem::GetBeingFont`, removed afterwards.

## Font face index and late-registered fonts

Commit `309e83c`.

- **Symptom**: none seen on screen; both defects were found in the code
  while tracing the previous chapter's bug.
- **Cause**: two more defects found while tracing the previous one. Faces
  registered under their localised family name stored the name-record index
  instead of the face index, so faces of a collection such as a `.ttc` file
  could not be opened under those names. And the list of existing fonts was
  built only once, so fonts registered later through `System.addFont` were
  never found.
- **Fix**: store the face index; report fonts to the font system as they are
  registered.
- **Files**: `cpp/core/visual/FontImpl.cpp`, `cpp/core/visual/FontSystem.h`.
- **Checked**: on the phone, together with the previous chapter.

## Engine menu rows at full width

Commit `1c6fc9a`.

- **Symptom**: after the landscape change, right-aligned checkboxes sat in
  the middle of long labels.
- **Fix**: keep rows at the full list width and cap only the reference width
  their content is sized from (`LayoutCtx::refWidthCap`, off by default, set
  only while the in-game menu builds its rows).
- **Files**: `cpp/core/environ/ui/InGameMenuForm.cpp`,
  `cpp/core/environ/ui/csd/CsdUILayout.h`.
- **Checked**: on the phone.

## boost-locale with CMake 4.5

Commit `39012d3`.

- **Symptom**: the build failed in the vcpkg dependency `boost-locale` after
  CMake was updated to 4.5.
- **Cause**: CMake 4.5 rejects the port's `source_group(TREE ...)` call
  because the header list contains files outside the tree prefix.
- **Fix**: an overlay port: the registry port 1.91.0 plus one patch that
  filters the list first.
- **Files**: `vcpkg/ports/boost-locale/`.
- **Checked**: the engine builds again.

## Shift-JIS and GBK without iconv

Commit `50835e0`.

- **Symptom**: every Shift-JIS script failed with
  "unsupported charset: cp932" (seen with the 2012 Mahoyo package).
- **Cause**: Android's iconv (bionic) only converts between Unicode encodings
  and ASCII.
- **Fix**: the engine already ships cp932 and GBK tables; use them directly,
  and fall back to a strict Shift-JIS decode when the platform converter does
  not know the detected charset.
- **Files**: `cpp/core/base/TextStream.cpp`.
- **Checked**: on the emulator, the 2012 Mahoyo package boots to the first
  page of its first chapter. Fate/stay night's scripts are UTF-16 and do not
  depend on this change; whether any hollow ataraxia file does was not
  checked.

## The layerExImage plugin

Commit `3dab1af`.

- **Symptom**: scripts written for Kirikiroid2, such as the Mahoyo package's
  compatibility script, link `layereximage.dll` and build their noise and
  contrast effects on it.
- **Fix**: a native plugin with `Layer.light`, `Layer.colorize` and
  `Layer.noise`. They work in place on the layer's main image inside the clip
  rectangle and leave alpha untouched. Written from the plugin's public
  interface.
- **Files**: `cpp/plugins/layerExImage.cpp`, `cpp/plugins/CMakeLists.txt`.
- **Checked**: the plugin loads on the emulator (Mahoyo). Not compared
  pixel by pixel with the Windows plugin; a later comparison with wamsoft's
  published source found that `light` (contrast range and gain) and `noise`
  (independent per channel there) do not follow it exactly. Not corrected.
  Fate/stay night does not link this plugin.

## ATRAC9 voices

Commit `74103c7`.

- **Symptom**: the hollow ataraxia voice patch (about 24,000 PS Vita voices)
  stayed silent; the log said "Unknown wave format".
- **Cause**: the bundled FFmpeg 3.3.9 has no ATRAC9 decoder.
- **Fix**: a wave decoder for the RIFF/WAVE `.at9` container built on
  [LibAtrac9](https://github.com/Thealexbarney/LibAtrac9) (MIT), vendored
  unmodified with its licence.
- **Files**: `cpp/core/sound/Atrac9WaveDecoder.cpp`, `.h`,
  `cpp/core/sound/WaveIntf.cpp`, `cpp/core/sound/CMakeLists.txt`,
  `cpp/core/sound/libatrac9/`.
- **Checked**: on the phone, voices heard and confirmed by ear.

## One app per game

Commit `da5e074`.

- **Symptom**: after the [dedicated app](#a-dedicated-app-that-starts-the-game-directly)
  change, the app could only start Fate/stay night; another game needed an
  app of its own, installable next to it.
- **Fix**: Gradle flavors `fsn`, `fha` and `mahoyo`, each with its own
  application id and label; the native start-up picks the data folder on
  shared storage from the package name (`FateStayNight`, `FateHollowAtaraxia`,
  `Mahoyo`), so one native library serves every flavor. APK names carry the
  flavor.
- **Files**: `cpp/core/environ/cocos2d/AppDelegate.cpp`,
  `platforms/android/app/build.gradle`, `platforms/android/app/res-fha/`,
  `platforms/android/app/res-mahoyo/`.
- **Checked**: both Fate apps installed side by side on the phone.

## Stop the audio thread before waiting for it

Commit `ba767a6`.

- **Symptom**: choosing Quit in either game saved the system variables and
  then froze the app.
- **Cause**: the destructor of `tTVPWaveSoundBufferThread` joined the thread
  and only then set its terminate flag, so the thread never left its loop.
- **Fix**: set the flag first, as the timer, watch and v-sync threads
  already do.
- **Files**: `cpp/core/sound/win32/WaveImpl.cpp`.
- **Checked**: on the phone for both games: the process exits, the home
  screen comes back, progress is saved. Found with temporary log traces on
  each exit routine and their addresses symbolised against the native
  library; traces removed afterwards.

---

Not in this list: the launcher icons drawn from the games' title screens,
which were made during the same work. They are not an engine change; see
[decisions](decisions.md#launcher-icons-use-the-games-title-logos).

Also not engine changes, and so not described here: two commits that remove
upstream files (game samples from the test data, the CI workflows; see
[decisions](decisions.md#files-removed-from-the-upstream-tree)), and the
commits adding the tools, the README and this documentation.
