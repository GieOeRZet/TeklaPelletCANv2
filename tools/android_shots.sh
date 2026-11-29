# Modern Glass verification
# PR screenshot verification
# retry after CI pull_request enable
#!/bin/sh
# Zrzuty ekranow aplikacji w emulatorze (CI). Wynik: docs/zrzuty_android/*.png
set -eu
APK=android/app/build/outputs/apk/debug/app-debug.apk

timeout 60 adb wait-for-device
# Screenshot gate must always start from a clean app state so HOME is the built-in DEMO when no real device is paired.
timeout 20 adb shell pm clear pl.tekla.pellet >/dev/null 2>&1 || true
timeout 60 adb install -r "$APK"
# Screenshoty HOME muszą startować z czystym stanem, aby CI nie odziedziczyło sparowanego urządzenia.
timeout 30 adb shell pm clear pl.tekla.pellet >/dev/null
timeout 30 adb install -r "$APK"
mkdir -p docs/zrzuty_android
: > docs/zrzuty_android/crash.log

capture() {
  screen="$1"
  tick=""
  if [ "$#" -ge 2 ]; then tick="$2"; fi
  timeout 20 adb shell am force-stop pl.tekla.pellet
  if [ -n "$tick" ]; then
    timeout 20 adb shell am start -n pl.tekla.pellet/.MainActivity --es screen "$screen" --ei tick "$tick" >/dev/null
  else
    timeout 20 adb shell am start -n pl.tekla.pellet/.MainActivity --es screen "$screen" >/dev/null
  fi
  sleep 6
  suffix=""
  if [ -n "$tick" ]; then suffix="_run"; fi
  safe_screen=$(echo "$screen" | tr : _)
  timeout 20 adb exec-out screencap -p > "docs/zrzuty_android/$safe_screen$suffix.png"
}

for s in home kociol palnik co1 co2 cwu config sched:co1 more module alarms stats; do
  capture "$s"
done
for s in palnik kociol home; do
  capture "$s" 25
done

timeout 20 adb logcat -d -s AndroidRuntime:E > docs/zrzuty_android/crash.log || true
