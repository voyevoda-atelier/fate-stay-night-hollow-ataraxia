# Android build environment for the engine (macOS + Homebrew).
# Source it from the repository root: source tools/port/android/android-env.sh
# Every path can be overridden by setting the variable before sourcing this file.
export JAVA_HOME="${KRKR2_JAVA_HOME:-/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home}"
export ANDROID_HOME="${ANDROID_HOME:-/opt/homebrew/share/android-commandlinetools}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_NDK="${ANDROID_NDK:-$ANDROID_HOME/ndk/28.0.13004108}"
export ANDROID_NDK_HOME="$ANDROID_NDK"
export VCPKG_ROOT="${VCPKG_ROOT:-$HOME/vcpkg}"
export VCPKG_DISABLE_METRICS=1
export PATH="$JAVA_HOME/bin:/opt/homebrew/opt/bison/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmake/3.31.1/bin:$VCPKG_ROOT:$PATH"
# Emulators (AVD): standard location unless set otherwise.
export ANDROID_AVD_HOME="${ANDROID_AVD_HOME:-$HOME/.android/avd}"
