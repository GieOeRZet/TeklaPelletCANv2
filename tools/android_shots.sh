# Modern Glass verification
#!/bin/sh
# Zrzuty ekranow aplikacji w emulatorze (CI). Wynik: docs/zrzuty_android/*.png
set -eu
# diagnostyka: przy kazdym wyjsciu wypisz koncowke logcat (przyczyna zawieszen/crashy w CI)
trap 'echo "--- LOGCAT (koniec) ---"; timeout 40 adb logcat -d -t 400 2>&1 | grep -E "AndroidRuntime|FATAL|ANR|tekla|Process: pl.tekla" | tail -80 || true' EXIT
APK=android/app/build/outputs/apk/release/app-release.apk   # ta sama odmiana co w wydaniu (R8), podpisana kluczem probnym CI

timeout 60 adb wait-for-device
# Screenshot gate must always start from a clean app state so HOME is the built-in DEMO when no real device is paired.
timeout 20 adb shell pm clear pl.tekla.pellet >/dev/null 2>&1 || true
timeout 60 adb install -r "$APK"
# Screenshoty HOME muszą startować z czystym stanem, aby CI nie odziedziczyło sparowanego urządzenia.
timeout 90 adb shell pm clear pl.tekla.pellet >/dev/null 2>&1 || echo 'pm clear: timeout/blad (ignorowane)'
timeout 90 adb install -r "$APK"
mkdir -p docs/zrzuty_android
FAILED=0
: > docs/zrzuty_android/crash.log

capture() {
  screen="$1"
  tick=""
  if [ "$#" -ge 2 ]; then tick="$2"; fi
  theme="${THEME:-dark}"   # domyslnie ciemny (emulator ma jasny motyw systemowy)
  timeout 20 adb shell am force-stop pl.tekla.pellet || echo 'force-stop: timeout'
  th=""
  if [ -n "$theme" ]; then th="--es theme $theme"; fi
  if [ -n "${PIN:-}" ]; then th="$th --es pin $PIN"; fi
  if [ -n "$tick" ]; then
    timeout 20 adb shell am start -n pl.tekla.pellet/.MainActivity --es screen "$screen" --ei tick "$tick" $th >/dev/null || echo "am start: timeout/blad"
  else
    timeout 20 adb shell am start -n pl.tekla.pellet/.MainActivity --es screen "$screen" $th >/dev/null || echo "am start: timeout/blad"
  fi
  sleep 10
  suffix=""
  if [ -n "$tick" ]; then suffix="_run"; fi
  if [ "$theme" = "light" ]; then suffix="${suffix}_jasny"; fi
  if [ -n "${PIN:-}" ]; then suffix="${suffix}_pin${PIN}"; fi
  safe_screen=$(echo "$screen" | tr : _)
  # emulator CI renderuje programowo: przy wiekszej liczbie efektow screencap bywa wolny -> dluzszy timeout i do 3 prob
  ok=0
  for try in 1 2 3; do
    if timeout 90 adb exec-out screencap -p > "docs/zrzuty_android/$safe_screen$suffix.png" && [ -s "docs/zrzuty_android/$safe_screen$suffix.png" ]; then ok=1; break; fi
    echo "screencap $screen: proba $try nieudana"; sleep 5
  done
  if [ "$ok" != 1 ]; then echo "screencap $screen: BRAK ZRZUTU"; rm -f "docs/zrzuty_android/$safe_screen$suffix.png"; FAILED=1; fi
}

for s in home kociol palnik co1 co2 cwu bufor solary magazyn kaskada config sched:co1 more module alarms stats tabele; do
  capture "$s"
done
for s in palnik kociol home; do
  capture "$s" 25
done

# tryb jasny (wybrane ekrany) + ustawienia
THEME=light
for s in home kociol more appset; do capture "$s"; done
capture home 25
THEME=
capture appset
# odciecia nastaw po wpisaniu PIN-u (fabryczne PIN-y poziomow z data/access_levels.json)
PIN=900
capture co1
capture kociol
PIN=999
capture kociol
PIN=

timeout 20 adb logcat -d -s AndroidRuntime:E > docs/zrzuty_android/crash.log || true
# zadne puste/brakujace zrzuty nie moga trafic do repo
if [ "$FAILED" != 0 ]; then echo "BLAD: nie zrobiono wszystkich zrzutow"; exit 1; fi
