package pl.tekla.nowa


// Zgodnosc z panelem Estyma FW2213TK (RE): pomocnicze reguly, ktorych nie ma w assets/app.json ani model.min.json.
// Opis i tabela zgodnosci: docs/ANDROID_ZGODNOSC_RE.md. Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN.

/** Nazwa obwodu CO (wiersz "Nazwa", PID 0x2321 + instancja; czesci 0x2325 i 0x2329 + instancja).
 *  MEASURED (emu_probe 2026-12-03; uzupelnienia_edytory_progi.json 2026-12-08, name_dialog_co): kazda czesc to u32 big-endian = 4 znaki (pierwszy znak = najstarszy bajt), ciag urywa sie na pierwszym NUL, razem do 12 znakow ASCII.
 *  Zestawy znakow edytora panelu: patrz PanelCharsets (ich suma = caly ASCII 0x20..0x7E, MEASURED). */
object CoName {
    const val MAX = 12
    /** PID-y trzech czesci nazwy dla wiersza o PID-zie pierwszej czesci (0x2321 + n - 1): pid, pid + 4, pid + 8. */
    fun partPids(pid1: String): List<String> {
        val b = normPid(pid1).removePrefix("0x").toInt(16)
        return listOf(0, 4, 8).map { "0x%04X".format(b + it) }
    }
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

/** Tekst w 6 x u32 big-endian (4 znaki na PID), do 24 znakow: SSID kotla (0x3730..0x3735) i haslo (0x3736..0x373B) z ekranu INTERNET panelu.
 *  RE: uzupelnienia_edytory_progi.json internet_editor (MEASURED + STRONG): ciag konczy sie na pierwszym pustym chunku/NUL, haslo jawne (bez maskowania), limit 24.
 *  ROZNICA WZGLEDEM PANELU (decyzja wlasciciela 2026-12-08, nie-RE): panel zapisuje po kazdym znaku; aplikacja edytuje lokalnie i zapisuje RAZ po zatwierdzeniu, z odczytem zwrotnym. */
object BoilerWifiText {
    const val MAX = 24
    val SSID = (0x3730..0x3735).map { "0x%04X".format(it) }
    val KEY = (0x3736..0x373B).map { "0x%04X".format(it) }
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
 *  Rezerwa: PID 0x3602 != 0 -> "E" (pomaranczowy), kropki ukryte (STRONG, setter 0x0802DA54). Gdy modul nie zwraca 0x3602 - awaryjnie stara regula (paliwo <= 0x3603 > 0, INFERENCE z home_indicators.json: MEASURED tylko w emulatorze).
 *  OPEN: tak ustawia 0x3602 sam kociol - zrodlo flagi nieznane; rozbieznosc z home_indicators.json (rezerwa wg 0x3603) opisana w docs/ANDROID_ZGODNOSC_RE.md. */
object FuelRe {
    fun pct(fuel: Double, cap: Double): Int { val c = Math.round(cap).toInt(); return if (c <= 0) 0 else (100 * Math.round(fuel).toInt()) / c }
    fun px(fuel: Double, cap: Double): Int = (29 * pct(fuel, cap) / 100).coerceIn(0, 29)
    fun dots(px: Int): Int = when { px >= 25 -> 24; px >= 22 -> 19; px >= 17 -> 14; px >= 11 -> 9; px >= 7 -> 5; px >= 3 -> 2; else -> 0 }
    fun reserve(flag: Double?, fuel: Double, legacyReserveKg: Double?): Boolean =
        if (flag != null) flag != 0.0 else (legacyReserveKg ?: 0.0) > 0.0 && fuel < (legacyReserveKg ?: 0.0)   // MEASURED 2026-12-10 (reserve_rule_probe.py): panel liczy flage 0x3602 = (paliwo 0x3601 < rezerwa 0x3603), scisle
    /** Poziom ikony zasobnika 0..1 (= px/29, kwantyzacja jak w panelu); w rezerwie 0 (brak kropek). */
    fun level(fuel: Double, cap: Double, reserve: Boolean): Float = if (reserve) 0f else px(fuel, cap) / 29f
}

/** Czynnik wyswietlania dla parametrow tylko do odczytu, ktorych skala w modelu aplikacji wynosi 1, a panel pokazuje wartosc z jednym miejscem po przecinku.
 *  MEASURED (list_scales.json 0x11: raw 92 -> " 9.2", 255 -> "25.5"; card_bindings/TEST_WYJSC.json): Statystyki - sredni tlen dla mocy 30/50/70/90 % (0x3613..0x3616).
 *  Dziala tylko gdy model nie ma juz wlasnej skali (scale == 1); po poprawce modelu przestaje obowiazywac. */
val DISPLAY_FACTOR: Map<String, Double> = mapOf("0x3613" to 0.1, "0x3614" to 0.1, "0x3615" to 0.1, "0x3616" to 0.1)

/** Jezyki panelu (PID 0x0003 "Language"): kolejnosc tablic tekstow firmware PL EN LT SK CZ ES RO EST (STRONG: kolejnosc tablic; zgodnosc indeksu z wartoscia PID = INFERENCE). */
val PANEL_LANGUAGES = listOf("Polski", "English", "Lietuvių", "Slovenčina", "Čeština", "Español", "Română", "Eesti")

/** PID-y temperatur w dC odczytywane przez /api/params jako SUROWE dC (model_pids.inc: skala 1.0; skala dziesietna jest tylko w API kluczy - tools/gen_esp_tables.py, komentarz do audytu skal): 0x3171-3 (Bufor T1-T3) i 0x200A-C (Kaskada, slave 1-3).
 *  Panel pokazuje je jako "%d.%d" (dC / 10); wartosc "brak danych" = 20022 surowo (AppModel.noDataRaw). Po przejsciu klientow na klucze (wartosci przeskalowane) ta lista i dzielenie przez 10 znikaja. */
val DC_PIDS = setOf("0x3171", "0x3172", "0x3173", "0x200A", "0x200B", "0x200C",
    "0x2016", "0x2017", "0x2018", "0x2019",   // temp. pokojowa obwodow: MEASURED (rules.json 0x200175c8: 234 -> 23.4); wczesniej aplikacja pokazywala surowe dC
    "0x2102", "0x2103", "0x2104")             // solary, temp. 2-4: MEASURED (card_bindings/live_SOLARY.json: 553 -> 55.2)
val BUFFER_T_PIDS = listOf("0x3171", "0x3172", "0x3173")
