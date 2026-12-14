# Android

Everything specific to Android: building the APKs, where the app looks for
the game, permissions, and how the port was tested.

## Building

Building was only done on macOS (Apple silicon), most recently from a fresh
clone of this repository; Linux and Windows were not tried. The steps below
are what that build used.

1. **Get the sources**: clone this repository with git (there are no
   submodules) and work from its root folder.
2. **Tools**:
   - JDK 17, which Gradle must run with (`JAVA_HOME` pointing to it; another
     default Java on the computer is not enough);
   - bison 3.8 or later on `PATH` before any older one (macOS's own
     `/usr/bin/bison` is 2.3);
   - ninja, yasm, python3, git;
   - a host C/C++ compiler: vcpkg also builds a few tools for the computer
     itself (on macOS it used Xcode's compiler; the Command Line Tools
     should do as well, not tried).
3. **Android SDK** (command-line tools are enough), with these packages:

   ```bash
   sdkmanager "platforms;android-34" "ndk;28.0.13004108" "cmake;3.31.1" \
       "build-tools;34.0.0" "platform-tools"
   ```

   The app compiles against API 34; `app/build.gradle` asks for exactly
   CMake 3.31.1 and NDK 28.0.13004108. Put the SDK's
   `cmake/3.31.1/bin` and `platform-tools` on `PATH`.
4. **vcpkg** at the commit this port was built with:

   ```bash
   git clone https://github.com/microsoft/vcpkg.git
   git -C vcpkg checkout 7cc5ff8668babd02224d51af40d32f5e0b07868c
   ./vcpkg/bootstrap-vcpkg.sh
   ```

   Then set `VCPKG_ROOT` to that folder and put it on `PATH`.
5. **Environment**: the variables the build reads are `JAVA_HOME`,
   `ANDROID_HOME` (and `ANDROID_SDK_ROOT`), `ANDROID_NDK` (and
   `ANDROID_NDK_HOME`) and `VCPKG_ROOT`. On macOS with Homebrew,
   `tools/port/android/android-env.sh` sets all of them and `PATH`: set
   `VCPKG_ROOT` (and any path that differs on your machine) first, then
   `source tools/port/android/android-env.sh` from the repository root.
   Elsewhere, use it as an example.
6. **Build**:

   ```bash
   ./platforms/android/gradlew -p ./platforms/android --console=plain \
     -Pkrkr2.androidAbis=arm64-v8a assembleFsnDebug assembleFhaDebug
   ```

   On its first run the Gradle wrapper downloads Gradle 8.10 and the Android
   build dependencies (they were already cached on the machine used).

- APKs: `platforms/android/out/android/app/outputs/apk/<fsn|fha>/debug/krkr2-<fsn|fha>-1.5.0-arm64-v8a.apk`;
  install with `adb install -r <apk>`.
- On the first build vcpkg builds about a hundred libraries (107 packages in
  the last build) and takes long; it keeps them in its binary cache
  (`~/.cache/vcpkg/archives`, 1.4 GB here), and with that cache filled a
  build from a fresh clone took about a minute (vcpkg restored the packages
  in a few seconds, then the engine's 400 build steps ran).
- Disk space: the native build folder (`out/android/cmake-build` at the
  repository root) took 2.8 GB, the clone with its build outputs 4.2 GB.
- Always check Gradle's exit code; piping its output into another command can
  hide a failure.
- An update of CMake (for instance by a package manager in the background)
  can invalidate the vcpkg build cache and trigger a full rebuild.
- Keep using the same signing key (for debug builds, `~/.android/debug.keystore`):
  an APK signed with another key cannot update the installed app, and
  uninstalling it deletes the app's private data.
- The debug variant compiles the native code with optimisation
  (`RelWithDebInfo`); see [engine changes](engine-changes.md#optimised-native-code-in-the-debug-variant).
- The release build type expects `sign.properties` and `sign.keystore` in
  `platforms/android/app/` (upstream's configuration). It was not used for
  this port.
- Only `arm64-v8a` was built and tested. The app compiles against API 34
  and needs Android 10 or later (`minSdk` 29, from upstream's
  `gradle.properties`); only Android 17 (and Android 14 on an emulator) was
  tried.

## Flavors

| Flavor | Gradle task | Application id | App name | Data folder |
|---|---|---|---|---|
| `fsn` | `assembleFsnDebug` | `org.github.krkr2.fsn` | Fate/stay night | `FateStayNight/` |
| `fha` | `assembleFhaDebug` | `org.github.krkr2.fha` | Fate/hollow ataraxia | `FateHollowAtaraxia/` |
| `mahoyo` | `assembleMahoyoDebug` | `org.github.krkr2.mahoyo` | Mahoyo (abandoned) | `Mahoyo/` |

Flavor resources live in `platforms/android/app/res-fha/` (names, permission
text and the Fate/hollow ataraxia launcher icon) and `res-mahoyo/` (names and
permission text); everything else, including the Fate/stay night launcher
icon that `mahoyo` also shows, comes from `res/`.

## Where the app looks for the game

1. `game/data.xp3` in the app's own external files folder,
   `Android/data/<application id>/files/game/`. No permission is needed.
   Files copied there with `adb push` must be made readable by the app
   (`chmod -R a+rwX`); on the emulator they were otherwise owned by the shell
   user and unreadable.
2. `data.xp3` in the flavor's folder on shared storage, for example
   `/sdcard/FateStayNight/`. The app then asks for access to all files on
   first launch: grant it on the system screen that opens; the app restarts
   by itself and starts the game.
3. Otherwise the engine's file browser opens, as in stock krkr2.

Engine settings can be changed without rebuilding with a
`Kirikiroid2Preference.xml` next to `data.xp3`; examples in
`tools/port/common/settings/`.

## Testing

- The test phone is a foldable (Android 17, arm64). The first
  changes were tried on an Android 14 emulator, the next twelve directly on
  the phone; an emulator set up like the phone (2448×1848, 420 dpi,
  Android 17, arm64) was created later (13 or 14 November 2026) and used for
  the later work, hollow ataraxia among it. Each engine change says
  where it was checked.
- There is no continuous integration: upstream's GitHub workflows were
  removed from this fork.
- On a foldable, `screencap` needs the id of the active display
  (`screencap -d <id>`): `tools/port/android/fold-shot.sh` finds it.
- `tools/port/android/run-test.sh` installs an APK on the emulator, grants
  the all-files permission with `appops` and collects a screenshot and the
  log. Do not grant permissions that way on a real phone.
- Tap loops through `adb shell input tap` cost about one CPU core on the
  phone and heat it up; the games' own auto-read and skip are better for long
  runs, and `fold-thermal.sh` logs temperatures without touching the screen.
- Make an in-game save and copy the save folder before any long or risky
  test.
