package pl.tekla.nowa

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch
import kotlin.math.roundToInt

/** Wykresy 5 punktow (RE: listy KOCIOL idx 3 i PALNIK idx 5). */
class ChartDef(val label: String, val help: String, val pids: List<String>)
val CHARTS: Map<String, Pair<Int, ChartDef>> = mapOf(
    "0x00|KOCIOL|inst1" to (3 to ChartDef("Wentylator wspomagający [%]", "Siła wentylatora wyciągowego dla mocy kotła 20–100%.", listOf("0x2268", "0x226E", "0x226F", "0x2275", "0x227A"))),
    "0x0A|PALNIK|inst1" to (5 to ChartDef("Dmuchawa wg mocy [%]", "Siła dmuchawy dla mocy palnika 20–100%.", listOf("0x2261", "0x2262", "0x2263", "0x2264", "0x2265"))))

fun listTitle(key: String, b: Boiler): String = when (val k = key.substringAfter('|').substringBefore('|')) { "KOCIOL" -> "Kocioł"; "PALNIK" -> "Palnik"; "CWU" -> "Ciepła woda"; "SOLARY" -> "Solary"; "BUFOR" -> "Bufor"; "KASKADA" -> "Kaskada"; "MAGAZYN" -> "Magazyn paliwa"; "KONFIGURACJA" -> "Konfiguracja"
    "OGRZEWANIE" -> b.circuitName(key.substringBefore('|').removePrefix("0x").toInt(16)); else -> k }
/** Listy nastaw istniejace w tej instalacji. */
fun activeLists(b: Boiler): List<String> = listOf("0x00|KOCIOL|inst1", "0x0A|PALNIK|inst1") + (1..b.circuits).map { "0x0$it|OGRZEWANIE|inst1" } + listOfNotNull(if (b.hasWater) "0x05|CWU|inst1" else null, if (b.on("0x2107")) "0x07|BUFOR|inst1" else null, if (b.on("0x2108")) "0x06|SOLARY|inst1" else null, if (b.on("0x3525")) "0x09|MAGAZYN|inst1" else null, if (b.on("0x350C")) "0x08|KASKADA|inst1" else null)

fun decimals(b: Boiler, pid: String) = if (b.m.scale(pid) * b.m.dispFactor(pid) < 1.0) 1 else 0
fun cfgRow(c: CfgRow) = SetRow(c.pid, c.label, c.levelMin, c.min, c.max, 1.0, c.def, c.options, if (c.min == 0.0 && c.max == 1.0 && c.options?.firstOrNull()?.label in listOf("Wyłączone", "brak")) "switch" else "")

fun valueText(b: Boiler, r: SetRow, unit: String): String {
    val pid = r.pid ?: return ""; if (r.text) return CoName.decode(CoName.partPids(pid).map { b.raw(it) })?.ifBlank { "bez nazwy" } ?: "…"
    val x = b.n(pid) ?: return "…"
    r.options?.firstOrNull { it.v == Math.round(x).toInt() }?.let { return unitText(it.label, if (it.label.toDoubleOrNull() != null) unit else "") }
    return unitText(num(x * b.m.dispFactor(pid), decimals(b, pid)), unit)
}

@Composable
fun SettingLine(r: SetRow, listKey: String, where: String? = null) {
    val b = boiler; val pid = r.pid ?: return; val (name, unit) = rowName(pid, r.label, listKey); val help = helpFor(pid, listKey); val locked = r.levelMin > b.level; val sub = listOfNotNull(where, help).joinToString("\n").ifEmpty { null }
    val isSwitch = pid != CLEAR_ALARMS && r.kind == "switch" && r.dialog != "radio" && r.min == 0.0 && r.max == 1.0 && r.options.let { o -> o == null || o.none { it.label != "Wyłączone" && it.label != "Włączone" && it.label != "brak" } }
    val value = if (pid == CLEAR_ALARMS) null else valueText(b, r, unit)
    if (locked) Line(name, sub, value, dim = true, end = { Ico(Glyph.Lock, 17.dp, pal.ink3, "Potrzebny PIN") }) { pinSheet(r.levelMin) { editSheet(r, listKey) } }
    else if (isSwitch) Line(name, sub, end = { Toggle(b.i(pid) == 1, b.n(pid) != null && !b.busy(pid)) { b.save(pid, if (it) 1.0 else 0.0, "$name: ${if (it) "włączone" else "wyłączone"}", undo = b.n(pid)) } })
    else Line(name, sub, value, chevron = pid == CLEAR_ALARMS, onClick = { editSheet(r, listKey) })
}

/** "Wyczyść alarmy" to rozkaz kasujacy cala pamiec alarmow kotla, a nie ustawienie wl./wyl. (kociol sam zeruje 0x404E): zawsze z pytaniem, bez "Cofnij". */
const val CLEAR_ALARMS = "0x404E"
private fun clearAlarmsSheet() { Nav.sheet = { close -> val b = boiler
    SheetTitle("Wyczyścić alarmy?", "Skasuje całą pamięć alarmów kotła. Znikną też alarmy aktywne i ich blokady. Tego nie da się cofnąć.")
    Btn("Wyczyść", Modifier.fillMaxWidth(), Look.BAD) { close(); b.save(CLEAR_ALARMS, 1.0, "Alarmy wyczyszczone") }
    Btn("Anuluj", Modifier.fillMaxWidth(), Look.BARE) { close() }
} }

/** Edycja jednej nastawy: znaczenie, wartosc teraz, zakres i wartosc fabryczna w jednym miejscu. */
fun editSheet(r: SetRow, listKey: String) { val pid = r.pid ?: return; if (pid == CLEAR_ALARMS) { clearAlarmsSheet(); return }; Nav.sheet = sheet@{ close ->
    val b = boiler; val (name, unit) = rowName(pid, r.label, listKey); val help = helpFor(pid, listKey); val cur = b.n(pid); Probe(listOf(pid, "0x0004") + if (r.text) CoName.partPids(pid) else emptyList()); val sc = b.m.scale(pid)
    SheetTitle(name, help)
    if (r.text) { val parts = CoName.partPids(pid); val now = CoName.decode(parts.map { b.raw(it) }); var t by remember(now == null) { mutableStateOf(now ?: "") }
        Field("Nazwa, do ${CoName.MAX} znaków", t) { t = CoName.sanitize(it) }; Note("Panel kotła nie zna polskich liter, więc są pomijane.")
        Btn("Zapisz", Modifier.fillMaxWidth(), enabled = now != null && t != now) { val w = CoName.encode(t); Ctl.scope.launch { if (b.put(parts.indices.map { parts[it] to w[it] })) Nav.say("Nazwa zapisana") }; close() }
        return@sheet
    }
    val opts = r.options?.takeIf { o -> !(r.dialog == "slider" && o.all { it.label == it.v.toString() }) }; val f = b.m.factory(r, b.n("0x0004")?.toInt())
    if (opts != null) {
        var sel by remember(cur == null) { mutableStateOf(cur?.let { Math.round(it).toInt() }) }
        Column(Modifier.clip(InnerShape).background(pal.raised.copy(alpha = .55f))) { for (o in opts) Row(Modifier.fillMaxWidth().clickable { sel = o.v }.padding(horizontal = 16.dp, vertical = 14.dp), verticalAlignment = Alignment.CenterVertically) { Text(o.label.replaceFirstChar { it.uppercase() }, Modifier.weight(1f), color = pal.ink, style = if (sel == o.v) T.strong else T.body); if (sel == o.v) Ico(Glyph.Check, 20.dp) } }
        FactoryLine(f?.let { x -> opts.firstOrNull { it.v == Math.round(x.first).toInt() }?.label?.let { it to x.second } }) { sel = Math.round(f!!.first).toInt() }
        Btn("Zapisz", Modifier.fillMaxWidth(), enabled = cur != null && sel != null && sel != Math.round(cur).toInt()) { b.save(pid, sel!!.toDouble(), "$name: ${opts.firstOrNull { it.v == sel }?.label}", undo = cur); close() }
    } else {
        val lo = (r.options?.first()?.v?.toDouble() ?: r.min) * (if (r.options != null) 1.0 else sc); val hi = (r.options?.last()?.v?.toDouble() ?: r.max) * (if (r.options != null) 1.0 else sc); val step = (if (r.options != null) 1.0 else r.step * sc).let { if (it <= 0.0) 1.0 else it }
        var v by remember(cur == null) { mutableStateOf((cur ?: lo).coerceIn(lo, maxOf(lo, hi))) }; val dec = if (step < 1.0) 1 else 0
        Dial(v, lo, hi, step, if (unit.length > 6) "" else unit, pal.ink, cur) { v = it }
        FactoryLine(f?.takeIf { it.first in lo..hi }?.let { unitText(num(it.first, dec), unit) to it.second }) { v = f!!.first }
        Btn(if (cur == null) "Czytam z kotła…" else "Ustaw ${unitText(num(v, dec), if (unit.length > 6) "" else unit)}", Modifier.fillMaxWidth(), enabled = cur != null && Math.abs(v - cur) > step / 10) { b.save(pid, v, "$name: ${unitText(num(v, dec), unit)}", undo = cur); close() }
    }
} }

@Composable
private fun FactoryLine(f: Pair<String, Boolean>?, use: () -> Unit) { if (f != null) Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) { Note((if (f.second) "Fabrycznie dla Twojego kotła: " else "Wartość domyślna sterownika: ") + f.first, modifier = Modifier.weight(1f)); Btn("Wstaw", look = Look.BARE) { use() } } }

@Composable
private fun LevelHead(level: Int, b: Boiler) { if (level > 0) Row(Modifier.padding(start = 6.dp, top = 14.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) { Ico(if (b.level >= level) Glyph.Unlock else Glyph.Lock, 16.dp, pal.ink2); Text("Dla instalatora, poziom $level", color = pal.ink2, style = T.small.copy(fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold)); if (b.level < level) { Spacer(Modifier.weight(1f)); Btn("Podaj PIN", look = Look.BARE) { pinSheet(level) } } } }

@Composable
fun SettingsScreen(key: String) {
    val b = boiler; val rows = b.m.lists[key] ?: emptyList(); val chart = CHARTS[key]
    Probe(rows.flatMap { r -> if (r.text && r.pid != null) CoName.partPids(r.pid) else listOfNotNull(r.pid) })
    val shown = rows.mapIndexedNotNull { i, r -> if (chart?.first == i) null else r.takeIf { it.pid != null && it.label.isNotBlank() && !b.gone(it.pid) } }
    Page(listTitle(key, b)) { for (lv in 0..3) { val g = shown.filter { it.levelMin == lv }; val c = chart?.takeIf { lv == 1 }?.second; if (g.isEmpty() && c == null) continue
        LevelHead(lv, b); LineList(listOfNotNull<@Composable () -> Unit>(c?.let { d -> { Line(splitUnit(d.label).first, d.help, dim = b.level < 1, chevron = b.level >= 1, end = { if (b.level < 1) Ico(Glyph.Lock, 17.dp, pal.ink3) }) { if (b.level < 1) pinSheet(1) { chartSheet(d) } else chartSheet(d) } } }) + g.map { r -> { SettingLine(r, key) } }) } }
}

@Composable
fun ConfigScreen() { val b = boiler; val rows = b.m.config.filter { !b.gone(it.pid) && it.label.isNotBlank() }.map { cfgRow(it) }; Probe(rows.mapNotNull { it.pid })
    Page("Konfiguracja") { Note("Co jest podłączone do kotła. Zmieniaj tylko po przebudowie instalacji.", modifier = Modifier.padding(horizontal = 6.dp)); for (lv in 0..3) { val g = rows.filter { it.levelMin == lv }; if (g.isEmpty()) continue; LevelHead(lv, b); LineList(g.map { r -> { SettingLine(r, "KONFIGURACJA") } }) } } }

/** Wykres 5 punktow: przeciagnij punkt, zapis po zatwierdzeniu. */
fun chartSheet(d: ChartDef) { Nav.sheet = { close -> val b = boiler; Probe(d.pids); val saved = d.pids.map { b.n(it) }; var draft by remember { mutableStateOf<List<Double>?>(null) }; var sel by remember { mutableIntStateOf(2) }; val p = pal; val tm = rememberTextMeasurer(); val fig = figure(17.sp); val lab = T.tiny
    SheetTitle(splitUnit(d.label).first, d.help)
    if (saved.any { it == null }) Note("Czytam z kotła…") else {
        val v = draft ?: saved.map { it!! }; val cur by rememberUpdatedState(v)
        fun set(i: Int, x: Double) { sel = i; draft = cur.mapIndexed { j, o -> if (j == i) x.coerceIn(0.0, 100.0) else o } }
        Canvas(Modifier.fillMaxWidth().height(210.dp).pointerInput(Unit) { fun idx(x: Float) = (x / (size.width / 5f)).toInt().coerceIn(0, 4)
            fun lev(y: Float) = ((size.height - 28.dp.toPx() - y) / (size.height - 62.dp.toPx()) * 100).roundToInt().toDouble()
            var i = 0
            detectDragGestures(onDragStart = { i = idx(it.x); sel = i }) { c, _ -> c.consume(); set(i, lev(c.position.y)) } }.pointerInput(Unit) { detectTapGestures { sel = (it.x / (size.width / 5f)).toInt().coerceIn(0, 4) } }) {
            val sx = size.width / 5; val bot = size.height - 28.dp.toPx(); val top = 34.dp.toPx(); fun Y(x: Double) = (bot - x / 100 * (bot - top)).toFloat()
            fun X(i: Int) = sx * (i + .5f)
            drawLine(p.line, Offset(0f, bot), Offset(size.width, bot), 1.dp.toPx())
            drawPath(Path().apply { v.forEachIndexed { i, x -> if (i == 0) moveTo(X(i), Y(x)) else lineTo(X(i), Y(x)) } }, p.ink, style = Stroke(3.dp.toPx()))
            v.forEachIndexed { i, x -> val c = Offset(X(i), Y(x)); drawCircle(p.ink, (if (i == sel) 12 else 8).dp.toPx(), c); drawCircle(p.surface, 4.dp.toPx(), c); val l = tm.measure("${num(x)}%", fig); drawText(l, p.ink, Offset(c.x - l.size.width / 2, c.y - 36.dp.toPx())); val m = tm.measure("moc ${20 * (i + 1)}", lab); drawText(m, p.ink2, Offset(c.x - m.size.width / 2, bot + 8.dp.toPx())) }
        }
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) { IconBtn(Glyph.Minus, "Mniej", filled = true) { set(sel, v[sel] - 1) }; Text("Moc ${20 * (sel + 1)}%: ${num(v[sel])}%", Modifier.weight(1f), color = p.ink, style = T.body, textAlign = androidx.compose.ui.text.style.TextAlign.Center); IconBtn(Glyph.Plus, "Więcej", filled = true) { set(sel, v[sel] + 1) } }
        val w = v.indices.filter { v[it] != saved[it] }; Btn("Zapisz", Modifier.fillMaxWidth(), enabled = w.isNotEmpty()) { Ctl.scope.launch { if (b.put(w.map { d.pids[it] to v[it] })) Nav.say("Zapisano", undo = { Ctl.scope.launch { if (b.put(w.map { d.pids[it] to saved[it]!! })) Nav.say("Przywrócono") } }) }; close() }
    }
} }

/** Wszystkie nastawy: wyszukiwarka po nazwie, opisie i miejscu, pod nia grupy. */
@Composable
fun SettingsHub() {
    val b = boiler; var q by remember { mutableStateOf(Search.q) }; val lists = activeLists(b)
    Page("Nastawy kotła") {
        SearchField(q) { q = it; Search.q = it }
        if (q.isNotBlank()) SearchResults(q) else {
            LineList(lists.map<String, @Composable () -> Unit> { k -> { Line(listTitle(k, b), LIST_SUB[k.substringAfter('|').substringBefore('|')], icon = listIcon(k), chevron = true, onClick = { Nav.go("set:$k") }) } } + listOf<@Composable () -> Unit>({ Line("Konfiguracja", "Co jest podłączone do kotła", icon = Glyph.Hammer, chevron = true, onClick = { Nav.go("config") }) }))
            Lines({ Line("Poziom dostępu", if (b.level > 0) "Poziom ${b.level} odblokowany na 5 minut" else "Nastawy instalatora są zablokowane", icon = if (b.level > 0) Glyph.Unlock else Glyph.Lock, end = { Text(if (b.level > 0) "Zablokuj" else "Podaj PIN", color = pal.ink, style = T.strong.copy(fontSize = 15.sp)) }) { if (b.level > 0) { BoilerAccess.lock(); Nav.say("Zablokowano") } else pinSheet(0) } })
            BoilerPanelRows()
        }
    }
}
object Search { var q by mutableStateOf("") }
private val LIST_SUB = mapOf("KOCIOL" to "Temperatura, histereza, pompa, cisza nocna", "PALNIK" to "Moc, powietrze, podawanie, czyszczenie", "OGRZEWANIE" to "Krzywa, czujniki, mieszacz", "CWU" to "Temperatury, cyrkulacja, legionella")
fun listIcon(k: String) = when (k.substringAfter('|').substringBefore('|')) { "KOCIOL" -> Glyph.Thermo; "PALNIK" -> Glyph.Flame; "OGRZEWANIE" -> Glyph.Radiator; "CWU" -> Glyph.Drops; "BUFOR" -> Glyph.Buffer; "SOLARY" -> Glyph.Sun; "MAGAZYN" -> Glyph.Store; else -> Glyph.Tune }

@Composable
fun SearchField(q: String, set: (String) -> Unit) = Row(Modifier.fillMaxWidth().clip(InnerShape).background(pal.surface).padding(horizontal = 16.dp).heightIn(min = 54.dp), verticalAlignment = Alignment.CenterVertically) {
    Ico(Glyph.Search, 20.dp, pal.ink2); Spacer(Modifier.width(12.dp))
    Box(Modifier.weight(1f)) { if (q.isEmpty()) Text("Szukaj nastawy, np. histereza", color = pal.ink3, style = T.body); androidx.compose.foundation.text.BasicTextField(q, set, Modifier.fillMaxWidth(), singleLine = true, textStyle = T.body.copy(color = pal.ink), cursorBrush = androidx.compose.ui.graphics.SolidColor(pal.ink)) }
    if (q.isNotEmpty()) IconBtn(Glyph.Close, "Wyczyść", size = 40.dp) { set("") }
}

@Composable
fun SearchResults(q: String) {
    val b = boiler; val all = activeLists(b).flatMap { k -> (b.m.lists[k] ?: emptyList()).filter { it.pid != null && it.label.isNotBlank() && !b.gone(it.pid) }.map { k to it } } + b.m.config.filter { it.label.isNotBlank() && !b.gone(it.pid) }.map { "KONFIGURACJA" to cfgRow(it) }
    val hits = all.filter { (k, r) -> matches(q, rowName(r.pid, r.label, k).first + " " + r.label + " " + (helpFor(r.pid, k) ?: "") + " " + listTitle(if (k == "KONFIGURACJA") "|KONFIGURACJA|" else k, b)) }.take(30)
    Probe(hits.flatMap { (_, r) -> if (r.text) CoName.partPids(r.pid!!) else listOf(r.pid!!) }.take(36))
    if (hits.isEmpty()) Panel { Text("Nie znalazłem „$q”", color = pal.ink, style = T.strong); Note("Spróbuj innego słowa, np. pompa, dmuchawa, lato.") }
    else LineList(hits.map { (k, r) -> { SettingLine(r, k, listTitle(if (k == "KONFIGURACJA") "|KONFIGURACJA|" else k, b)) } })
}

/** Wiersze samego panelu (jezyk, dzwiek alarmu), poziom 1 jak w oryginale. */
@Composable
private fun BoilerPanelRows() {
    val b = boiler; Probe(listOf("0x0003", "0x3506")); Section("Panel kotła")
    LineList(listOfNotNull<@Composable () -> Unit>(
        if (b.gone("0x0003")) null else ({ SettingLine(SetRow("0x0003", "Język panelu", 1, 0.0, 7.0, 1.0, 0.0, PANEL_LANGUAGES.mapIndexed { i, n -> Opt(i, n) }), "") }),
        if (b.gone("0x3506")) null else ({ SettingLine(SetRow("0x3506", "Dźwięk alarmu", 1, 0.0, 1.0, 1.0, 1.0, null, "switch"), "") }),
        { Line("Wi‑Fi panelu kotła", "Sieć, z którą łączy się sam kocioł", dim = b.level < 1, chevron = b.level >= 1, end = { if (b.level < 1) Ico(Glyph.Lock, 17.dp, pal.ink3) }) { if (b.level < 1) pinSheet(1) { Nav.go("internet") } else Nav.go("internet") } }))
}
