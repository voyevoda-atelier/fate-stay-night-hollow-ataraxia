#!/bin/zsh
# usage: fold-cpu.sh <label> — idle CPU load of the game (3 samples of 4 s) and temperatures.
# Device: the only one adb sees, or ANDROID_SERIAL=<serial> (DEV=<serial> also accepted).
# PKG picks the app (default org.github.krkr2.fsn; org.github.krkr2.fha for hollow ataraxia).
HERE=${0:A:h}; [ -f $HERE/android-env.sh ] && source $HERE/android-env.sh
[ -n "$DEV" ] && export ANDROID_SERIAL=$DEV
p=$(adb shell pidof ${PKG:-org.github.krkr2.fsn} | tr -d '\r')
v=$(adb shell "top -b -n 4 -d 4 -p $p -m 1" | grep -E "^ *$p " | tail -3 | awk '{print $9}' | tr '\n' ' ')
sf=$(adb shell "top -b -n 2 -d 4 -m 30" | grep surfaceflinger | tail -1 | awk '{print $9}')
rss=$(adb shell "grep VmRSS /proc/$p/status" | awk '{print int($2/1024)}')
t=$(adb shell dumpsys thermalservice 2>/dev/null | grep -E "Temperature\{.*mName=(AP|SKIN)," | tail -2 | sed -E 's/.*mValue=([0-9.]+).*mName=([A-Z]+).*/\2=\1/' | tr '\n' ' ')
echo "[$1] game: $v% | surfaceflinger: $sf% | memory: ${rss} MB | $t"
