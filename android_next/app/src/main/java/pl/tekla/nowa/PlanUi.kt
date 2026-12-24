package pl.tekla.nowa

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

private fun blend(a: Color, k: Float) = a.copy(alpha = k)

/** Pasek doby: 24 godziny, wypelnione = komfort; kreska = teraz. */
@Composable
fun DayStrip(mask: Int, modifier: Modifier, tint: Color, now: Int? = null) { val p = pal
    Canvas(modifier) { val g = 1.5.dp.toPx(); val cw = size.width / 24; for (h in 0 until 24) drawRoundRect(if (Plan.on(mask, h)) tint else p.raised, Offset(h * cw + g / 2, 0f), Size(cw - g, size.height), CornerRadius(3.dp.toPx()))
        if (now != null) { val x = (now + .5f) * cw; drawLine(p.ink, Offset(x, -3.dp.toPx()), Offset(x, size.height + 3.dp.toPx()), 2.dp.toPx()) } }
}

/** Plan tygodnia: caly tydzien na jednym ekranie, malowanie godzin palcem, kopiowanie na inne dni, jeden zapis. */
@Composable
fun PlanScreen() {
    val b = boiler; val list = b.m.circuits.filter { it.id == "kociol" || (it.id == "cwu" && b.hasWater) || (it.id.startsWith("co") && (it.id.last() - '0') <= b.circuits) }.sortedBy { if (it.id == "kociol") 9 else if (it.id == "cwu") 5 else 0 }
    val id = Nav.plan?.takeIf { x -> list.any { it.id == x } } ?: list.first().id; val c = list.first { it.id == id }
    Probe(c.pids); val hap = LocalHapticFeedback.current; val scope = Ctl.scope; val (today, hour) = nowDayHour()
    val saved = c.pids.map { b.raw(it)?.toInt()?.and(0xFFFFFF) }; val draft = remember(id) { mutableStateMapOf<Int, Int>() }; var day by remember { mutableIntStateOf(Plan.today()) }
    fun mask(d: Int) = draft[d] ?: saved[d] ?: 0
    fun put(d: Int, m: Int) { if (m == saved[d]) draft.remove(d) else draft[d] = m }
    val loaded = saved.all { it != null }; val tint = if (id == "cwu") pal.water else pal.ember; val onW = if (id == "kociol") "Praca" else "Komfort"; val offW = if (id == "kociol") "Przerwa" else "Eko"
    TabPage("Plan tygodnia") {
        if (list.size > 1) Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) { for (x in list) { val sel = x.id == id; val name = if (x.id == "kociol") "Kocioł" else if (x.id == "cwu") "Ciepła woda" else b.circuitName(x.id.last() - '0')
            Text(name, Modifier.clip(RoundedCornerShape(20.dp)).background(if (sel) pal.ink else pal.surface).clickable { Nav.plan = x.id }.padding(horizontal = 18.dp, vertical = 12.dp), color = if (sel) pal.onInk else pal.ink2, style = T.strong.copy(fontSize = 15.sp)) } }
        val mode = when (id) { "kociol" -> b.i("0x2002"); "cwu" -> b.i("0x2014"); else -> b.i(co("0x2064", id.last() - '0')) }; val active = if (id == "kociol") mode == 0 || mode == 1 else mode == 2
        if (mode != null && !active) Notice(if (id == "kociol") "Kocioł nie pracuje teraz wg planu." else "Plan nie działa, bo wybrany jest inny tryb (${modeName(mode)}).", Glyph.Info, pal.warn, "Włącz plan") {
            if (id == "kociol") b.save("0x2002", if (mode == 3) 1.0 else 0.0, "Kocioł pracuje wg planu", undo = mode.toDouble()) else setMode(b, if (id == "cwu") "0x2014" else co("0x2064", id.last() - '0'), if (id == "cwu") "Ciepła woda" else b.circuitName(id.last() - '0'), 2) }
        if (!loaded) Panel { Note("Czytam plan z kotła…") } else {
            Panel(pad = 14.dp) {
                for (d in 0..6) { val sel = d == day
                    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(if (sel) pal.raised.copy(alpha = .7f) else Color.Transparent).clickable { day = d }.semantics { contentDescription = "${b.m.dayNames[d]}: ${Plan.text(mask(d), onW, offW)}" }.padding(horizontal = 8.dp, vertical = 7.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(b.m.days[d], Modifier.width(34.dp), color = if (sel) pal.ink else pal.ink2, style = T.small.copy(fontWeight = if (sel || d == today) FontWeight.Bold else FontWeight.Medium))
                        DayStrip(mask(d), Modifier.weight(1f).height(18.dp), tint, if (d == today) hour else null)
                        Box(Modifier.width(14.dp), contentAlignment = Alignment.CenterEnd) { if (draft.containsKey(d)) Dot(pal.ink, 6.dp) }
                    } }
                Row(Modifier.fillMaxWidth().padding(start = 42.dp, end = 22.dp, top = 2.dp), horizontalArrangement = Arrangement.SpaceBetween) { for (h in listOf("0", "6", "12", "18", "24")) Text(h, color = pal.ink3, style = T.tiny) }
            }
            Panel {
                Text(b.m.dayNames[day], color = pal.ink, style = T.title); Note(Plan.text(mask(day), onW, offW)); Spacer(Modifier.height(12.dp))
                HourGrid(mask(day), tint, if (day == today) hour else null) { m -> if (m != mask(day)) hap.performHapticFeedback(HapticFeedbackType.TextHandleMove); put(day, m) }
                Row(Modifier.padding(top = 10.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(7.dp)) { Box(Modifier.size(14.dp).clip(RoundedCornerShape(4.dp)).background(tint)); Note(onW); Spacer(Modifier.width(8.dp)); Box(Modifier.size(14.dp).clip(RoundedCornerShape(4.dp)).background(pal.raised)); Note(offW); Spacer(Modifier.weight(1f)); Note("Maluj palcem") }
                Spacer(Modifier.height(14.dp)); Text("Skopiuj ten dzień na", color = pal.ink2, style = T.small); Spacer(Modifier.height(8.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { for ((l, ds) in listOf("Pn–Pt" to 0..4, "Sob i Nd" to 5..6, "Wszystkie" to 0..6)) Btn(l, Modifier.weight(1f), Look.SOFT) { val m = mask(day); for (d in ds) put(d, m); hap.performHapticFeedback(HapticFeedbackType.LongPress) } }
            }
            if (draft.isNotEmpty()) Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Btn("Odrzuć", Modifier.weight(1f), Look.SOFT) { draft.clear() }
                Btn("Zapisz: " + draft.keys.sorted().joinToString(", ") { b.m.days[it] }, Modifier.weight(1.8f), icon = Glyph.Check, busy = c.pids.any { b.busy(it) }) { val ws = draft.toSortedMap().map { (d, m) -> c.pids[d] to m.toDouble() }; val back = draft.keys.sorted().map { c.pids[it] to saved[it]!!.toDouble() }
                    scope.launch { if (b.put(ws)) { draft.clear(); Nav.say("Plan zapisany", undo = { scope.launch { if (b.put(back)) Nav.say("Przywrócono poprzedni plan") } }) } } }
            }
        }
    }
}

/** Doba w dwoch rzedach po 12 duzych pol. Pierwsze dotkniete pole decyduje, czy malujemy komfort, czy eko. */
@Composable
private fun HourGrid(mask: Int, tint: Color, now: Int?, onChange: (Int) -> Unit) {
    val cur by rememberUpdatedState(mask); val send by rememberUpdatedState(onChange); val p = pal
    BoxWithConstraints(Modifier.fillMaxWidth()) {
        val cell = maxWidth / 12; val rowH = 62.dp
        Column(Modifier.fillMaxWidth().pointerInput(Unit) {
            fun at(o: Offset): Int { val c = (o.x / (size.width / 12f)).toInt().coerceIn(0, 11); return c + if (o.y > size.height / 2) 12 else 0 }
            var on = true; var from = 0; var base = 0
            fun paint(h: Int) { var m = base; for (x in minOf(from, h)..maxOf(from, h)) m = if (on) m or (1 shl x) else m and (1 shl x).inv(); send(m) }
            detectDragGestures(onDragStart = { from = at(it); base = cur; on = !Plan.on(cur, from); paint(from) }) { ch, _ -> ch.consume(); paint(at(ch.position)) }
        }.pointerInput(Unit) { detectTapGestures { o -> val c = (o.x / (size.width / 12f)).toInt().coerceIn(0, 11); val h = c + if (o.y > size.height / 2) 12 else 0; send(cur xor (1 shl h)) } }) {
            for (r in 0..1) Row { for (i in 0 until 12) { val h = r * 12 + i; val on = Plan.on(mask, h)
                Column(Modifier.width(cell).height(rowH).padding(horizontal = 1.5.dp, vertical = 3.dp).clip(RoundedCornerShape(8.dp)).background(if (on) tint else p.raised).semantics { contentDescription = "$h:00 ${if (on) "komfort" else "eko"}" }, horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                    Text("$h", color = if (on) (if (p.dark) p.onInk else Color.White) else p.ink2, style = figure(16.sp, FontWeight.SemiBold)); if (h == now) { Spacer(Modifier.height(3.dp)); Dot(if (on) (if (p.dark) p.onInk else Color.White) else p.ink, 5.dp) } } } }
        }
    }
}
