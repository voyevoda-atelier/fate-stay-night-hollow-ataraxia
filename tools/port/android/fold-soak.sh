#!/bin/zsh
# Runs through the Fate/stay night prologue by repeated taps. usage: fold-soak.sh [log-name] [max temperature in tenths of °C]
# Stops before the end of day 3, at the first fatal error, if the battery gets too hot, or after 50 min.
# WARNING: bursts of taps (40 per round); keep it for an emulator or a short, watched test
# on a real phone (it heats the phone up and makes it unusable meanwhile).
# Device: the only one adb sees, or ANDROID_SERIAL=<serial> (DEV=<serial> also accepted).
# TAP_X/TAP_Y: tap point in screen pixels (default 986 560); OUT: log folder (default ./logs/runs).
# The progress checks grep the engine log for the script's page-label trace lines and the prologue scenario names.
HERE=${0:A:h}; [ -f $HERE/android-env.sh ] && source $HERE/android-env.sh
[ -n "$DEV" ] && export ANDROID_SERIAL=$DEV
pkg=${PKG:-org.github.krkr2.fsn}; tx=${TAP_X:-986}; ty=${TAP_Y:-560}
out=${OUT:-$PWD/logs/runs}; mkdir -p $out; log=$out/${1:-soak}.log; tmax=${2:-400}; : > $log
start=$(date +%s); adb logcat -c
while true; do
  adb shell "i=0; while [ \$i -lt 40 ]; do input tap $tx $ty; i=\$((i+1)); done"
  adb logcat -d >> $log; adb logcat -c
  last=$(grep -E "\.ks : ラベル/ページ" $log | grep -v "plugin" | tail -1 | sed -E 's/.*KrKr2Engine: //')
  pid=$(adb shell pidof $pkg | tr -d '\r')
  temp=$(adb shell dumpsys battery | grep -m1 -E "^ *temperature:" | tr -dc '0-9')
  el=$(( $(date +%s) - start ))
  if [ -z "$pid" ]; then echo "STOP: process gone after ${el}s | $last"; break; fi
  if grep -q "Fatal signal" $log; then echo "STOP: fatal signal after ${el}s | $last"; break; fi
  if [ "${temp:-0}" -ge "$tmax" ]; then echo "STOP: battery at $temp (tenths of °C) after ${el}s | $last"; break; fi
  if [[ -n "$last" && "$last" != *プロローグ* ]]; then echo "STOP: left the prologue after ${el}s | $last"; break; fi
  if [[ "$last" == *プロローグ3日目* ]]; then
    n=$(echo "$last" | sed -E 's/.*\*page([0-9]+).*/\1/')
    if [ "$n" -ge 256 ] 2>/dev/null; then echo "STOP: end of the prologue is near after ${el}s | $last"; break; fi
  fi
  if [ $el -gt 3000 ]; then echo "STOP: maximum duration | $last"; break; fi
done
echo "final temperature: $temp | pages seen: $(grep -cE '\.ks : ラベル/ページ' $log)"
echo "engine errors:"; grep -E "KrKr2" $log | grep -iE "exception|見つかりません|Could not find|Cannot open|not found|failed" | cut -c32-220 | awk '!s[$0]++' | head -20
