#!/bin/sh
# Scenariusze wartosci wstrzykiwanych do trybu demo (CI, emulator): zrzuty w docs/zrzuty_android/scen/<scenariusz>__<ekran>.png
# Wstrzykiwanie: --es inject "0x2007=1;0x2001=35" --ez freeze true (bez symulacji cyklu). Sluzy do szukania bledow wygladu/logiki dla roznych stanow i konfiguracji.
set -u
mkdir -p docs/zrzuty_android/scen
shot() {  # nazwa ekran inject
  timeout 20 adb shell am force-stop pl.tekla.pellet || true
  timeout 20 adb shell am start -n pl.tekla.pellet/.MainActivity --es screen "$2" --es theme dark --ez freeze true --es inject "$3" >/dev/null || echo "am start: blad"
  sleep 7
  f="docs/zrzuty_android/scen/$1__$(echo "$2" | tr : _).png"
  timeout 90 adb exec-out screencap -p > "$f" || true
  [ -s "$f" ] || { echo "brak zrzutu $f"; rm -f "$f"; }
}
run() {  # nazwa inject
  for s in home kociol palnik co1 cwu config; do shot "$1" "$s" "$2"; done
}
FULL="0x2105=4;0x2106=1;0x2107=1;0x2108=1;0x350A=1;0x350D=1"
run postoj      "0x2007=0;0x2001=27.5;0x2004=7;0x3706=0;0x3710=0;0x4005=0;0x3601=0;$FULL"
run rozpalanie  "0x2007=1;0x2001=35;0x2004=60;0x3706=0;0x4005=0;0x2252=1;0x2253=1;$FULL"
run moc2        "0x2007=4;0x2001=64;0x2004=65;0x3706=18.4;0x3710=3.7;0x4005=70;0x2254=1;0x2251=1;0x3601=88;$FULL"
run alarm       "0x2007=10;0x2001=48;0x2004=60;0x3706=0;0x3601=12;$FULL"
run minimalny   "0x2007=4;0x2001=64;0x2004=65;0x3706=18.4;0x2105=0;0x2106=0;0x2107=0;0x2108=0;0x350A=0;0x350D=0"
run tylko_co1   "0x2007=0;0x2001=40;0x2004=60;0x2105=1;0x2106=0;0x2107=0;0x2108=0;0x350A=0;0x350D=0"
run malo_paliwa "0x2007=4;0x2001=64;0x2004=65;0x3706=18.4;0x3601=3;0x3600=135;0x3603=40;$FULL"
run mroz_gorace "0x2007=4;0x2001=96;0x2004=90;0x215F=-25.5;0x3721=-24.8;0x4000=80;0x4001=85;0x2110=70;$FULL"
