package pl.tekla.nowa

import java.util.Calendar

// Logika opisow i sterowania bez zaleznosci od UI (testy: StoryTest). Reguly z RE: docs/RE_OBIEG_CO, RE_CWU, RE_SEZON, ANDROID_ZGODNOSC_RE.

typealias Get = (String) -> Double?

fun pidPlus(p: String, d: Int): String = "0x%04X".format(p.removePrefix("0x").toInt(16) + d)
/** Rejestr obiegu CO n (1..4): instancje leza kolejno. */
fun co(base: String, n: Int): String = pidPlus(base, n - 1)

fun num(x: Double?, dec: Int = 0): String = when {
    x == null || x.isNaN() -> "–"
    dec == 0 -> Math.round(x).toString()
    else -> String.format(java.util.Locale.US, "%.${dec}f", x)
}.replace('.', ',').replace('-', '−')

fun hm(min: Int) = if (min < 60) "$min min" else if (min % 60 == 0) "${min / 60} h" else "${min / 60} h ${min % 60} min"
/** Temperatura do pokazania; brak odczytu to sama kreska. */
fun deg(x: Double?, dec: Int = 0): String = if (x == null || x.isNaN()) "–" else num(x, dec) + "°"

/** Krzywa grzewcza: temperatura wody CO wg temperatury na dworze (interpolacja liniowa z ekstrapolacja, RE_OBIEG_CO pkt 1). */
object Curve {
    val BASE = listOf(-20 to "0x22C5", -10 to "0x400C", 0 to "0x22C9", 10 to "0x22CD")
    const val MIN = 20.0; const val MAX = 80.0
    fun pids(n: Int) = BASE.map { it.first to co(it.second, n) }
    fun points(n: Int, get: Get): List<Pair<Int, Double>> = pids(n).mapNotNull { (t, p) -> get(p)?.let { t to it } }
    fun at(out: Double, pts: List<Pair<Int, Double>>): Double {
        if (pts.isEmpty()) return Double.NaN; if (pts.size == 1) return pts[0].second
        val i = (0 until pts.size - 2).firstOrNull { out < pts[it + 1].first } ?: (pts.size - 2)
        val (x0, y0) = pts[i]; val (x1, y1) = pts[i + 1]
        return y0 + (out - x0) * (y1 - y0) / (x1 - x0)
    }
    /** Cala krzywa o d stopni w gore/dol, w granicach nastaw sterownika. */
    fun shift(pts: List<Pair<Int, Double>>, d: Int): List<Pair<Int, Double>> = pts.map { it.first to (it.second + d).coerceIn(MIN, MAX) }
}

/** Co naprawde steruje cieplem w obiegu: temperatura w pokoju (jest czujnik), reczna temperatura wody albo krzywa pogodowa. */
enum class HeatBy { ROOM, MANUAL, CURVE }
fun hasRoomSensor(n: Int, get: Get): Boolean = (get(co("0x22A1", n)) ?: 0.0).toInt() in intArrayOf(1, 2, 3, 5)
fun heatBy(n: Int, get: Get): HeatBy = when {
    hasRoomSensor(n, get) -> HeatBy.ROOM
    (get(co("0x2142", n)) ?: 1.0).toInt() == 0 -> HeatBy.MANUAL
    else -> HeatBy.CURVE
}

/** Harmonogram: maska 24-bitowa na dzien, bit h = godzina h, 1 = komfort. */
object Plan {
    fun on(mask: Int, h: Int) = (mask shr h) and 1 == 1
    fun ranges(mask: Int): List<Pair<Int, Int>> { val out = ArrayList<Pair<Int, Int>>(); var h = 0; while (h < 24) { if (on(mask, h)) { val a = h; while (h < 24 && on(mask, h)) h++; out += a to h } else h++ }; return out }
    fun text(mask: Int, on: String = "Komfort", off: String = "Eko"): String {
        val m = mask and 0xFFFFFF
        return if (m == 0) "$off cały dzień" else if (m == 0xFFFFFF) "$on cały dzień" else "$on " + ranges(m).joinToString(", ") { "${it.first}:00–${it.second}:00" }
    }
    /** Najblizsza zmiana: (za ile godzin od poczatku biezacej, nowa wartosc); null = plan staly. */
    fun nextChange(masks: List<Int>, day: Int, hour: Int): Pair<Int, Boolean>? {
        val now = on(masks[day], hour)
        for (k in 1..168) { val a = hour + k; val v = on(masks[(day + a / 24) % 7], a % 24); if (v != now) return k to v }
        return null
    }
    /** Dzien 0 = poniedzialek. */
    fun today(c: Calendar = Calendar.getInstance()) = (c.get(Calendar.DAY_OF_WEEK) + 5) % 7
    /** "do 22:00" / "do jutra 6:00" / "do środy 6:00". */
    fun untilText(masks: List<Int>, day: Int, hour: Int): String? {
        val (k, _) = nextChange(masks, day, hour) ?: return null
        val a = hour + k; val d = a / 24; val t = "${a % 24}:00"
        return when (d) { 0 -> "do $t"; 1 -> "do jutra $t"; else -> "do " + TILL[(day + d) % 7] + " $t" }
    }
    private val TILL = listOf("poniedziałku", "wtorku", "środy", "czwartku", "piątku", "soboty", "niedzieli")
}
fun planActive(m: AppModel, id: String, store: Map<String, Double>): Boolean {
    val c = m.circuits.first { it.id == id }; val cal = Calendar.getInstance()
    return Plan.on((store[c.pids[Plan.today(cal)]] ?: 0.0).toInt(), cal.get(Calendar.HOUR_OF_DAY))
}

class Story(val title: String, val sub: String, val tone: Tone)
enum class Tone { CALM, HEAT, BAD, OFF }

/** Jedno zdanie o tym, co teraz robi instalacja. Tylko z odczytanych stanow, bez domyslow. */
fun story(get: Get, connected: Boolean): Story {
    fun on(p: String) = (get(p) ?: 0.0) != 0.0
    val st = (get("0x2007") ?: -1.0).toInt(); val t = get("0x2001")
    if (st < 0 || t == null) return if (connected) Story("Czytam dane z kotła", "Pierwszy odczyt trwa kilka sekund.", Tone.OFF) else Story("Brak połączenia", "Moduł nie odpowiada. Sprawdź, czy telefon jest w domowej sieci.", Tone.BAD)
    val nCo = (get("0x2105") ?: 1.0).toInt().coerceIn(0, 4)
    val house = (1..nCo).any { on(co("0x2299", it)) }; val water = on("0x2106") && on("0x2278")
    val whom = when { house && water -> "dom i wodę"; house -> "dom"; water -> "wodę"; else -> null }
    val set = boilerSet(get); val inBoiler = "W kotle ${num(t)}°" + (set?.let { ", zadane ${num(it)}°" } ?: "")
    val off = get("0x2005") == 0.0
    return when (st) {
        10 -> Story("Palnik stoi: alarm", "Sprawdź przyczynę i potwierdź alarm.", Tone.BAD)
        1 -> Story("Rozpala się", "$inBoiler.", Tone.HEAT)
        2 -> Story("Rozżarza palenisko", "$inBoiler.", Tone.HEAT)
        3, 4, 5 -> Story("Grzeje " + (whom ?: "wodę w kotle"), "$inBoiler." + (get("0x4005")?.let { " Moc ${num(it)}%." } ?: ""), Tone.HEAT)
        6 -> Story(if (off) "Kocioł się wyłącza" else "Wygasza palenisko", "$inBoiler.", Tone.CALM)
        7 -> Story("Czyści palenisko", "Za chwilę rozpali. $inBoiler.", Tone.CALM)
        8 -> Story("Podtrzymuje żar", "$inBoiler.", Tone.CALM)
        else -> if (off) Story("Kocioł wyłączony", "$inBoiler.", Tone.OFF)
        else if (whom != null) Story("Oddaje ciepło: " + (if (house && water) "dom i woda" else if (house) "dom" else "woda"), "Palnik odpoczywa. $inBoiler.", Tone.CALM)
        else Story("Palnik odpoczywa", "$inBoiler.", Tone.CALM)
    }
}

/** Zadana kotla: wynikowa 0x2004; poza zakresem pracy (np. 7 przy braku zapotrzebowania) pokazujemy reczna 0x2003 (decyzja wlasciciela). */
fun boilerSet(get: Get): Double? { val x = get("0x2004"); return if (x == null || x < 60.0) get("0x2003") else x }

/** Zuzycie paliwa z zapisanych probek (czas ms, licznik kg). null = za krotka historia (min. 12 h) albo brak zuzycia. */
object Fuel {
    const val MIN_SPAN = 12 * 3600_000L
    fun perDay(s: List<Pair<Long, Double>>): Double? {
        if (s.size < 2) return null
        val a = s.first(); val b = s.last(); val dt = b.first - a.first; val kg = b.second - a.second
        return if (dt < MIN_SPAN || kg <= 0.0) null else kg / (dt / 86400_000.0)
    }
    /** Ile dni do poziomu, przy ktorym sterownik zatrzyma palnik (0x3604). */
    fun daysLeft(kg: Double, stopAt: Double, perDay: Double?): Double? = if (perDay == null || perDay <= 0.0) null else ((kg - stopAt).coerceAtLeast(0.0)) / perDay
    fun daysText(d: Double): String = when { d < 1.0 -> "mniej niż dzień"; d < 2.0 -> "ok. 1 dzień"; d > 60 -> "ponad 60 dni"; else -> "ok. ${d.toInt()} dni" }
    fun keep(s: List<Pair<Long, Double>>, now: Long, kg: Double): List<Pair<Long, Double>> {
        val last = s.lastOrNull()
        if (last != null && kg < last.second) return listOf(now to kg)   // licznik cofniety albo inny kociol: zaczynamy od nowa
        if (last != null && now - last.first < 30 * 60_000L) return s
        return (s + (now to kg)).filter { now - it.first <= 7 * 86400_000L }
    }
}

/** Etykieta nastawy bez jednostki w nawiasie: ("Histereza załączenia", "°C"). */
fun splitUnit(label: String): Pair<String, String> {
    val m = Regex("^(.*?)\\s*\\[([^\\]]+)]\\s*$").find(label.trim()) ?: return label.trim().replace(Regex("\\s+"), " ") to ""
    val u = when (val x = m.groupValues[2].trim()) { "C" -> "°C"; "% pod. zasobnika" -> "% podajnika zasobnika"; else -> x }
    return m.groupValues[1].trim().replace(Regex("\\s+"), " ") to u
}
fun unitText(value: String, unit: String) = if (unit.isEmpty()) value else if (unit[0] in "°%:") "$value$unit" else "$value $unit"

/** Wyszukiwanie bez polskich znakow i wielkosci liter; kazde slowo zapytania musi wystapic. */
fun fold(s: String): String { val m = mapOf('ą' to 'a', 'ć' to 'c', 'ę' to 'e', 'ł' to 'l', 'ń' to 'n', 'ó' to 'o', 'ś' to 's', 'ź' to 'z', 'ż' to 'z'); return s.lowercase().map { m[it] ?: it }.joinToString("") }
fun matches(q: String, hay: String): Boolean { val h = fold(hay); val w = fold(q).split(' ').filter { it.isNotBlank() }; return w.isNotEmpty() && w.all { h.contains(it) } }

/** Czas z kotla (lokalny zapisany jak UTC) -> "dziś 14:20", "wczoraj 6:05", "21.12, 6:05". */
fun boilerTime(ts: Long, now: Calendar = Calendar.getInstance()): String? {
    if (ts < 1_000_000_000L) return null
    val c = Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC")); c.timeInMillis = ts * 1000
    val hm = "${c.get(Calendar.HOUR_OF_DAY)}:%02d".format(c.get(Calendar.MINUTE))
    fun day(x: Calendar) = x.get(Calendar.YEAR) * 1000 + x.get(Calendar.DAY_OF_YEAR)
    val y = (now.clone() as Calendar).also { it.add(Calendar.DAY_OF_YEAR, -1) }
    return when (day(c)) { day(now) -> "dziś $hm"; day(y) -> "wczoraj $hm"; else -> "${c.get(Calendar.DAY_OF_MONTH)}.%02d".format(c.get(Calendar.MONTH) + 1) + (if (c.get(Calendar.YEAR) != now.get(Calendar.YEAR)) ".${c.get(Calendar.YEAR)}" else "") + ", $hm" }
}
