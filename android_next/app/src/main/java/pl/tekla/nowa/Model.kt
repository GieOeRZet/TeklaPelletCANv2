package pl.tekla.nowa

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

// Model aplikacji wczytany z assets/app.json (menu, ekrany, konfiguracja, harmonogramy, demo) i assets/model.min.json (listy nastaw, skale PID).
// Jedno zrodlo z WWW (tools/gen_app_model.py). Klucze wartosci: "0x2001" (wielkie litery hex).

fun Context.text(asset: String): String = assets.open(asset).bufferedReader().use { it.readText() }
fun JSONArray.objs(): List<JSONObject> = (0 until length()).map { getJSONObject(it) }
fun JSONArray.strs(): List<String> = (0 until length()).map { getString(it) }
fun JSONArray.ints(): List<Int> = (0 until length()).map { getInt(it) }
fun JSONObject.str(k: String): String? = if (has(k) && !isNull(k)) getString(k) else null
fun JSONObject.dbl(k: String, d: Double): Double = if (has(k) && !isNull(k)) getDouble(k) else d
fun normPid(p: String): String = "0x" + p.removePrefix("0x").removePrefix("0X").uppercase()

class Opt(val v: Int, val label: String)

class SetRow(
    val pid: String?, val label: String, val levelMin: Int, val min: Double, val max: Double,
    val step: Double, val def: Double, val options: List<Opt>?,
    val kind: String = "", val dialog: String = "", val text: Boolean = false,   // text: wiersz "Nazwa" obwodu CO (tekst w 3 x u32), nie liczba/lista.  kind "switch" + dialog != "radio": w panelu przelacznik w wierszu (bez okna)
)

class Cond(val pid: String, val op: String, val v: Int)
class MenuRow(val title: String, val target: String?, val levelMin: Int, val cond: List<Cond>, val icon: Int)
class Cell(val k: String, val p: String, val fr: List<Int>, val n: String?, val nd: Boolean, val hm: Boolean, val l: String? = null)
class Kv(val label: String, val pid: String, val unit: String, val dec: Int, val cond: String?)
class ScreenDef(
    val id: String, val title: String, val list: String, val big: String?, val bigUnit: String, val state: String?, val stateP: String?,
    val pill: String?, val status: String?, val mode: String?, val sched: String?, val image: Boolean, val kv: List<Kv>, val bar: List<Cell>,
)
class CfgRow(val pid: String, val label: String, val levelMin: Int, val min: Double, val max: Double, val def: Double, val options: List<Opt>?)
class Circuit(val id: String, val title: String, val pids: List<String>)
class ProgramMode(val v: Int, val label: String, val icon: Int)

class AppModel(appJson: String, modelJson: String, presetsJson: String) {
    constructor(ctx: Context) : this(ctx.text("app.json"), ctx.text("model.min.json"), ctx.text("presety_modeli.json"))
    private val app = JSONObject(appJson)
    private val mm = JSONObject(modelJson)
    /** Nastawy fabryczne wg modelu kotla (kod z rejestru 0x0004 -> PID -> wartosc surowa); MEASURED, data/presety_modeli.json. */
    private val presets: Map<String, Map<String, Double>> = JSONObject(presetsJson).getJSONObject("models").let { m ->
        m.keys().asSequence().associateWith { k -> m.getJSONObject(k).getJSONObject("p").let { p -> p.keys().asSequence().associate { normPid(it) to p.getDouble(it) } } }
    }
    /** Wartosc fabryczna w jednostkach wyswietlanych: najpierw preset modelu kotla (true), potem wartosc domyslna sterownika (false). */
    fun factory(r: SetRow, boilerCode: Int?): Pair<Double, Boolean>? {
        val pid = r.pid ?: return null
        presets[boilerCode?.toString()]?.get(pid)?.let { return it * scale(pid) to true }
        return if (r.kind.isEmpty() && r.def == 0.0 && r.min > 0.0) null else (r.def * scale(pid)).takeIf { r.max <= r.min || it in r.min * scale(pid)..r.max * scale(pid) }?.let { it to false }
    }

    val menu: List<MenuRow> = app.getJSONArray("menu").objs().map { m ->
        MenuRow(m.getString("title"), m.str("target"), m.getInt("level_min"),
            m.getJSONArray("cond").objs().map { Cond(normPid(it.getString("pid")), it.getString("op"), it.getInt("val")) }, m.getInt("icon_sel"))   // glify menu = bitmapy icon_sel (icon = tlo/stan nieaktywny)
    }
    val screens: Map<String, ScreenDef> = app.getJSONObject("screens").let { s ->
        s.keys().asSequence().associateWith { id ->
            val o = s.getJSONObject(id); val big = o.optJSONArray("big")
            ScreenDef(id, o.getString("t"), o.getString("list"), big?.getString(0)?.let { normPid(it) }, big?.getString(1) ?: "", o.str("state"), o.str("stateP")?.let { normPid(it) },
                o.str("pill")?.let { normPid(it) }, o.str("status")?.let { normPid(it) }, o.str("mode")?.let { normPid(it) }, o.str("sched"), o.optBoolean("image", false),
                o.getJSONArray("kv").let { a -> (0 until a.length()).map { i -> val r = a.getJSONArray(i); Kv(r.getString(0), normPid(r.getString(1)), r.getString(2), r.getInt(3), if (r.length() > 4) normPid(r.getString(4)) else null) } },
                o.getJSONArray("bar").objs().map { c -> Cell(c.getString("k"), normPid(c.getString("p")), c.optJSONArray("fr")?.ints() ?: emptyList(), c.str("n")?.let { normPid(it) }, c.optInt("nd", 0) == 1, c.optInt("hm", 0) == 1, c.str("l")) })
        }
    }
    val statusTables: Map<String, List<String>> = app.getJSONObject("status").let { s -> s.keys().asSequence().associateWith { s.getJSONArray(it).strs() } }
    val config: List<CfgRow> = app.getJSONArray("config").objs().map { c ->
        CfgRow(normPid(c.getString("pid")), c.getString("label"), c.getInt("level_min"), c.dbl("min", 0.0), c.dbl("max", 1.0), c.dbl("default", 0.0),
            c.optJSONArray("options")?.objs()?.map { Opt(it.getInt("v"), it.getString("label")) })
    }
    private val sch = app.getJSONObject("schedules")
    val circuits: List<Circuit> = sch.getJSONArray("circuits").objs().map { c ->
        val days = sch.getJSONArray("days").strs(); val p = c.getJSONObject("pids")
        Circuit(c.getString("id"), c.getString("title"), days.map { normPid(p.getString(it)) })
    }
    val days: List<String> = sch.getJSONArray("days").strs()
    val dayNames: List<String> = sch.getJSONArray("day_names").strs()
    val defaultMask: Int = sch.getInt("default_mask")
    val programModes: List<ProgramMode> = app.getJSONArray("program_modes").objs().map { ProgramMode(it.getInt("v"), it.getString("label"), it.getInt("icon")) }
    val boilerImages: Map<Int, Int> = app.getJSONObject("boiler_images").let { b -> b.keys().asSequence().associate { it.toInt() to b.getInt(it) } }
    val pumpFrames: List<Int> = app.getJSONArray("pump_frames").ints()
    val demoConfig: Map<String, Double> = app.getJSONObject("demo").getJSONObject("config").let { d -> d.keys().asSequence().associate { normPid(it) to d.getDouble(it) } }
    val demoValues: Map<String, Double> = app.getJSONObject("demo").getJSONObject("values").let { d -> d.keys().asSequence().associate { normPid(it) to d.getDouble(it) } }

    // Dane RE (assets/app.json -> "re", docs/DANE_MODEL_ZMIANY_2026-12-08.md pkt 3); brak bloku (starszy plik) = wartosci domyslne z RE
    private val re: JSONObject? = app.optJSONObject("re")
    /** Tabela 23 modeli kotla: numer zestawu parametrow (PID 0x0004, tekst dziesietny) -> nazwa (linia 2 ekranu INFO; MEASURED). */
    val modelNames: Map<String, String> = re?.optJSONObject("tables")?.optJSONObject("model_names")?.optJSONObject("items")?.let { o -> o.keys().asSequence().associateWith { o.getString(it) } } ?: emptyMap()
    private val noData = re?.optJSONObject("kaskada")?.optJSONObject("temp_text")?.optJSONObject("no_data")
    /** Surowa wartosc "brak danych" czujnika (RE: 20022 = 0x4E16; dotyczy 0x200A-C Kaskady i 0x3171-3 Bufora). */
    val noDataRaw: Int = noData?.optJSONArray("raw")?.optInt(0, 20022) ?: 20022
    /** Okres migania "---" w Kaskadzie w ms (RE: 20 tikow = 500 ms, INFERENCE). */
    val noDataBlinkMs: Long = (noData?.optJSONObject("blink")?.optInt("ms", 500) ?: 500).toLong()
    /** Wzor "%" Bufora (0x3174): PID-y temperatur, Tmin (lo), Tmax (hi); RE: re.bufor.percent.formula (MEASURED). null = brak wzoru. */
    val bufferFormula: Triple<List<String>, String, String>? = re?.optJSONObject("bufor")?.optJSONObject("percent")?.optJSONObject("formula")?.let { f ->
        val ps = f.optJSONArray("ps")?.strs()?.map { normPid(it) }; val lo = f.str("lo"); val hi = f.str("hi")
        if (ps != null && lo != null && hi != null) Triple(ps, normPid(lo), normPid(hi)) else null
    }

    private val pidScale: Map<String, Double> = mm.getJSONObject("pids").let { p -> p.keys().asSequence().associate { normPid(it) to p.getJSONArray(it).optDouble(5, 1.0) } }
    fun scale(pid: String): Double = pidScale[normPid(pid)] ?: 1.0
    /** Dodatkowy czynnik wyswietlania (tylko gdy model ma skale 1; patrz DISPLAY_FACTOR w Compat.kt). */
    fun dispFactor(pid: String): Double = if (scale(pid) < 1.0) 1.0 else (DISPLAY_FACTOR[normPid(pid)] ?: 1.0)
    val lists: Map<String, List<SetRow>> = mm.getJSONObject("lists").let { l ->
        l.keys().asSequence().associateWith { key ->
            // obwody CO2..CO4: rejestry instancji sa kolejne (baza + n - 1); model ma te same PID-y list dla wszystkich obwodow
            val inst = if (key.substringAfter("|").substringBefore("|") == "OGRZEWANIE") key.substringBefore("|").removePrefix("0x").toInt(16) - 1 else 0
            l.getJSONArray(key).objs().map { r ->
                val od = r.optJSONObject("options")
                val isText = (r.str("label_en") ?: "").startsWith("CH circuit name part1")
                val opts: List<Opt>? = if (isText) null else if (od != null) od.keys().asSequence().map { it.toInt() }.sorted().map { k -> Opt(k, if (od.isNull(k.toString())) (if (k == 0) "Wyłączone" else "Włączone") else od.getString(k.toString())) }.toList()
                else r.optJSONArray("options_dialog")?.strs()?.drop(1)?.mapIndexed { i, s -> Opt(i, s) }
                SetRow(r.str("pid")?.let { normPid(it) }?.let { if (inst > 0) "0x%04X".format(it.removePrefix("0x").toInt(16) + inst) else it }, r.str("label_pl") ?: "", r.optInt("level_min", 0), r.dbl("min", 0.0), r.dbl("max", 0.0), r.dbl("step", 1.0), r.dbl("default", 0.0), opts, r.str("kind") ?: "", r.str("dialog") ?: "", isText)
            }
        }
    }

    fun menuVisible(m: MenuRow, v: Map<String, Double>, level: Int): Boolean =
        m.levelMin <= level && m.cond.all { c -> val x = v[c.pid]; x != null && (if (c.op == ">=") x >= c.v else if (c.op == "!=") x.toInt() != c.v else x.toInt() == c.v) }

    /** Trasa ekranu dla wiersza menu panelu (null = element wbudowany / nieobslugiwany). */
    fun routeOf(m: MenuRow): String? = when (m.target) {
        "KOCIOL" -> "kociol"; "PALNIK" -> "palnik"; "OGRZEWANIE" -> "co" + m.title.last(); "CWU" -> "cwu"; "SOLARY" -> "solary"; "BUFOR" -> "bufor"
        "KASKADA" -> "kaskada"; "MAGAZYN" -> "magazyn"; "ALARMY" -> "alarms"; "INFO" -> "info"; "KONFIGURACJA" -> "config"; "TEST_WYJSC" -> "outtest"
        "STATYSTYKI" -> "stats"; "SIEC" -> "network"; "INTERNET" -> "internet"; else -> null
    }
}
