package pl.tekla.nowa

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.util.Calendar

val MODES = listOf(Seg(1, "Eko", Glyph.Leaf), Seg(2, "Plan", Glyph.Plan), Seg(3, "Komfort", Glyph.Comfort), Seg(0, "Wyłącz", Glyph.Power))
fun modeName(v: Int?) = when (v) { 0 -> "wyłączone"; 1 -> "Eko"; 2 -> "wg planu"; 3 -> "Komfort"; else -> "–" }
fun kinds(b: Boiler): List<Int> = (1..b.circuits).toList()

/** Godzina telefonu odswiezana co pol minuty. */
@Composable
fun nowDayHour(): Pair<Int, Int> { var c by remember { mutableStateOf(Calendar.getInstance()) }; LaunchedEffect(Unit) { while (true) { delay(30_000); c = Calendar.getInstance() } }; return Plan.today(c) to c.get(Calendar.HOUR_OF_DAY) }

/** Co znaczy teraz wybrany tryb obiegu: "Komfort do 22:00". */
fun modeNow(b: Boiler, id: String, mode: Int?, day: Int, hour: Int): String {
    if (mode != 2) return when (mode) { 0 -> "Wyłączone"; 1 -> "Eko na stałe"; 3 -> "Komfort na stałe"; else -> if (b.connected) "Czytam…" else "Brak odczytu" }
    val masks = b.m.circuits.firstOrNull { it.id == id }?.pids?.map { b.raw(it)?.toInt() } ?: return "Wg planu"
    if (masks.any { it == null }) return "Wg planu"
    val ms = masks.map { it!! }; val now = if (Plan.on(ms[day], hour)) "Komfort" else "Eko"
    return Plan.untilText(ms, day, hour)?.let { "$now $it" } ?: "$now cały czas"
}

@Composable
fun HomeScreen() {
    val b = boiler; val (day, hour) = nowDayHour()
    val n = b.circuits
    Probe(kinds(b).flatMap { k -> listOf("0x22A1", "0x2142", "0x22D5", "0x2146", "0x2032", "0x2048", "0x22E5").map { co(it, k) } + Curve.pids(k).map { it.second } + CoName.partPids(co("0x2321", k)) })
    Probe(listOf("0x3602", "0x3604", "0x2210", "0x2010", "0x2012") + kinds(b).map { co("0x2016", it) } + (if (b.hasWater) b.m.circuits.first { it.id == "cwu" }.pids else emptyList()))
    Probe(kinds(b).flatMap { k -> b.m.circuits.first { it.id == "co$k" }.pids })
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val tall = maxHeight
        Column(Modifier.fillMaxSize().statusBarsPadding().verticalScroll(rememberScrollState()).padding(horizontal = 14.dp).padding(bottom = 10.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            val s = story(b.get, b.connected)
            Row(Modifier.fillMaxWidth().padding(start = 6.dp, top = 8.dp), verticalAlignment = Alignment.Top) {
                Column(Modifier.weight(1f)) {
                    Text(s.title, color = if (s.tone == Tone.BAD) pal.bad else pal.ink, style = T.head, maxLines = 2)
                    Spacer(Modifier.height(3.dp)); Note(if (!b.connected && b.n("0x2001") != null) "Moduł offline. Widzisz ostatnie znane wartości." else s.sub, if (b.connected) pal.ink2 else pal.warn)
                }
                IconBtn(Glyph.Power, "Włącz lub wyłącz kocioł", filled = true) { powerSheet(b) }
            }
            b.alarm?.let { a -> AlarmBanner(a) }
            if (!b.connected) Notice("Bez połączenia nic nie zmienisz.", Glyph.Module, pal.warn, "Sprawdź") { Nav.go("module") }
            if (b.src.isDemo) Notice("To są dane przykładowe.", Glyph.Module, pal.water, "Połącz z kotłem") { Nav.go("connect") }
            House((tall - (if (b.src.isDemo) 536.dp else 470.dp)).coerceIn(262.dp, 350.dp), Modifier.padding(vertical = 2.dp))
            FuelStrip()
            for (k in 1..n) HeatCard(k, day, hour)
            if (b.hasWater) WaterCard(day, hour)
        }
    }
}

@Composable
fun AlarmBanner(a: AlarmRow) { val b = boiler
    Row(Modifier.fillMaxWidth().clip(PanelShape).background(pal.bad.copy(alpha = .16f)).clickable { Nav.go("alarms") }.padding(start = 16.dp, end = 8.dp, top = 8.dp, bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        Ico(Glyph.Alert, 24.dp, pal.bad); Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) { Text(a.text.ifBlank { "Alarm ${a.code}" }, color = pal.ink, style = T.strong, maxLines = 2, overflow = TextOverflow.Ellipsis); Note((if (a.active) "Trwa" else "Minął, czeka na potwierdzenie") + (boilerTime(a.ts)?.let { ", $it" } ?: "")) }
        if (a.unconfirmed) Btn("Potwierdź", look = Look.BARE) { ackAlarm(b, a) } else Ico(Glyph.Next, 18.dp, pal.ink3)
    }
}

/** Pelet: pasek poziomu i prognoza, gdy jest z czego ja policzyc. */
@Composable
private fun FuelStrip() {
    val b = boiler; val kg = b.n("0x3601") ?: return; val cap = (b.n("0x3600") ?: 0.0).let { if (it > 0) it else 135.0 }
    val reserve = FuelRe.reserve(b.n("0x3602"), kg, b.n("0x3603")); val day = rememberPerDay(); val left = Fuel.daysLeft(kg, b.n("0x3604") ?: 0.0, day)
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).clickable(role = Role.Button) { fuelSheet(b) }.padding(horizontal = 6.dp, vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
        Text("Pelet ${num(kg)} kg", color = if (reserve) pal.bad else pal.ink, style = T.strong.copy(fontSize = 15.sp)); Spacer(Modifier.width(12.dp))
        Box(Modifier.weight(1f).height(8.dp).clip(CircleShape).background(pal.raised)) { Box(Modifier.fillMaxHeight().fillMaxWidth((kg / cap).toFloat().coerceIn(0f, 1f)).clip(CircleShape).background(if (reserve) pal.bad else androidx.compose.ui.graphics.Color(0xFFC9A06A))) }
        Spacer(Modifier.width(12.dp)); Note(if (reserve) "rezerwa" else if (left != null) "na ${Fuel.daysText(left)}" else "z ${num(cap)} kg")
    }
}
@Composable
fun rememberPerDay(): Double? { val b = boiler; return if (b.src.isDemo) 17.5 else remember(Ctl.activeId, (b.n("0x3601") ?: 0.0).toInt()) { Fuel.perDay(Ctl.fuelSamples()) } }

@Composable
private fun CardHead(title: String, sub: String, onTitle: () -> Unit, right: @Composable () -> Unit) = Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
    Column(Modifier.weight(1f).clip(RoundedCornerShape(12.dp)).clickable { onTitle() }) {
        Row(verticalAlignment = Alignment.CenterVertically) { Text(title, color = pal.ink, style = T.title, maxLines = 1, overflow = TextOverflow.Ellipsis); Spacer(Modifier.width(2.dp)); Ico(Glyph.Next, 17.dp, pal.ink3) }
        Note(sub)
    }
    Spacer(Modifier.width(10.dp)); right()
}

/** Liczba zadana jako przycisk: dotkniecie otwiera regulacje. */
@Composable
fun TargetPill(text: String, desc: String, onClick: () -> Unit) =
    Row(Modifier.clip(RoundedCornerShape(18.dp)).background(pal.raised).clickable(role = Role.Button) { onClick() }.semantics { contentDescription = desc }.padding(start = 14.dp, end = 12.dp, top = 7.dp, bottom = 7.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(text, color = pal.ink, style = figure(25.sp, FontWeight.SemiBold)); Ico(Glyph.Tune, 18.dp, pal.ink2)
    }

fun setMode(b: Boiler, pid: String, what: String, v: Int) { val old = b.n(pid); b.save(pid, v.toDouble(), "$what: ${modeName(v)}", undo = old) }

@Composable
private fun HeatCard(k: Int, day: Int, hour: Int) {
    val b = boiler; val pid = co("0x2064", k); val mode = b.i(pid); val by = heatBy(k, b.get)
    val status = b.i(co("0x22FD", k))?.let { b.m.statusTables["ch"]?.getOrNull(it) }?.takeIf { it.isNotBlank() }
    val eco = mode == 1 || (mode == 2 && modeNow(b, "co$k", 2, day, hour).startsWith("Eko"))
    val target = when { mode == 0 -> null; by == HeatBy.ROOM -> b.n(co(if (eco) "0x2048" else "0x2032", k)); else -> (b.n(co("0x22AD", k)) ?: b.n(co("0x22F5", k)))?.takeIf { it > 7 } }   // 7 = sterownik nie chce ciepla

    Probe(listOf(co("0x22AD", k)))
    Panel(pad = 14.dp) {
        CardHead(b.circuitName(k), if (status == "Lato") "Lato: ogrzewanie wstrzymane" else modeNow(b, "co$k", mode, day, hour) + (status?.let { if (mode != 0 && it in listOf("Ochrona kotła", "Alarm", "Źródło blokuje", "Oczekiwanie")) ", ${it.lowercase()}" else "" } ?: ""), { Nav.go("co$k") }) {
            TargetPill(if (mode == 0) "Wył." else deg(target, if (by == HeatBy.ROOM && target != null && target % 1.0 != 0.0) 1 else 0), "Cieplej lub chłodniej") { warmSheet(b, k) }
        }
        Spacer(Modifier.height(11.dp)); Segments(MODES, mode, b.busy(pid)) { setMode(b, pid, b.circuitName(k), it) }
    }
}

@Composable
private fun WaterCard(day: Int, hour: Int) {
    val b = boiler; val mode = b.i("0x2014"); val now = b.on("0x2210")
    Panel(pad = 14.dp) {
        CardHead("Ciepła woda", if (now) "Grzeje do ${num(b.n("0x2010"))}°, potem wróci do trybu" else modeNow(b, "cwu", mode, day, hour), { Nav.go("cwu") }) {
            val full = (b.n("0x2110") ?: 99.0) >= (b.n("0x2010") ?: 0.0)
            if (!b.gone("0x2210") && (now || !full)) { IconBtn(if (now) Glyph.Close else Glyph.Zap, if (now) "Przerwij podgrzewanie" else "Zagrzej wodę teraz", filled = true, enabled = !b.busy("0x2210")) { heatNow(b) }; Spacer(Modifier.width(8.dp)) }
            TargetPill(if (mode == 0 && !now) "Wył." else deg(b.n("0x201A")), "Temperatury ciepłej wody") { waterSheet(b) }
        }
        Spacer(Modifier.height(11.dp)); Segments(MODES, mode, b.busy("0x2014")) { setMode(b, "0x2014", "Ciepła woda", it) }
    }
}

@Composable
fun HeatNow(modifier: Modifier = Modifier) {
    val b = boiler; val now = b.on("0x2210"); val full = (b.n("0x2110") ?: 0.0) >= (b.n("0x2010") ?: 99.0)
    Btn(if (now) "Przerwij podgrzewanie" else if (full) "Woda ma już ${num(b.n("0x2110"))}°" else "Zagrzej teraz do ${num(b.n("0x2010"))}°", modifier, Look.SOFT, if (now) Glyph.Close else Glyph.Zap, enabled = now || !full, busy = b.busy("0x2210")) { heatNow(b) }
}
fun heatNow(b: Boiler) { val now = b.on("0x2210"); b.save("0x2210", if (now) 0.0 else 1.0, if (now) "Podgrzewanie przerwane" else "Grzeję wodę do ${num(b.n("0x2010"))}°", undo = b.n("0x2210")) }

fun ackAlarm(b: Boiler, a: AlarmRow) { Ctl.scope.launch { val e = b.src.alarmAck(a.n); if (e == null) Nav.say("Alarm potwierdzony") else Nav.say(e, bad = true) } }
