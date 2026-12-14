#!/bin/zsh
# usage: fold-thermal.sh [minutes] — logs temperatures, game CPU load and pages read once a minute, without sending any input to the phone.
# Device: the only one adb sees, or ANDROID_SERIAL=<serial> (DEV=<serial> also accepted).
# PKG picks the app (default org.github.krkr2.fsn).
# The page counter greps the engine log for the script's page-label trace line.
HERE=${0:A:h}; [ -f $HERE/android-env.sh ] && source $HERE/android-env.sh
[ -n "$DEV" ] && export ANDROID_SERIAL=$DEV
n=${1:-8}; pkg=${PKG:-org.github.krkr2.fsn}
t() { adb shell dumpsys thermalservice 2>/dev/null | grep -E "Temperature\{.*mName=$1," | tail -1 | sed -E 's/.*mValue=([0-9.]+).*/\1/'; }
adb logcat -c
for i in $(seq 0 $n); do
  p=$(adb shell pidof $pkg | tr -d '\r')
  [ -z "$p" ] && { echo "process gone"; break; }
  cpu=$(adb shell "top -b -n 3 -d 4 -p $p -m 1" | grep -E "^ *$p " | tail -2 | awk '{s+=$9} END {printf "%.1f", s/NR}')
  pages=$(adb logcat -d | grep -cE '\.ks : ラベル/ページ')
  echo "min $i | skin $(t SKIN) °C | SoC $(t AP) °C | battery $(t BAT) °C | game ${cpu} % | pages read $pages"
  [ $i -lt $n ] && adb shell sleep 50
done
echo "engine errors: $(adb logcat -d | grep -E 'KrKr2' | grep -ciE 'exception|Could not find|見つかりません|Fatal')"
