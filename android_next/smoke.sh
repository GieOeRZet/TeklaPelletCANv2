#!/bin/sh
# Wersja release (po R8) musi wstac na emulatorze i pokazac dom; obrazy do android_next/emu
set -e
D=android_next/emu; mkdir -p $D; P=pl.tekla.nowa
adb install -r "$1"; adb logcat -c
adb shell am start -W -n $P/.MainActivity; sleep 8; adb exec-out screencap -p > $D/dom.png
for t in Plan Kocio Wi; do
  adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1 || true; adb shell cat /sdcard/u.xml > $D/u.xml || true
  XY=$(python3 -c "
import re;s=open('$D/u.xml',encoding='utf8').read()
m=[x for x in re.finditer(r'text=\"$t[^\"]*\"[^>]*bounds=\"\[(\d+),(\d+)\]\[(\d+),(\d+)\]\"',s)]
a=list(map(int,m[-1].groups())) if m else [0,0,0,0];print((a[0]+a[2])//2,(a[1]+a[3])//2)")
  adb shell input tap $XY; sleep 3; adb exec-out screencap -p > $D/$t.png
done
adb logcat -d > $D/log.txt; ! grep -A25 "FATAL EXCEPTION" $D/log.txt
adb shell pidof $P
