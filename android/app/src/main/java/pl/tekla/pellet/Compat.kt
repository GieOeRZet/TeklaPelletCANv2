package pl.tekla.pellet

// Zgodnosc z panelem Estyma FW2213TK (RE): pomocnicze reguly, ktorych nie ma w assets/app.json ani model.min.json.
// Opis i tabela zgodnosci: docs/ANDROID_ZGODNOSC_RE.md. Etykiety dowodow: MEASURED / STRONG / INFERENCE / OPEN.

/** Nazwa obwodu CO (wiersz "Nazwa", PID 0x2321 + instancja; czesci 0x2325 i 0x2329 + instancja).
 *  MEASURED (emu_probe 2026-12-03): kazda czesc to u32 big-endian = 4 znaki (pierwszy znak = najstarszy bajt), ciag urywa sie na pierwszym NUL, razem do 12 znakow.
 *  Zestaw znakow edytora panelu (A-Z, a-z, cyfry, '.', symbole) znamy tylko czesciowo (OPEN): aplikacja przyjmuje drukowalne ASCII 0x20..0x7E. */
object CoName {
    const val MAX = 12
    /** PID-y trzech czesci nazwy dla wiersza o PID-zie pierwszej czesci (0x2321 + n - 1): pid, pid + 4, pid + 8. */
    fun partPids(pid1: String): List<String> {
        val b = normPid(pid1).removePrefix("0x").toInt(16)
        return listOf(0, 4, 8).map { "0x%04X".format(b + it) }
    }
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
        val s = text.filter { it.code in 0x20..0x7E }.take(MAX)
        return (0 until 3).map { i ->
            var u = 0L
            for (j in 0 until 4) { val k = i * 4 + j; u = (u shl 8) or (if (k < s.length) s[k].code.toLong() else 0L) }
            u.toDouble()
        }
    }
}

/** Czynnik wyswietlania dla parametrow tylko do odczytu, ktorych skala w modelu aplikacji wynosi 1, a panel pokazuje wartosc z jednym miejscem po przecinku.
 *  MEASURED (list_scales.json 0x11: raw 92 -> " 9.2", 255 -> "25.5"; card_bindings/TEST_WYJSC.json): Statystyki - sredni tlen dla mocy 30/50/70/90 % (0x3613..0x3616).
 *  Dziala tylko gdy model nie ma juz wlasnej skali (scale == 1); po poprawce modelu przestaje obowiazywac. */
val DISPLAY_FACTOR: Map<String, Double> = mapOf("0x3613" to 0.1, "0x3614" to 0.1, "0x3615" to 0.1, "0x3616" to 0.1)

/** Jezyki panelu (PID 0x0003 "Language"): kolejnosc tablic tekstow firmware PL EN LT SK CZ ES RO EST (STRONG: kolejnosc tablic; zgodnosc indeksu z wartoscia PID = INFERENCE). */
val PANEL_LANGUAGES = listOf("Polski", "English", "Lietuvių", "Slovenčina", "Čeština", "Español", "Română", "Eesti")

/** Dodatkowy wiersz odczytu ekranu (etykieta, wartosc jako tekst). */
class Readout(val label: String, val value: String)

private fun Ui.has(p: String): Boolean = n(p) != null
private fun pidPlus(p: String, d: Int): String = "0x%04X".format(p.removePrefix("0x").toInt(16) + d)

/** Czy wskaznik z app.json (Kv) ma byc pokazany wg reguly RE. Domyslnie: warunek PID != 0 (jak w app.json).
 *  Wyjatki (MEASURED, rules.json): odczyt temperatury pokojowej tylko dla typu czujnika 1, 2, 3, 5 (nie 0 = brak i nie 4 = termostat);
 *  obroty (0x299C) tylko gdy aktywny czujnik HALL (0x299D != 0); energia (0x3628) tylko gdy wartosc != 0. */
fun kvVisible(ui: Ui, s: ScreenDef, k: Kv): Boolean {
    if (ui.gone(k.pid)) return false   // PID nieobecny w kotle (wg modulu): wskaznik znika calkowicie
    if (k.pid == "0x299C") return (ui.n("0x299D") ?: 0.0) != 0.0
    if (k.pid == "0x3628") return (ui.n("0x3628") ?: 0.0) != 0.0
    if (s.id.startsWith("co") && k.cond != null && k.pid.startsWith("0x201")) return (ui.n(k.cond)?.toInt() ?: 0) in intArrayOf(1, 2, 3, 5)
    return k.cond == null || (ui.n(k.cond) ?: 0.0) != 0.0
}

/** Wartosc wskaznika: liczba z dokladnoscia wg app.json; brak odczytu = "…" (nigdy liczba z powietrza). */
fun kvText(ui: Ui, k: Kv): String { val x = ui.n(k.pid); return "${if (x == null) "…" else f1(x, k.dec)} ${k.unit}".trim() }

/** Wskazniki ekranu wg RE, ktorych nie ma w app.json (warunkowe), plus wszystkie wskazniki z app.json widoczne wg reguly.
 *  Zwraca wiersze do pokazania pod kaflem (Palnik/Solary/Magazyn/Kaskada: tylko te, ktorych nie miesci kafel = od 6.). */
fun screenReadouts(ui: Ui, s: ScreenDef, kvInTile: Boolean): List<Readout> {
    val out = mutableListOf<Readout>()
    val vis = s.kv.filter { kvVisible(ui, s, it) }
    for ((i, k) in vis.withIndex()) if (!kvInTile || i >= 5) out += Readout(k.label, kvText(ui, k))
    val n = if (s.id.startsWith("co") && s.id.length == 3) s.id.last() - '0' else 0
    fun num(p: String, d: Int, u: String) = ui.n(p)?.let { f1(it, d) + " " + u } ?: "…"
    when {
        s.id == "palnik" -> {
            // tlen [%] = 0x2120 / 100, widoczny gdy modul Lambda (0x2123 != 0); spaliny [°C] = 0x2119, widoczne gdy IN17 = czujnik temp. spalin (0x3606 == 2) - MEASURED (emu_probe 2026-12-03)
            if ((ui.n("0x2123") ?: 0.0) != 0.0 && !ui.gone("0x2120")) out += Readout("Tlen", ui.n("0x2120")?.let { f1(it / 100.0, 1) + " %" } ?: "…")
            if ((ui.n("0x3606") ?: 0.0).toInt() == 2 && !ui.gone("0x2119")) out += Readout("Spaliny", num("0x2119", 0, "°C"))
        }
        n in 1..4 -> {
            // Tmax (0x22D5 + n - 1) widoczna zawsze; temperatura CO zmierzona (0x4001..) tylko przy czujniku CO (0x22A5 + n - 1 == 1); termostat (typ 4): styk 0x2301 + n - 1 (1 = zwarty, 0 = rozwarty) - MEASURED
            val sensor = (ui.n(pidPlus("0x22A5", n - 1)) ?: 0.0).toInt() == 1
            if (sensor && !ui.gone(s.big ?: "0x4001")) out += Readout("Temp. CO zmierzona", num(s.big ?: "0x4001", 1, "°C"))
            if (!ui.gone(pidPlus("0x22D5", n - 1))) out += Readout("Temp. maksymalna", ui.n(pidPlus("0x22D5", n - 1))?.let { f1(it, 0) + " °C" } ?: "…")
            if ((ui.n(pidPlus("0x22A1", n - 1)) ?: 0.0).toInt() == 4 && !ui.gone(pidPlus("0x2301", n - 1))) out += Readout("Termostat", ui.n(pidPlus("0x2301", n - 1))?.let { if (it.toInt() == 1) "zwarty" else "rozwarty" } ?: "…")
        }
        s.id == "bufor" -> {
            // gorna temperatura zadana (0x2280) i dolna zadana (0x2115) sa w app.json; gorna zmierzona (big 0x2112) jest w kaflu
        }
    }
    return out
}

/** PID-y wskaznikow ekranu (z app.json i warunkowe z screenReadouts) - do odczytu w tle, z ktorego modul uzupelnia liste PID nieobecnych w kotle (AbsentProbe). */
fun readoutPids(s: ScreenDef): List<String> {
    val n = if (s.id.startsWith("co") && s.id.length == 3) s.id.last() - '0' else 0
    val extra = when { s.id == "palnik" -> listOf("0x2120", "0x2119"); n in 1..4 -> listOf(s.big ?: "0x4001", pidPlus("0x22D5", n - 1), pidPlus("0x2301", n - 1)); else -> emptyList() }
    return (s.kv.map { it.pid } + extra).distinct()
}
