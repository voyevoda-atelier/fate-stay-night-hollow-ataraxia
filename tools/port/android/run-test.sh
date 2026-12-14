#!/bin/zsh
# Installs a flavor's debug APK, restarts the game on the EMULATOR and summarises the result.
# usage: run-test.sh <label> [seconds to wait] [log lines]
# FLAVOR: fsn (default) or fha. The game must be in /sdcard/FateStayNight/ (fsn), /sdcard/FateHollowAtaraxia/ (fha)
# or in the app's own folder (files/game/). OUT: results folder (default ./logs/runs).
# All-files access is granted with `appops`: use this on an emulator only; on a real phone,
# the user grants it in the app.
HERE=${0:A:h}; [ -f $HERE/android-env.sh ] && source $HERE/android-env.sh
[ -n "$DEV" ] && export ANDROID_SERIAL=$DEV
REPO=${HERE:h:h:h}
tag=${1:-run}; wait_s=${2:-28}; flavor=${FLAVOR:-fsn}; pkg=org.github.krkr2.$flavor
out=${OUT:-$PWD/logs/runs}; mkdir -p $out
apk=$REPO/platforms/android/out/android/app/outputs/apk/$flavor/debug/krkr2-$flavor-1.5.0-arm64-v8a.apk
adb install -r "$apk" 2>&1 | tail -1
adb shell appops set $pkg MANAGE_EXTERNAL_STORAGE allow
adb shell am force-stop $pkg; adb logcat -c
adb shell am start -n $pkg/org.github.krkr2.MainActivity >/dev/null
/bin/sleep $wait_s
adb exec-out screencap -p > $out/$tag.png; sips -Z 1600 $out/$tag.png >/dev/null 2>&1
adb logcat -d > $out/$tag.log
p=$(adb shell pidof $pkg | tr -d '\r')
echo "pid: ${p:-absent} rss=$(adb shell "grep VmRSS /proc/$p/status" 2>/dev/null | awk '{print int($2/1024)}') MB  fatal: $(grep -cE 'Fatal signal' $out/$tag.log) lmk: $(grep -c "Kill '$pkg'" $out/$tag.log)"
grep -E "KrKr2(Engine|Core|Plugin)" $out/$tag.log | grep -E "Direct game startup|script exception|Exception:|Scenario loaded|処理を開始|failed to execute|KAG main window|Loading Plugin.*Failed|Startup script ended|An exception occurred|does not exist|Cannot " | grep -vE "config.tjs\(103\)|Not supported media" | cut -c32-240 | awk '!s[$0]++' | tail -${3:-22}
