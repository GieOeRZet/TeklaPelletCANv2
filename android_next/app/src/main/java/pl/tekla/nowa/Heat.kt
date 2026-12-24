package pl.tekla.nowa

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch
import kotlin.math.abs
import kotlin.math.roundToInt

/** Wykres krzywej grzewczej: na dworze (od cieplej do mroznej) -> woda w grzejnikach. sel != null = punkty mozna przesuwac palcem. */
@Composable
fun CurveChart(pts: List<Pair<Int, Double>>, old: List<Pair<Int, Double>>?, out: Double?, max: Double?, sel: Int?, modifier: Modifier, onEdit: (Int, Double) -> Unit) {
    val p = pal; val tm = rememberTextMeasurer(); val lab = T.tiny; val fig = figure(17.sp); val cur by rememberUpdatedState(pts); val edit by rememberUpdatedState(onEdit)
    val lo = 15f; val hi = 85f; val x0 = 13f; val x1 = -23f
    var m = modifier
    if (sel != null) m = m.pointerInput(Unit) {
        fun near(x: Float) = cur.indices.minByOrNull { abs((cur[it].first - x0) / (x1 - x0) * (size.width - 30.dp.toPx()) + 30.dp.toPx() - x) } ?: 0
        fun deg(y: Float) = (hi - (y - 10.dp.toPx()) / (size.height - 34.dp.toPx()) * (hi - lo)).roundToInt().toDouble().coerceIn(Curve.MIN, Curve.MAX)
        var i = 0; detectDragGestures(onDragStart = { i = near(it.x); edit(i, deg(it.y)) }) { c, _ -> c.consume(); edit(i, deg(c.position.y)) }
    }.pointerInput(Unit) { detectTapGestures { o -> val i = cur.indices.minByOrNull { abs((cur[it].first - x0) / (x1 - x0) * (size.width - 30.dp.toPx()) + 30.dp.toPx() - o.x) } ?: 0; edit(i, cur[i].second) } }
    Canvas(m) {
        val top = 10.dp.toPx(); val bot = size.height - 24.dp.toPx(); val left = 30.dp.toPx(); fun X(t: Double) = (left + (t - x0) / (x1 - x0) * (size.width - left)).toFloat()
        fun Y(w: Double) = (bot - (w - lo) / (hi - lo) * (bot - top)).toFloat()
        for (w in listOf(20, 40, 60, 80)) { drawLine(p.line.copy(alpha = .7f), Offset(left, Y(w.toDouble())), Offset(size.width, Y(w.toDouble())), 1.dp.toPx()); drawText(tm.measure("$w°", lab), p.ink3, Offset(0f, Y(w.toDouble()) - 9.dp.toPx())) }
        for ((t, _) in Curve.BASE) { val l = tm.measure("${deg(t.toDouble())}", lab); drawText(l, p.ink2, Offset(X(t.toDouble()) - l.size.width / 2, bot + 6.dp.toPx())) }
        fun line(q: List<Pair<Int, Double>>) = Path().apply { val a = 13.0; moveTo(X(a), Y(Curve.at(a, q))); for (r in q.reversed()) lineTo(X(r.first.toDouble()), Y(r.second)); lineTo(X(-23.0), Y(Curve.at(-23.0, q))) }
        if (max != null && max < 80) drawLine(p.bad.copy(alpha = .6f), Offset(left, Y(max)), Offset(size.width, Y(max)), 1.5.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(12f, 10f)))
        if (old != null && old.size > 1) drawPath(line(old), p.ink3.copy(alpha = .7f), style = Stroke(2.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(10f, 10f))))
        if (pts.size > 1) {
            drawPath(line(pts), p.ember, style = Stroke(3.5.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round))
            for ((i, q) in pts.withIndex()) { val c = Offset(X(q.first.toDouble()), Y(q.second)); if (sel != null) { drawCircle(p.ember, (if (i == sel) 12 else 9).dp.toPx(), c); drawCircle(if (i == sel) p.ink else p.surface, 4.5.dp.toPx(), c); val l = tm.measure("${deg(q.second)}", fig); drawText(l, p.ink, Offset((c.x - l.size.width / 2).coerceIn(0f, size.width - l.size.width), c.y - 36.dp.toPx())) } else drawCircle(p.ember, 4.dp.toPx(), c) }
            if (out != null && out <= 13 && out >= -23) { val y = Curve.at(out, pts).coerceAtMost(max ?: 90.0); val c = Offset(X(out), Y(y)); drawLine(p.ink, Offset(c.x, bot), c, 1.5.dp.toPx(), StrokeCap.Round, PathEffect.dashPathEffect(floatArrayOf(6f, 8f))); drawCircle(p.ink, 6.dp.toPx(), c); if (sel == null) { val l = tm.measure("teraz ${deg(y)}", fig); drawText(l, p.ink, Offset((c.x + 10.dp.toPx()).coerceAtMost(size.width - l.size.width), c.y + 6.dp.toPx())) } }
        }
    }
}

@Composable
fun HeatScreen(k: Int) {
    val b = boiler; val (day, hour) = nowDayHour(); val by = heatBy(k, b.get); val pid = co("0x2064", k); val mode = b.i(pid); val name = b.circuitName(k)
    fun c(base: String) = co(base, k)
    Probe(listOf("0x22A1", "0x2142", "0x22D5", "0x2146", "0x2032", "0x2048", "0x22E5", "0x22AD", "0x22F1", "0x2301", "0x2016", "0x22A5", "0x2315", "0x22B1").map { c(it) } + Curve.pids(k).map { it.second } + b.m.circuits.first { it.id == "co$k" }.pids)
    Page(name) {
        Panel {
            Row(verticalAlignment = Alignment.Bottom) {
                val room = if (by == HeatBy.ROOM) b.n(c("0x2016")) else null; val water = b.n(c("0x4001"))
                Column(Modifier.weight(1f)) { Text(if (room != null) "${deg(room, 1)}" else "${deg(water)}", color = pal.ink, style = figure(58.sp)); Note(if (room != null) "w pokoju, woda w grzejnikach ${deg(water)}" else "woda w grzejnikach" + (b.n(c("0x22AD"))?.takeIf { it > 7 }?.let { ", ma być ${deg(it)}" } ?: "")) }
                Btn("Cieplej / chłodniej", look = Look.SOFT) { warmSheet(b, k) }
            }
            Spacer(Modifier.height(16.dp)); Segments(MODES, mode, b.busy(pid)) { setMode(b, pid, name, it) }
            Spacer(Modifier.height(12.dp)); Note(explainHeat(b, k, mode, modeNow(b, "co$k", mode, day, hour)))
        }
        if (mode != 0) FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Lamp(if (b.on(c("0x2299"))) "Pompa pracuje" else "Pompa stoi", b.on(c("0x2299")))
            when (b.i(c("0x22B9"))) { 1 -> Lamp("Mieszacz się zamyka", true, pal.water); 2 -> Lamp("Mieszacz się otwiera", true) }
            if (b.i(c("0x22A1")) == 4) b.i(c("0x2301"))?.let { Lamp(if (it == 1) "Termostat zwarty" else "Termostat rozwarty", it == 1) }
            b.i(c("0x22FD"))?.let { b.m.statusTables["ch"]?.getOrNull(it) }?.takeIf { it.isNotBlank() }?.let { Lamp(it, it == "Grzanie") }
        }
        PlanRow("co$k", mode)
        if (by == HeatBy.CURVE) CurveEditor(k)
        Section("Skąd kocioł wie, ile grzać"); HeatSourceCard(k)
        Lines({ Line("Wszystkie nastawy obiegu", "Histereza, czujniki, mieszacz, limity", icon = Glyph.Tune, chevron = true) { Nav.go("set:0x%02X|OGRZEWANIE|inst1".format(k)) } })
    }
}

/** Objasnienie trybu z prawdziwymi liczbami z kotla. */
fun explainHeat(b: Boiler, k: Int, mode: Int?, now: String): String {
    val low = b.n(co("0x22E5", k)); val by = heatBy(k, b.get)
    val sensor = b.i(co("0x22A1", k)) ?: 0; val always = b.on(co("0x22F1", k))
    // RE (ESTYMA_RE, regula termostatu): bez czujnika pokojowego Eko = brak zapotrzebowania (chyba ze stala pompa); typ 4: grzanie wlacza styk termostatu
    val eco = when { by == HeatBy.ROOM && sensor in listOf(1, 2, 3, 5) -> "Eko trzyma ${deg(b.n(co("0x2048", k)), 1)} w pokoju."; sensor == 4 -> "Grzanie włącza termostat. W Eko woda jest chłodniejsza o ${deg(low)}."
        always -> "W Eko woda jest chłodniejsza o ${deg(low)}."; else -> "Bez czujnika w pokoju Eko oznacza, że grzejniki stoją." }
    return when (mode) { 0 -> "Ten obieg nie grzeje."; 1 -> eco; 3 -> if (by == HeatBy.ROOM) "Trzyma ${deg(b.n(co("0x2032", k)), 1)} w pokoju przez całą dobę." else "Pełna temperatura wody przez całą dobę."; 2 -> "$now. $eco"; else -> "" }
}

@Composable
fun PlanRow(id: String, mode: Int?) {
    val b = boiler; val c = b.m.circuits.firstOrNull { it.id == id } ?: return; val day = Plan.today(); val mask = b.raw(c.pids[day])?.toInt()
    Panel(onClick = { Nav.openPlan(id) }) {
        Row(verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text("Plan na dziś", color = pal.ink, style = T.strong); Note(if (mask == null) "Czytam plan z kotła…" else Plan.text(mask) + if (mode != 2 && mode != null) " (plan nie działa, wybrano: ${modeName(mode)})" else "") }; Ico(Glyph.Next, 18.dp, pal.ink3) }
        if (mask != null) { Spacer(Modifier.height(12.dp)); DayStrip(mask, Modifier.fillMaxWidth().height(20.dp), if (id == "cwu") pal.water else pal.ember, java.util.Calendar.getInstance().get(java.util.Calendar.HOUR_OF_DAY)) }
    }
}

@Composable
private fun CurveEditor(k: Int) {
    val b = boiler; val pids = Curve.pids(k).filter { !b.gone(it.second) }; val saved = Curve.points(k, b.get); val scope = Ctl.scope
    var draft by remember(k) { mutableStateOf<List<Pair<Int, Double>>?>(null) }; var sel by remember { mutableIntStateOf(1) }
    Panel {
        Text("Temperatura wody wg pogody", color = pal.ink, style = T.strong); Note("Przesuń punkt palcem. Na dole jest temperatura na dworze.")
        Spacer(Modifier.height(10.dp))
        if (saved.size < pids.size || saved.size < 2) Note("Czytam krzywą z kotła…") else {
            val pts = draft ?: saved
            CurveChart(pts, if (draft != null) saved else null, b.n("0x3721") ?: b.n("0x215F"), b.n(co("0x22D5", k)), sel, Modifier.fillMaxWidth().height(230.dp)) { i, v -> sel = i; if (pts[i].second != v) draft = pts.mapIndexed { j, q -> if (j == i) q.first to v else q } }
            val i = sel.coerceIn(0, pts.lastIndex); fun nudge(d: Int) { draft = pts.mapIndexed { j, q -> if (j == i) q.first to (q.second + d).coerceIn(Curve.MIN, Curve.MAX) else q } }
            Row(Modifier.fillMaxWidth().padding(top = 6.dp), verticalAlignment = Alignment.CenterVertically) { IconBtn(Glyph.Minus, "Mniej", filled = true) { nudge(-1) }; Text("Przy ${deg(pts[i].first.toDouble())} woda ${deg(pts[i].second)}", Modifier.weight(1f), color = pal.ink, style = T.body, textAlign = androidx.compose.ui.text.style.TextAlign.Center); IconBtn(Glyph.Plus, "Więcej", filled = true) { nudge(1) } }
            val d = draft; if (d != null && d != saved) Row(Modifier.padding(top = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Btn("Odrzuć", Modifier.weight(1f), Look.SOFT) { draft = null }
                Btn("Zapisz krzywą", Modifier.weight(1.4f)) { val map = pids.toMap(); scope.launch { if (b.put(d.filterIndexed { j, q -> q.second != saved[j].second }.map { map[it.first]!! to it.second })) { Nav.say("Krzywa zapisana", undo = { scope.launch { if (b.put(saved.map { map[it.first]!! to it.second })) Nav.say("Przywrócono") } }); draft = null } } }
            }
        }
    }
}

@Composable
private fun HeatSourceCard(k: Int) {
    val b = boiler; val pm = co("0x2142", k); val room = hasRoomSensor(k, b.get)
    Panel {
        Segments(listOf(Seg(1, "Z pogody"), Seg(0, "Ustawiam sam")), b.i(pm), b.busy(pm)) { b.save(pm, it.toDouble(), if (it == 1) "Woda wg pogody" else "Stała temperatura wody", undo = b.n(pm)) }
        Spacer(Modifier.height(10.dp)); Note(if (b.i(pm) == 0) "Woda w grzejnikach ma zawsze ${deg(b.n(co("0x2146", k)))}, niezależnie od pogody." else "Im zimniej na dworze, tym cieplejsza woda w grzejnikach. Wartości bierze z krzywej.")
        if (room) { Spacer(Modifier.height(6.dp)); Note("Czujnik pokojowy dodatkowo koryguje temperaturę wody.") }
        val ps = co("0x2315", k); if (b.n(ps) != null) { Spacer(Modifier.height(8.dp)); Row(verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text("Samo wyłącza się latem", color = pal.ink, style = T.body); b.n("0x372A")?.let { Note("Gdy średnia temperatura na dworze osiągnie ${deg(it)}.") } }; Toggle(b.i(ps) == 1, !b.busy(ps)) { b.save(ps, if (it) 1.0 else 0.0, if (it) "Automatyczne lato włączone" else "Automatyczne lato wyłączone", undo = b.n(ps)) } }; Probe(listOf("0x372A")) }
    }
}

@Composable
fun WaterScreen() {
    val b = boiler; val (day, hour) = nowDayHour(); val mode = b.i("0x2014"); val cwu = b.m.circuits.first { it.id == "cwu" }
    Probe(listOf("0x2010", "0x2012", "0x2210", "0x2212", "0x2297", "0x300D", "0x201C", "0x374B", "0x374C") + cwu.pids)
    Page("Ciepła woda") {
        Panel {
            Row(verticalAlignment = Alignment.Bottom) { Column(Modifier.weight(1f)) { Text("${deg(b.n("0x2110"), 1)}", color = pal.ink, style = figure(58.sp)); Note("w zasobniku, ma być ${deg(b.n("0x201A"))}") }; Btn("Temperatury", look = Look.SOFT) { waterSheet(b) } }
            Spacer(Modifier.height(16.dp)); Segments(MODES, mode, b.busy("0x2014")) { setMode(b, "0x2014", "Ciepła woda", it) }
            Spacer(Modifier.height(12.dp)); Note(when (mode) { 0 -> "Woda nie jest podgrzewana."; 1 -> "Trzyma ${deg(b.n("0x2012"))} całą dobę."; 3 -> "Trzyma ${deg(b.n("0x2010"))} całą dobę."; 2 -> modeNow(b, "cwu", 2, day, hour) + ". Komfort ${deg(b.n("0x2010"))}, Eko ${deg(b.n("0x2012"))}."; else -> "" })
            if (!b.gone("0x2210")) { Spacer(Modifier.height(14.dp)); HeatNow(Modifier.fillMaxWidth()) }
        }
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Lamp(if (b.on("0x2278")) "Pompa grzeje zasobnik" else "Pompa stoi", b.on("0x2278"), pal.water); if (b.n("0x3749") != null) Lamp(if (b.on("0x3749")) "Cyrkulacja pracuje" else "Cyrkulacja stoi", b.on("0x3749"), pal.water) }
        PlanRow("cwu", mode)
        val rows = listOfNotNull<@Composable () -> Unit>(
            if (b.gone("0x300D")) null else ({ SwitchLine("Najpierw woda, potem dom", "Gdy grzeje się woda, pompy ogrzewania stają.", "0x300D") }),
            if (b.gone("0x2297")) null else ({ SwitchLine("Ochrona przed legionellą", "We wtorek o 1:00 podgrzewa wodę do ${deg(b.n("0x201C"))}. Uważaj na oparzenie.", "0x2297") }),
            { Line("Wszystkie nastawy wody", "Histereza, cyrkulacja, limity", icon = Glyph.Tune, chevron = true) { Nav.go("set:0x05|CWU|inst1") } })
        LineList(rows)
    }
}

@Composable
fun SwitchLine(title: String, sub: String?, pid: String) { val b = boiler; Line(title, sub, end = { Toggle(b.i(pid) == 1, b.n(pid) != null && !b.busy(pid)) { b.save(pid, if (it) 1.0 else 0.0, title + if (it) ": włączone" else ": wyłączone", undo = b.n(pid)) } }) }

/** Bufor: gora i dol, energia wg wzoru panelu (RE, MEASURED). */
@Composable
fun BufferScreen() {
    val b = boiler; Probe(listOf("0x3171", "0x3172", "0x3173", "0x3174", "0x2281", "0x2115", "0x2280", "0x2211"))
    Page("Bufor") {
        Panel { Row { Stat("${deg(b.n("0x2112"), 1)}", "na górze", Modifier.weight(1f)); Stat("${deg(b.n("0x2113"), 1)}", "na dole", Modifier.weight(1f)); bufferEnergy(b)?.let { Stat("$it%", "naładowania", Modifier.weight(1f)) } }
            Spacer(Modifier.height(10.dp)); Note("Ładowanie: góra ma mieć ${deg(b.n("0x2280"))}, dół najwyżej ${deg(b.n("0x2115"))}.") }
        val extra = BUFFER_T_PIDS.mapIndexedNotNull { i, p -> b.n(p)?.let { i + 1 to it } }
        if (extra.isNotEmpty()) LineList(extra.map { (i, t) -> { Line("Czujnik T$i", value = "${deg(t, 1)}") } })
        Lines({ Line("Nastawy bufora", icon = Glyph.Tune, chevron = true) { Nav.go("set:0x07|BUFOR|inst1") } })
    }
}
/** "%" bufora: srednia z pieciu temperatur miedzy Tmin (0x2281) i Tmax (0x2115), obcieta do 0..100. Bez kompletu - wartosc z kotla. */
fun bufferEnergy(b: Boiler): Int? {
    val own = b.n("0x3174")?.toInt(); val f = b.m.bufferFormula ?: return own; val lo = b.n(f.second) ?: return own; val hi = b.n(f.third) ?: return own; if (hi <= lo) return own
    val ts = f.first.map { b.n(it) ?: return own }; return Math.floor((100 * ts.sumOf { (it - lo) / (hi - lo) } / ts.size).coerceIn(0.0, 100.0)).toInt()
}

@Composable
fun Stat(v: String, label: String, modifier: Modifier = Modifier, size: Int = 30) = Column(modifier) { Text(v, color = pal.ink, style = figure(size.sp), maxLines = 1); Text(label, color = pal.ink2, style = T.tiny) }

/** Solary, dodatkowy magazyn i kaskada: odczyty wg modelu panelu. */
@Composable
fun UnitScreen(id: String) {
    val b = boiler; val s = b.m.screens[id] ?: return
    Probe(s.kv.map { it.pid } + listOf("0x3529", "0x351A", "0x3519", "0x200A", "0x200B", "0x200C"))
    Page(s.title) {
        if (id == "solary") Panel { Row { Stat("${deg(b.n("0x2109"), 1)}", "kolektor", Modifier.weight(1f)); Stat(b.m.statusTables["solar"]?.getOrNull(b.i("0x3120") ?: -1) ?: "–", "stan", Modifier.weight(1.4f)) } }
        val slaves = if (id == "kaskada") (1..(b.i("0x351A") ?: 0).coerceIn(0, 3)).map { n -> val x = b.n(pidPlus("0x200A", n - 1)); "Kocioł $n, temperatura" to (x?.let { "${deg(it, 1)}" } ?: "brak danych") } else emptyList()
        val rows = s.kv.filter { !b.gone(it.pid) && (it.pid != "0x352A" || b.on("0x3529")) }.map { kv -> val x = b.n(kv.pid); kv.label to when { x == null -> "–"; id == "magazyn" -> if (x != 0.0) (if (kv.pid == "0x3524" || kv.pid == "0x352A") "aktywny" else "pracuje") else (if (kv.pid == "0x3524" || kv.pid == "0x352A") "nieaktywny" else "stoi"); else -> unitText(num(x, kv.dec), kv.unit) } } + slaves
        LineList(rows.map { (l, v) -> { Line(l, value = v) } })
        Lines({ Line("Nastawy", icon = Glyph.Tune, chevron = true) { Nav.go("set:${s.list}") } })
    }
}
