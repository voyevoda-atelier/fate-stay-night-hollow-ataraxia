#!/bin/zsh
# usage: fold-tap.sh <gx> <gy> — taps at a position given in game coordinates (800x600),
# converted for the active display (letterbox bars included).
# Device: the only one adb sees, or ANDROID_SERIAL=<serial> (DEV=<serial> also accepted).
HERE=${0:A:h}; [ -f $HERE/android-env.sh ] && source $HERE/android-env.sh
[ -n "$DEV" ] && export ANDROID_SERIAL=$DEV
frame=$(adb shell dumpsys input | grep -E "Viewport INTERNAL" | grep "isActive=\[1\]" | head -1 | sed -E 's/.*logicalFrame=\[0, 0, ([0-9]+), ([0-9]+)\].*/\1 \2/')
w=${frame% *}; h=${frame#* }
read x y <<< $(python3 -I -c "
import sys
w, h, gx, gy = map(float, sys.argv[1:5])
s = min(w / 800, h / 600)
print(int((w - 800 * s) / 2 + gx * s), int((h - 600 * s) / 2 + gy * s))" $w $h $1 $2)
adb shell input tap $x $y
