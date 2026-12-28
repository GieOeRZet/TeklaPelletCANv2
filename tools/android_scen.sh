#!/bin/sh
# Scenariusze wartosci wstrzykiwanych do trybu demo (CI, emulator): zrzuty w docs/zrzuty_android/scen/<scenariusz>__<ekran>.png
# Wstrzykiwanie: --es inject "palnik.state=1;kociol.temp=35" --ez freeze true (bez symulacji cyklu). Sluzy do szukania bledow wygladu/logiki dla roznych stanow i konfiguracji.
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
FULL="konfiguracja.heating_configuration=4,konfiguracja.hot_water_configuration=1,konfiguracja.buffer_configuration=1,konfiguracja.solar_configuration=1,konfiguracja.return_to_boiler_temperature_sensor=1,konfiguracja.pressure_sensor=1"
run postoj      "palnik.state=0,kociol.temp=27.5,kociol.set_result_temp=7,palnik.current_burner_power=0,palnik.fuel_consumption=0,palnik.power=0,statystyki.how_much_fuel_left_in_tank=0,$FULL"
run rozpalanie  "palnik.state=1,kociol.temp=35,kociol.set_result_temp=60,palnik.current_burner_power=0,palnik.power=0,palnik.burner_feeder=1,palnik.igniter=1,$FULL"
run moc2        "palnik.state=4,kociol.temp=64,kociol.set_result_temp=65,palnik.current_burner_power=18.4,palnik.fuel_consumption=3.7,palnik.power=70,palnik.blower=1,palnik.storage_feeder=1,statystyki.how_much_fuel_left_in_tank=88,$FULL"
run alarm       "palnik.state=10,kociol.temp=48,kociol.set_result_temp=60,palnik.current_burner_power=0,statystyki.how_much_fuel_left_in_tank=12,$FULL"
run minimalny   "palnik.state=4,kociol.temp=64,kociol.set_result_temp=65,palnik.current_burner_power=18.4,konfiguracja.heating_configuration=0,konfiguracja.hot_water_configuration=0,konfiguracja.buffer_configuration=0,konfiguracja.solar_configuration=0,konfiguracja.return_to_boiler_temperature_sensor=0,konfiguracja.pressure_sensor=0"
run tylko_co1   "palnik.state=0,kociol.temp=40,kociol.set_result_temp=60,konfiguracja.heating_configuration=1,konfiguracja.hot_water_configuration=0,konfiguracja.buffer_configuration=0,konfiguracja.solar_configuration=0,konfiguracja.return_to_boiler_temperature_sensor=0,konfiguracja.pressure_sensor=0"
run malo_paliwa "palnik.state=4,kociol.temp=64,kociol.set_result_temp=65,palnik.current_burner_power=18.4,statystyki.how_much_fuel_left_in_tank=3,konfiguracja.tank_capacity=135,konfiguracja.fuel_reserve=40,$FULL"
run mroz_gorace "palnik.state=4,kociol.temp=96,kociol.set_result_temp=90,konfiguracja.outside_temperature=-25.5,konfiguracja.outside_temperature_averaged=-24.8,kociol.return_temp=80,co1.temp_measured=85,cwu.measured_temperature=70,$FULL"
