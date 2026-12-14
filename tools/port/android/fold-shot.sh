#!/bin/zsh
# usage: fold-shot.sh <label> [x y] [wait] — optionally taps at (x,y), waits, then captures the ACTIVE display
# of a foldable phone (on a foldable, `screencap` without -d does not always capture the screen that is on).
# Device: the only one adb sees, or ANDROID_SERIAL=<serial> (DEV=<serial> also accepted).
# OUT: screenshot folder (default ./logs/runs); PKG: app whose pid is shown (default org.github.krkr2.fsn).
HERE=${0:A:h}; [ -f $HERE/android-env.sh ] && source $HERE/android-env.sh
[ -n "$DEV" ] && export ANDROID_SERIAL=$DEV
out=${OUT:-$PWD/logs/runs}; mkdir -p $out; tag=$1
if [ -n "$2" ]; then adb shell input tap $2 $3; fi
adb shell sleep ${4:-2}
id=$(adb shell dumpsys input | grep -E "Viewport INTERNAL" | grep "isActive=\[1\]" | head -1 | sed -E 's/.*uniqueId=local:([0-9]+).*/\1/')
adb exec-out screencap -d $id -p > $out/$tag-raw.png
sips -Z 1400 $out/$tag-raw.png --out $out/$tag.png >/dev/null 2>&1
echo "$out/$tag.png display=$id $(sips -g pixelWidth -g pixelHeight $out/$tag-raw.png | awk '/pixel/{printf "%s ", $2}') pid=$(adb shell pidof ${PKG:-org.github.krkr2.fsn} | tr -d '\r')"
