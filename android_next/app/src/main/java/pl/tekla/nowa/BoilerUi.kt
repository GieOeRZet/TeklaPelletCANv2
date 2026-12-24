package pl.tekla.nowa

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlin.math.roundToInt

/** Przebieg temperatury kotla z czasu, gdy aplikacja byla otwarta (co 15 s, do 3 h). Bez zmyslonych punktow. */
object Trend {
    class P(val t: Long, val temp: Double, val burn: Boolean)
    val points = mutableStateListOf<P>()
    suspend fun run(src: DataSource) {
        points.clear()
        if (Ctl.freeze) { val now = System.currentTimeMillis(); for (i in 0..120) { val q = i / 120.0; val burn = (q * 3 % 1) < .55; points += P(now - ((1 - q) * 7200_000).toLong(), 56 + 5 * kotlin.math.sin(q * 6.28 * 3 - .8) , burn) }; return }
        while (true) { if (src.connected.value) src.values.value["0x2001"]?.let { points += P(System.currentTimeMillis(), it, (src.values.value["0x2007"] ?: 0.0).toInt() in 1..5) }; while (points.size > 720) points.removeAt(0); delay(if (src.isDemo) 3000 else 15_000) }
    }
}

@Composable
fun BoilerScreen() {
    val b = boiler; val st = b.i("0x2007") ?: 0; val t = b.n("0x2001"); val set = boilerSet(b.get); val on = b.n("0x2005") != 0.0
    Probe(listOf("0x2208", "0x2291", "0x3715", "0x2120", "0x2123", "0x2119", "0x3606", "0x299D", "0x3629"))
    TabPage("Kocioł") {
        Panel {
            Row(verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text("${num(t, 1)}°", color = pal.ink, style = figure(58.sp)); Note(if (on) "zadane ${num(set)}°" else "kocioł wyłączony") }
                Btn(if (on) "Praca" else "Włącz", look = if (on) Look.SOFT else Look.MAIN, icon = Glyph.Power) { powerSheet(b) } }
            if (t != null && set != null) { Spacer(Modifier.height(18.dp)); Scale(t, set, b.n("0x2208"), b.n("0x2291")) }
        }
        Panel { Phases(st); Spacer(Modifier.height(6.dp)); Note(phaseText(st, b)) }
        Panel {
            Row { Stat("${num(b.n("0x4005"))}%", "moc", Modifier.weight(1f)); Stat("${num(b.n("0x3706"), 1)} kW", "teraz", Modifier.weight(1.2f)); Stat("${num(b.n("0x3710"), 1)} kg/h", "pelet", Modifier.weight(1.3f)) }
            Spacer(Modifier.height(16.dp))
            val extra = listOfNotNull("${num(b.n("0x2250"))}" to "jasność płomienia", "${num(b.n("0x226C"), 1)}°" to "palnik", if (b.on("0x350A")) "${num(b.n("0x4000"), 1)}°" to "powrót" else null, if (b.on("0x350D")) "${num(b.n("0x3333"))} mbar" to "ciśnienie" else null,
                if (b.on("0x2123")) "${num(b.n("0x2120")?.div(100), 1)}%" to "tlen" else null, if (b.i("0x3606") == 2) "${num(b.n("0x2119"))}°" to "spaliny" else null, if (b.on("0x299D")) num(b.n("0x299C")) to "obroty" else null, if (b.on("0x3629")) "${num(b.n("0x3628"))} kWh" to "energia" else null)
            for (row in extra.chunked(3)) { Row(Modifier.padding(bottom = 10.dp)) { for ((v, l) in row) Stat(v, l, Modifier.weight(1f), 21); repeat(3 - row.size) { Spacer(Modifier.weight(1f)) } } }
        }
        Section("Co teraz pracuje")
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            for ((l, p) in listOf("Dmuchawa" to "0x2254", "Podajnik zasobnika" to "0x2251", "Podajnik palnika" to "0x2252", "Zapalarka" to "0x2253", "Ruszt" to "0x2276", "Pompa kotła" to "0x2277", "Wymiennik" to "0x216A")) if (b.n(p) != null && !b.gone(p)) Lamp(l, b.on(p))
            when (b.i("0x216F")) { 1 -> Lamp("Mieszacz powrotu się zamyka", true, pal.water); 2 -> Lamp("Mieszacz powrotu się otwiera", true) }
        }
        if (Trend.points.size >= 8) { Section("Temperatura kotła"); Panel { TrendChart(Trend.points.toList(), set) } }
        Section("Ustawienia")
        Lines({ Line("Kocioł", "Temperatura, histereza, pompa", icon = Glyph.Thermo, chevron = true) { Nav.go("set:0x00|KOCIOL|inst1") } }, { Line("Palnik", "Moc, powietrze, podawanie", icon = Glyph.Flame, chevron = true) { Nav.go("set:0x0A|PALNIK|inst1") } })
    }
}

/** Skala temperatury kotla: gdzie jest teraz, gdzie palnik ruszy i gdzie zgasnie (progi z RE: zadana − histereza zalaczenia, zadana + histereza wylaczenia). */
@Composable
private fun Scale(t: Double, set: Double, hOn: Double?, hOff: Double?) {
    val p = pal; val tm = rememberTextMeasurer(); val lab = T.tiny; val lo = 20f; val hi = 90f; val start = hOn?.let { set - it }; val stop = hOff?.let { set + it }
    Column(Modifier.semantics { contentDescription = "Temperatura ${num(t)} stopni" }) {
        Canvas(Modifier.fillMaxWidth().height(50.dp)) {
            fun X(v: Double) = ((v - lo) / (hi - lo)).toFloat().coerceIn(0f, 1f) * size.width; val y = 14.dp.toPx(); val bar = 12.dp.toPx()
            drawRoundRect(p.raised, Offset(0f, y), Size(size.width, bar), CornerRadius(bar)); drawRoundRect(Brush.horizontalGradient(listOf(p.heat(20.0), p.heat(45.0), p.heat(65.0)), 0f, X(65.0)), Offset(0f, y), Size(X(t), bar), CornerRadius(bar))
            for ((v, l) in listOfNotNull(start?.let { it to "ruszy ${num(it)}°" }, stop?.let { it to "zgaśnie ${num(it)}°" })) { drawLine(p.ink, Offset(X(v), y - 5.dp.toPx()), Offset(X(v), y + bar + 5.dp.toPx()), 2.dp.toPx(), StrokeCap.Round)
                val m = tm.measure(l, lab); val left = v == start; drawText(m, p.ink2, Offset((if (left) X(v) - m.size.width + 4.dp.toPx() else X(v) - 4.dp.toPx()).coerceIn(0f, size.width - m.size.width), y + bar + 7.dp.toPx())) }
            drawCircle(p.surface, 11.dp.toPx(), Offset(X(t), y + bar / 2)); drawCircle(p.heat(t), 8.dp.toPx(), Offset(X(t), y + bar / 2))
        }
    }
}

private val STEPS = listOf(listOf(7) to "Czyści", listOf(1) to "Rozpala", listOf(2) to "Rozżarza", listOf(3, 4, 5, 8) to "Grzeje", listOf(6) to "Wygasza")
@Composable
private fun Phases(st: Int) {
    val cur = STEPS.indexOfFirst { st in it.first }
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(5.dp)) { STEPS.forEachIndexed { i, (_, l) -> val on = i == cur
        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) { Box(Modifier.fillMaxWidth().height(8.dp).clip(CircleShape).background(if (on) pal.ember else if (cur > i) pal.ember.copy(alpha = .35f) else pal.raised)); Spacer(Modifier.height(7.dp)); Text(l, color = if (on) pal.ink else pal.ink3, style = T.tiny, textAlign = TextAlign.Center, maxLines = 1) } } }
}
private fun phaseText(st: Int, b: Boiler): String = when (st) {
    0, 9 -> if (b.n("0x2005") == 0.0) "Kocioł jest wyłączony." else "Palnik stoi i czeka, aż temperatura spadnie."
    7 -> "Oczyszcza palenisko przed rozpaleniem."; 1 -> "Zapalarka rozpala dawkę peletu. Sterownik próbuje do 3 razy, potem zgłasza alarm."; 2 -> "Płomień już jest. Palnik zwiększa żar przed normalną pracą."
    3, 4, 5 -> "Palnik dobiera moc do potrzeb." + (b.n("0x3711")?.takeIf { it > 0 }?.let { " Czyszczenie za ${if (it >= 60) "${(it / 60).toInt()} h ${(it % 60).toInt()} min" else "${num(it)} min"} pracy." } ?: ""); 8 -> "Chwilowa przerwa z podtrzymaniem żaru."; 6 -> "Dopala resztę paliwa i chłodzi palenisko."
    10 -> "Palnik zatrzymał alarm. Zobacz listę alarmów."; else -> "Czytam stan palnika…"
}

@Composable
private fun TrendChart(pts: List<Trend.P>, set: Double?) {
    val p = pal; val tm = rememberTextMeasurer(); val lab = T.tiny; val t0 = pts.first().t; val span = (pts.last().t - t0).coerceAtLeast(1); val lo = Math.floor((pts.minOf { it.temp } - 2) / 5) * 5; val hi = Math.ceil((pts.maxOf { it.temp } + 2) / 5) * 5
    Canvas(Modifier.fillMaxWidth().height(150.dp).semantics { contentDescription = "Wykres temperatury kotła od ${num(pts.minOf { it.temp })} do ${num(pts.maxOf { it.temp })} stopni" }) {
        val l = 30.dp.toPx(); val bot = size.height - 20.dp.toPx(); fun X(t: Long) = l + (t - t0).toFloat() / span * (size.width - l); fun Y(v: Double) = (bot - (v - lo) / (hi - lo) * (bot - 8.dp.toPx())).toFloat()
        for (v in listOf(lo, (lo + hi) / 2, hi)) { drawLine(p.line.copy(alpha = .6f), Offset(l, Y(v)), Offset(size.width, Y(v)), 1.dp.toPx()); drawText(tm.measure("${num(v)}°", lab), p.ink3, Offset(0f, Y(v) - 8.dp.toPx())) }
        for (i in 1 until pts.size) if (pts[i].burn) drawLine(p.ember.copy(alpha = .8f), Offset(X(pts[i - 1].t), bot + 4.dp.toPx()), Offset(X(pts[i].t), bot + 4.dp.toPx()), 4.dp.toPx())
        if (set != null && set in lo..hi) drawLine(p.ink3, Offset(l, Y(set)), Offset(size.width, Y(set)), 1.5.dp.toPx(), pathEffect = androidx.compose.ui.graphics.PathEffect.dashPathEffect(floatArrayOf(10f, 10f)))
        drawPath(Path().apply { pts.forEachIndexed { i, q -> if (i == 0) moveTo(X(q.t), Y(q.temp)) else lineTo(X(q.t), Y(q.temp)) } }, p.ink, style = Stroke(2.5.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round))
    }
    val min = (span / 60000.0).roundToInt(); Note("Ostatnie ${if (min >= 60) "${min / 60} h ${min % 60} min" else "$min min"}. Pomarańczowy pasek: palnik pracował.")
}
