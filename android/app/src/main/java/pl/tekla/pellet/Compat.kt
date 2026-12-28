package pl.tekla.pellet

import androidx.compose.runtime.mutableStateMapOf

// Zgodnosc z panelem Estyma FW2213TK (RE): pomocnicze reguly, ktorych nie ma w assets/app.json ani model.min.json.
// Opis i tabela zgodnosci: docs/ANDROID_ZGODNOSC_RE.md. Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN.

/** Nazwa obwodu CO (wiersz "Nazwa": trzy parametry co{n}.circuit_name_part1..3).
 *  MEASURED (emu_probe 2026-12-03; uzupelnienia_edytory_progi.json 2026-12-08, name_dialog_co): kazda czesc to u32 big-endian = 4 znaki (pierwszy znak = najstarszy bajt), ciag urywa sie na pierwszym NUL, razem do 12 znakow ASCII.
 *  Zestawy znakow edytora panelu: patrz PanelCharsets (ich suma = caly ASCII 0x20..0x7E, MEASURED). */
object CoName {
    const val MAX = 12
    /** Trzy czesci nazwy dla wiersza z pierwsza czescia (co{n}.circuit_name_part1). */
    fun partPids(pid1: String): List<String> = (1..3).map { pid1.dropLast(1) + it }
    /** Czy tekst jest poprawna nazwa wg RE (ASCII 0x20..0x7E, do 12 znakow). */
    fun valid(text: String): Boolean = text.length <= MAX && text.all { PanelCharsets.allowed(it) }
    /** Filtr pola tekstowego: tylko znaki edytora panelu, maks. 12 (jak panel: 13. znak ignorowany). */
    fun sanitize(text: String): String = PanelCharsets.filter(text, MAX)
    private fun ch(b: Int): Char = if (b in 0x20..0x7E) b.toChar() else '?'
    /** Tekst z trzech czesci; null = czesc potrzebna do ustalenia tekstu jest niedostepna z modulu (pokazujemy "…", nie zgadujemy). */
    fun decode(parts: List<Double?>): String? {
        val sb = StringBuilder()
        for (p in parts) {
            val v = p ?: return null
            val u = Math.round(v).toLong() and 0xFFFFFFFFL
            for (sh in intArrayOf(24, 16, 8, 0)) {
                val b = ((u shr sh) and 0xFF).toInt()
                if (b == 0) return sb.toString()
                sb.append(ch(b))
            }
        }
        return sb.toString()
    }
    /** Trzy wartosci u32 (jako Double) dla tekstu do 12 znakow; brakujace pozycje = NUL. */
    fun encode(text: String): List<Double> {
        val s = sanitize(text)
        return (0 until 3).map { i ->
            var u = 0L
            for (j in 0 until 4) { val k = i * 4 + j; u = (u shl 8) or (if (k < s.length) s[k].code.toLong() else 0L) }
            u.toDouble()
        }
    }
}

/** Zestawy znakow klawiatury rolkowej panelu (RE: uzupelnienia_edytory_progi.json, text_editor_widget.mode_sets; MEASURED + STRONG).
 *  Panel: ABC = A..Z, abc = a..z, "123.0" = TYLKO 0..9 (kropki nie ma mimo napisu), ?!& = 33 znaki od spacji (kolejnosc ponizej, skoki po '/', '@', '`').
 *  WYBOR DLA ANDROIDA (nie-RE): zamiast klawiatury rolkowej uzywamy systemowej klawiatury z filtrem znakow = suma zestawow (ASCII 0x20..0x7E, bez zawijania i bez znakow spoza ASCII);
 *  ma to te same mozliwosci co panel (kazdy znak dostepny), a jest szybsza. Sama kolejnosc rolki nie ma znaczenia dla zapisanego tekstu. */
object PanelCharsets {
    const val UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    const val LOWER = "abcdefghijklmnopqrstuvwxyz"
    const val DIGITS = "0123456789"
    /** 33 znaki w kolejnosci panelu, start = spacja. */
    const val SYMBOLS = " !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"
    val all: Set<Char> by lazy { (UPPER + LOWER + DIGITS + SYMBOLS).toSet() }
    fun allowed(c: Char): Boolean = c.code in 0x20..0x7E && c in all
    fun filter(text: String, max: Int): String = text.filter { allowed(it) }.take(max)
}

/** Tekst w 6 x u32 big-endian (4 znaki na parametr), do 24 znakow: SSID kotla (system.ssid_part_1..6) i haslo (system.key_part_1..6) z ekranu INTERNET panelu.
 *  RE: uzupelnienia_edytory_progi.json internet_editor (MEASURED + STRONG): ciag konczy sie na pierwszym pustym chunku/NUL, haslo jawne (bez maskowania), limit 24.
 *  ROZNICA WZGLEDEM PANELU (decyzja wlasciciela 2026-12-08, nie-RE): panel zapisuje po kazdym znaku; aplikacja edytuje lokalnie i zapisuje RAZ po zatwierdzeniu, z odczytem zwrotnym. */
object BoilerWifiText {
    const val MAX = 24
    val SSID = (1..6).map { "system.ssid_part_$it" }
    val KEY = (1..6).map { "system.key_part_$it" }
    fun decode(parts: List<Double?>): String? {
        val sb = StringBuilder()
        for (p in parts) {
            val v = p ?: return null
            val u = Math.round(v).toLong() and 0xFFFFFFFFL
            for (sh in intArrayOf(24, 16, 8, 0)) { val b = ((u shr sh) and 0xFF).toInt(); if (b == 0) return sb.toString(); sb.append(if (b in 0x20..0x7E) b.toChar() else '?') }
        }
        return sb.toString()
    }
    fun encode(text: String): List<Double> {
        val s = PanelCharsets.filter(text, MAX)
        return (0 until 6).map { i -> var u = 0L; for (j in 0 until 4) { val k = i * 4 + j; u = (u shl 8) or (if (k < s.length) s[k].code.toLong() else 0L) }; u.toDouble() }
    }
}

/** Paliwo / zasobnik wg RE (uzupelnienia_edytory_progi.json fuel_dots; MEASURED + STRONG; kod panelu 0x08031FF8, 0x0802DA92).
 *  pct = (100 * kg) / pojemnosc (dzielenie calkowite), px = floor(29 * pct / 100) (wysokosc odslonietych kropek, 0..29).
 *  Liczba kropek wg px: >=25:24, >=22:19, >=17:14, >=11:9, >=7:5, >=3:2, inaczej 0 (granice +-1 px, MEASURED na cap 135).
 *  Rezerwa: PID magazyn.is_fuel_reserve != 0 -> "E" (pomaranczowy), kropki ukryte (STRONG, setter 0x0802DA54). Gdy modul nie zwraca magazyn.is_fuel_reserve - awaryjnie stara regula (paliwo <= konfiguracja.fuel_reserve > 0, INFERENCE z home_indicators.json: MEASURED tylko w emulatorze).
 *  OPEN: tak ustawia magazyn.is_fuel_reserve sam kociol - zrodlo flagi nieznane; rozbieznosc z home_indicators.json (rezerwa wg konfiguracja.fuel_reserve) opisana w docs/ANDROID_ZGODNOSC_RE.md. */
object FuelRe {
    fun pct(fuel: Double, cap: Double): Int { val c = Math.round(cap).toInt(); return if (c <= 0) 0 else (100 * Math.round(fuel).toInt()) / c }
    fun px(fuel: Double, cap: Double): Int = (29 * pct(fuel, cap) / 100).coerceIn(0, 29)
    fun dots(px: Int): Int = when { px >= 25 -> 24; px >= 22 -> 19; px >= 17 -> 14; px >= 11 -> 9; px >= 7 -> 5; px >= 3 -> 2; else -> 0 }
    fun reserve(flag: Double?, fuel: Double, legacyReserveKg: Double?): Boolean =
        if (flag != null) flag != 0.0 else (legacyReserveKg ?: 0.0) > 0.0 && fuel < (legacyReserveKg ?: 0.0)   // MEASURED 2026-12-10 (reserve_rule_probe.py): panel liczy flage magazyn.is_fuel_reserve = (paliwo statystyki.how_much_fuel_left_in_tank < rezerwa konfiguracja.fuel_reserve), scisle
    /** Poziom ikony zasobnika 0..1 (= px/29, kwantyzacja jak w panelu); w rezerwie 0 (brak kropek). */
    fun level(fuel: Double, cap: Double, reserve: Boolean): Float = if (reserve) 0f else px(fuel, cap) / 29f
}

/** Ikona WiFi kotla na Pulpicie wg RE (home_indicators.json wifi_icon_0x373D_0x373C; MEASURED + STRONG, setter 0x0802DB54): stan system.wifi_connection_state (1 = laczenie, 2 = polaczone), sygnal system.wifi_signal_strength: <33 -> bm155 (1 luk), 33..65 -> bm154, >=66 -> bm153.
 *  W stanie 1 panel animuje 153->155; aplikacja pokazuje statycznie bm155 (nie-RE). */
fun wifiIconRe(state: Int, signal: Int): Int = if (state != 2) 155 else if (signal >= 66) 153 else if (signal >= 33) 154 else 155

/** Jezyki panelu (PID system.language "Language"): kolejnosc tablic tekstow firmware PL EN LT SK CZ ES RO EST (STRONG: kolejnosc tablic; zgodnosc indeksu z wartoscia PID = INFERENCE). */
val PANEL_LANGUAGES = listOf("Polski", "English", "Lietuvių", "Slovenčina", "Čeština", "Español", "Română", "Eesti")

/** Dodatkowy wiersz odczytu ekranu (etykieta, wartosc jako tekst); nodata = "---" czerwone migajace (Kaskada, RE). */
class Readout(val label: String, val value: String, val nodata: Boolean = false)

/** Wartosci PID spoza zestawu "na zywo" (np. T1-T3 bufora, temperatury kaskady, dane ekranu INFO), odczytane w tle przez AbsentProbe.
 *  Pamiec tylko w RAM; przy zmianie zrodla danych czyszczona. Stan Compose, wiec odczyt w UI odswieza sie po nadejsciu wartosci. */
object ReCache {
    val m = mutableStateMapOf<String, Double>()
    private var owner: DataSource? = null
    fun put(src: DataSource, vals: Map<String, Double>) { if (owner !== src) { m.clear(); owner = src }; if (vals.isNotEmpty()) m.putAll(vals) }
}
/** Wartosc PID: z danych na zywo, a gdy ich nie ma - z odczytu w tle (ReCache). */
fun Ui.rn(p: String?): Double? = if (p == null) null else v[p] ?: ReCache.m[p]

val BUFFER_T_PIDS = listOf("bufor.t1_measured_temperature", "bufor.t2_measured_temperature", "bufor.t3_measured_temperature")
/** Czujnik temperatury bez danych (Bufor T1-T3, Kaskada slave 1-3): panel ma wtedy surowo 20022, czyli 2002.2 °C. */
fun Ui.noSensor(x: Double): Boolean = Math.round(x * 10.0).toInt() == m.noDataRaw

/** Widocznosc "zatrzasnieta przy wejsciu na ekran" (RE, Bufor T1-T3: settery panelu tylko zeruja flage widocznosci, nigdy jej nie ustawiaja; MEASURED):
 *  wartosc inna niz "brak danych" (20022) w chwili wejscia = widoczna do opuszczenia ekranu (pozniejsze 20022 nie ukrywa); brak wartosci przy wejsciu = ukryta do pierwszego odczytu (potem zatrzask).
 *  Zatrzask zeruje ScreenView przy wejsciu na ekran. PID nieobecny w kotle = ukryty bez zatrzasku. */
object ScreenLatch {
    private val m = HashMap<String, Boolean>()
    fun reset() = m.clear()
    fun visible(ui: Ui, pid: String): Boolean {
        m[pid]?.let { return it }
        if (ui.gone(pid)) return false
        val x = ui.rn(pid) ?: return false
        val vis = !ui.noSensor(x)
        m[pid] = vis; return vis
    }
}

/** "%" Bufora (bufor.internal_energy) wg RE (MEASURED, 24 punkty): floor(clamp(100 * srednia_i((T_i - Tmin) / (Tmax - Tmin)), 0, 100)), T_i w degC (gora, dol, T1-T3), Tmin = bufor.minimal_pump_temperature, Tmax = bufor.bottom_set_temperature.
 *  Gdy ktorys skladnik jest nieznany albo ma wartosc "brak danych" (20022), lub Tmax <= Tmin: wartosc PID bufor.internal_energy z kotla (jesli znana), inaczej null (ukryj). Obcinanie 20022 jako brak = wniosek (INFERENCE), RE podaje tylko "nieznany". */
fun bufferEnergy(ui: Ui): Int? {
    val fb = ui.rn("bufor.internal_energy")?.let { Math.round(it).toInt() }
    val f = ui.m.bufferFormula ?: return fb
    var sum = 0.0
    val lo = ui.rn(f.second) ?: return fb; val hi = ui.rn(f.third) ?: return fb
    if (hi <= lo) return fb
    for (p in f.first) {
        val x = ui.rn(p) ?: return fb
        if (p in BUFFER_T_PIDS && ui.noSensor(x)) return fb
        sum += (x - lo) / (hi - lo)
    }
    return Math.floor((100.0 * sum / f.first.size).coerceIn(0.0, 100.0)).toInt()
}

/** Ekran INFO panelu (RE: info_screen.json, uzupelnienia_kaskada_magazyn_info_bufor.json; MEASURED + STRONG). Wiersze pojawiaja sie po odczycie wartosci (odczyt w tle: AbsentProbe w InfoView).
 *  Linia 3 "videRoom PIN" (cecha egzemplarza panelu) i stala liczba "1" w rogu (flaga CRC obrazu panelu) NIE sa pokazywane (decyzja produktu 2026-12-08 / stala bez wartosci dla uzytkownika). */
object InfoRe {
    val pids = listOf("system.soft_version", "system.parameters_set_number", "system.default_settings_request", "system.next_service_date_timestamp")
    /** Linia 1: "igneoTouch v" + wersja z PID system.soft_version + " TE" (sufiks stala kodu panelu, nie PID system.igneotouch_boiler_short_name). v < 2100: v/100.(v/10)%10 v%10, od 2100: v/1000.(v/100)%10 (v/10)%10 v%10. */
    fun version(ui: Ui): String? {
        if (ui.gone("system.soft_version")) return null
        val x = ui.rn("system.soft_version")?.let { Math.round(it).toInt() } ?: return null
        val ver = if (x < 2100) "${x / 100}.${(x / 10) % 10}${x % 10}" else "${x / 1000}.${(x / 100) % 10}${(x / 10) % 10}${x % 10}"
        return "igneoTouch v$ver TE"
    }
    /** Linia 2: nazwa modelu z tabeli 23 wg PID system.parameters_set_number (numer spoza tabeli = brak linii); (nazwa, czerwona) - czerwona gdy PID system.default_settings_request == 1, inaczej biala (kolor tekstu). */
    fun model(ui: Ui): Pair<String, Boolean>? {
        if (ui.gone("system.parameters_set_number")) return null
        val n = ui.rn("system.parameters_set_number")?.let { Math.round(it).toInt() } ?: return null
        val name = ui.m.modelNames[n.toString()] ?: return null
        return name to ((ui.rn("system.default_settings_request") ?: 0.0).toInt() == 1)
    }
    /** "Nastepny serwis d.m.rrrr": PID system.next_service_date_timestamp (Unix, UTC, bez zer wiodacych, bez strefy czasowej), tylko gdy != 0 (1800000000 -> 15.1.2027). */
    fun serviceDate(ui: Ui): String? {
        if (ui.gone("system.next_service_date_timestamp")) return null
        val t = ui.rn("system.next_service_date_timestamp")?.let { Math.round(it) } ?: return null
        if (t == 0L) return null
        val c = java.util.Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC")); c.timeInMillis = t * 1000L
        return "${c.get(java.util.Calendar.DAY_OF_MONTH)}.${c.get(java.util.Calendar.MONTH) + 1}.${c.get(java.util.Calendar.YEAR)}"
    }
}

private fun Ui.has(p: String): Boolean = n(p) != null

/** Czy wskaznik z app.json (Kv) ma byc pokazany wg reguly RE. Domyslnie: warunek PID != 0 (jak w app.json).
 *  Wyjatki (MEASURED, rules.json): odczyt temperatury pokojowej tylko dla typu czujnika 1, 2, 3, 5 (nie 0 = brak i nie 4 = termostat);
 *  obroty (palnik.blower_rpm) tylko gdy aktywny czujnik HALL (konfiguracja.hall_activated != 0); energia (statystyki.total_energy_produced) tylko gdy wartosc != 0. */
fun kvVisible(ui: Ui, s: ScreenDef, k: Kv): Boolean {
    if (ui.gone(k.pid)) return false   // PID nieobecny w kotle (wg modulu): wskaznik znika calkowicie
    if (s.id == "bufor") {   // RE (MEASURED): T1-T3 zatrzask przy wejsciu (!= 20022); "%" (bufor.internal_energy) tylko od poziomu PIN 1
        if (k.pid in BUFFER_T_PIDS) return ScreenLatch.visible(ui, k.pid)
        if (k.pid == "bufor.internal_energy") return ui.level >= 1 && bufferEnergy(ui) != null
    }
    if (s.id == "cwu" && k.pid == "cwu.needed_temp") return false   // RE: NASTAW CWU panelu ma 12 wierszy (poziomy 0-3) i nie ma w nich cwu.needed_temp; panel pokazuje je tylko na ekranie WODA od poziomu PIN 1, bez podpisu
    if (k.pid == "magazyn.reserve_sens_state") return (ui.rn("magazyn.reserve_sensor") ?: 0.0) != 0.0   // Magazyn: kropka rezerwy tylko gdy czujnik rezerwy wlaczony (magazyn.reserve_sensor != 0; MEASURED)
    if (k.pid == "palnik.blower_rpm") return (ui.rn("konfiguracja.hall_activated") ?: 0.0) != 0.0
    if (k.pid == "statystyki.total_energy_produced") return (ui.rn("konfiguracja.energy_meter_type") ?: 0.0) != 0.0   // Energia: wg typu licznika konfiguracja.energy_meter_type != 0 (MEASURED w emulatorze 2026-12-09), nie wg wartosci statystyki.total_energy_produced
    if (s.id.startsWith("co") && k.cond != null && k.pid.endsWith(".room_measured_temp")) return (ui.rn(k.cond)?.toInt() ?: 0) in intArrayOf(1, 2, 3, 5)
    return k.cond == null || (ui.rn(k.cond) ?: 0.0) != 0.0
}

/** Wartosc wskaznika: liczba z dokladnoscia wg app.json; brak odczytu = "…" (nigdy liczba z powietrza). */
fun kvText(ui: Ui, k: Kv): String {
    if (k.pid in BUFFER_T_PIDS) return ui.rn(k.pid)?.let { f1(it, 1) + " °C" } ?: "…"   // RE: "%d.%d" + degC
    if (k.pid == "bufor.internal_energy") return bufferEnergy(ui)?.let { "$it %" } ?: "…"
    val x = ui.rn(k.pid); return "${if (x == null) "…" else f1(x, k.dec)} ${k.unit}".trim() }

/** Wskazniki ekranu wg RE, ktorych nie ma w app.json (warunkowe), plus wszystkie wskazniki z app.json widoczne wg reguly.
 *  Zwraca wiersze do pokazania pod kaflem (Palnik/Solary/Magazyn/Kaskada: tylko te, ktorych nie miesci kafel = od 6.). */
fun screenReadouts(ui: Ui, s: ScreenDef, kvInTile: Boolean): List<Readout> {
    val out = mutableListOf<Readout>()
    val vis = s.kv.filter { kvVisible(ui, s, it) }
    for ((i, k) in vis.withIndex()) if (!kvInTile || i >= 5) out += Readout(k.label, kvText(ui, k))
    val n = if (s.id.startsWith("co") && s.id.length == 3) s.id.last() - '0' else 0
    fun num(p: String, d: Int, u: String) = ui.rn(p)?.let { f1(it, d) + " " + u } ?: "…"
    when {
        s.id == "palnik" -> {
            // tlen [%] = palnik.lambda_oxygen, widoczny gdy modul Lambda (konfiguracja.lambda_module_presence != 0); spaliny [°C] = palnik.exhaust_gas_temperature_2, widoczne gdy IN17 = czujnik temp. spalin (konfiguracja.input_in17_config == 2) - MEASURED (emu_probe 2026-12-03)
            if ((ui.rn("konfiguracja.lambda_module_presence") ?: 0.0) != 0.0 && !ui.gone("palnik.lambda_oxygen")) out += Readout("Tlen", ui.rn("palnik.lambda_oxygen")?.let { f1(it, 1) + " %" } ?: "…")
            if ((ui.rn("konfiguracja.input_in17_config") ?: 0.0).toInt() == 2 && !ui.gone("palnik.exhaust_gas_temperature_2")) out += Readout("Spaliny", num("palnik.exhaust_gas_temperature_2", 0, "°C"))
        }
        n in 1..4 -> {
            // Tmax widoczna zawsze; temperatura CO zmierzona tylko przy czujniku CO (sensor_use == 1); termostat (typ 4): styk thermostat_state (1 = zwarty, 0 = rozwarty) - MEASURED
            val sensor = (ui.rn("co$n.sensor_use") ?: 0.0).toInt() == 1
            if (sensor && !ui.gone(s.big ?: "co1.temp_measured")) out += Readout("Temp. CO zmierzona", num(s.big ?: "co1.temp_measured", 1, "°C"))
            if (!ui.gone("co$n.max_temp")) out += Readout("Temp. maksymalna", ui.rn("co$n.max_temp")?.let { f1(it, 0) + " °C" } ?: "…")
            if ((ui.rn("co$n.room_temp_sensor_type") ?: 0.0).toInt() == 4 && !ui.gone("co$n.thermostat_state")) out += Readout("Termostat", ui.rn("co$n.thermostat_state")?.let { if (it.toInt() == 1) "zwarty" else "rozwarty" } ?: "…")
        }
        s.id == "bufor" -> {
            // gorna temperatura zadana (bufor.top_result_temperature), dolna zadana (bufor.bottom_set_temperature), T1-T3 i "%" sa w app.json (T1-T3 i "%" wg regul RE w kvVisible/kvText); gorna zmierzona (big bufor.top_measured_temperature) jest w kaflu
            // "N°C" (bufor.required_source_temperature = bufor.bottom_set_temperature + bufor.source_temperature_increase, RE MEASURED; nazwa "wymagana temp." to INFERENCE) tylko od poziomu PIN 1, jak "%" (widget dodawany przez kod panelu tylko gdy poziom != 0)
            if (ui.level >= 1 && !ui.gone("bufor.required_source_temperature")) out += Readout("Wymagana temp. źródła", ui.rn("bufor.required_source_temperature")?.let { f1(it, 0) + " °C" } ?: "…")
        }
        s.id == "kaskada" -> {
            // RE: temperatura SLAVE n widoczna gdy kaskada.slaves_number >= n; brak danych slave (20022) = "---" czerwone migajace; poprawne dane "%d.%d°". MASTER (kociol.temp) bez zmian (0.0 jest wazne) - aplikacja go nie pokazuje
            val slaves = (ui.rn("kaskada.slaves_number") ?: 0.0).toInt()
            for (n2 in 1..3) {
                val p = "kaskada.remote_boiler_${n2}_temp"
                if (n2 > slaves || ui.gone(p)) continue
                val x = ui.rn(p)
                out += if (x == null) Readout("Slave $n2 temperatura", "…") else if (ui.noSensor(x)) Readout("Slave $n2 temperatura", "---", nodata = true) else Readout("Slave $n2 temperatura", f1(x, 1) + "°")
            }
        }
    }
    return out
}

/** PID-y wskaznikow ekranu (z app.json i warunkowe z screenReadouts) - do odczytu w tle, z ktorego modul uzupelnia liste PID nieobecnych w kotle (AbsentProbe). */
fun readoutPids(s: ScreenDef): List<String> {
    val n = if (s.id.startsWith("co") && s.id.length == 3) s.id.last() - '0' else 0
    val extra = when {
        s.id == "palnik" -> listOf("palnik.lambda_oxygen", "palnik.exhaust_gas_temperature_2")
        n in 1..4 -> listOf(s.big ?: "co1.temp_measured", "co$n.max_temp", "co$n.thermostat_state")
        s.id == "bufor" -> listOf("bufor.required_source_temperature", "bufor.minimal_pump_temperature", "bufor.bottom_set_temperature", "bufor.top_measured_temperature", "bufor.bottom_measured_temperature", "bufor.t1_measured_temperature", "bufor.t2_measured_temperature", "bufor.t3_measured_temperature", "bufor.internal_energy")   // do "%" i "N°C" (RE) - wartosci spoza zestawu na zywo
        s.id == "kaskada" -> listOf("kaskada.slaves_number", "kaskada.remote_boiler_1_temp", "kaskada.remote_boiler_2_temp", "kaskada.remote_boiler_3_temp")
        s.id == "magazyn" -> listOf("magazyn.reserve_sensor")
        s.id == "kociol" -> listOf("konfiguracja.energy_meter_type")   // typ licznika energii: warunek widocznosci wiersza "Energia"
        else -> emptyList()
    }
    return (s.kv.map { it.pid } + extra).distinct()
}
