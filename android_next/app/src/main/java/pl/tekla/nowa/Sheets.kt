package pl.tekla.nowa

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Wlaczanie i wylaczanie kotla; wylaczenie wymaga drugiego, wyraznego dotkniecia. */
fun powerSheet(b0: Boiler) { Nav.sheet = { close -> val b = boiler; val on = b.n("0x2005") != 0.0; var sure by remember { mutableStateOf(false) }
    if (on && !sure) {
        SheetTitle("Kocioł jest włączony", "Tryby domu i wody zmienisz osobno na ekranie Dom.")
        BoilerProgram(b)
        Btn("Wyłącz kocioł", Modifier.fillMaxWidth(), Look.BAD, Glyph.Power) { sure = true }
    } else if (on) {
        SheetTitle("Wyłączyć kocioł?", "Palnik się wygasi i nie rozpali ponownie, dopóki nie włączysz kotła. Dom i woda przestaną się grzać.")
        Btn("Tak, wyłącz", Modifier.fillMaxWidth(), Look.BAD, Glyph.Power) { b.save("0x2005", 0.0, "Kocioł wyłączony", undo = 1.0); close() }
        Btn("Zostaw włączony", Modifier.fillMaxWidth(), Look.SOFT) { close() }
    } else {
        SheetTitle("Kocioł jest wyłączony", "Po włączeniu rozpali się sam, gdy dom albo woda będą potrzebować ciepła.")
        Btn("Włącz kocioł", Modifier.fillMaxWidth(), icon = Glyph.Power) { b.save("0x2005", 1.0, "Kocioł włączony", undo = 0.0); close() }
    }
} }

/** Program kotla 0x2002 (0 harmonogram auto, 1 harmonogram reczny, 2 auto, 3 reczny). */
@Composable
fun BoilerProgram(b: Boiler) {
    val cur = b.i("0x2002"); val old = b.n("0x2002"); val auto = cur == 0 || cur == 2; val plan = cur == 0 || cur == 1
    fun set(a: Boolean, p: Boolean) { val v = if (p) (if (a) 0 else 1) else if (a) 2 else 3; b.save("0x2002", v.toDouble(), "Kocioł: " + (if (a) "temperatura automatyczna" else "temperatura ręczna") + if (p) ", wg planu" else "", undo = old) }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Segments(listOf(Seg(1, "Automatyczna"), Seg(0, "Ręczna")), if (cur == null) null else if (auto) 1 else 0, b.busy("0x2002")) { set(it == 1, plan) }
        Note(if (auto) "Kocioł sam dobiera temperaturę do potrzeb domu i wody, nie niżej niż 60°." else "Kocioł trzyma stałą temperaturę ${num(b.n("0x2003"))}°.")
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text("Pracuj wg planu tygodnia", color = pal.ink, style = T.body); if (plan) Note("Godziny ustawisz w zakładce Plan.") }; Toggle(plan, cur != null) { set(auto, it) } }
    }
}

/** Cieplej / chlodniej: zmienia te nastawe, ktora w tym obiegu naprawde dziala (pokoj, reczna temperatura wody albo krzywa pogodowa). */
fun warmSheet(b0: Boiler, k: Int) { Nav.sheet = { close -> val b = boiler; val scope = Ctl.scope
    when (heatBy(k, b.get)) {
        HeatBy.ROOM -> {
            val pc = co("0x2032", k); val pe = co("0x2048", k); var which by remember { mutableIntStateOf(if (b.i(co("0x2064", k)) == 1) 1 else 0) }; val pid = if (which == 0) pc else pe
            var v by remember(which, b.n(pid) == null) { mutableStateOf(b.n(pid) ?: 20.0) }
            SheetTitle(b.circuitName(k), "Temperatura w pokoju")
            Segments(listOf(Seg(0, "Komfort", Glyph.Comfort), Seg(1, "Eko", Glyph.Leaf)), which) { which = it }
            Dial(v, if (which == 0) 15.0 else 10.0, 30.0, 0.5, "°", pal.ember, b.n(pid)) { v = it }
            Btn("Ustaw ${num(v, 1)}°", Modifier.fillMaxWidth(), enabled = b.n(pid) != null && v != b.n(pid)) { b.save(pid, v, "${if (which == 0) "Komfort" else "Eko"}: ${num(v, 1)}°", undo = b.n(pid)); close() }
        }
        HeatBy.MANUAL -> {
            val pid = co("0x2146", k); var v by remember(b.n(pid) == null) { mutableStateOf(b.n(pid) ?: 50.0) }; val max = b.n(co("0x22D5", k))
            SheetTitle(b.circuitName(k), "Stała temperatura wody w grzejnikach")
            Dial(v, 20.0, 80.0, 1.0, "°", pal.ember, b.n(pid)) { v = it }
            if (max != null && v > max) Notice("Sterownik ogranicza wodę do ${num(max)}° (Temp. maksymalna).", Glyph.Alert, pal.warn)
            Btn("Ustaw ${num(v)}°", Modifier.fillMaxWidth(), enabled = b.n(pid) != null && v != b.n(pid)) { b.save(pid, v, "Woda w grzejnikach: ${num(v)}°", undo = b.n(pid)); close() }
        }
        HeatBy.CURVE -> {
            val pts = Curve.points(k, b.get); val all = Curve.pids(k).count { !b.gone(it.second) }; val ok = pts.size == all && all >= 2; var d by remember { mutableIntStateOf(0) }
            val out = b.n("0x3721") ?: b.n("0x215F"); val max = b.n(co("0x22D5", k)) ?: 80.0
            fun water(p: List<Pair<Int, Double>>) = Curve.at(out ?: 0.0, p).coerceAtMost(max)
            SheetTitle("Jak ma być w domu?", "Woda w grzejnikach zależy od pogody. Ten suwak podnosi albo obniża ją przy każdej pogodzie.")
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = Alignment.CenterVertically) {
                IconBtn(Glyph.Minus, "Chłodniej", filled = true, enabled = ok && d > -10, size = 64.dp) { d-- }
                Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(if (d == 0) "Bez zmian" else if (d > 0) "Cieplej o $d°" else "Chłodniej o ${-d}°", color = if (d > 0) pal.ember else if (d < 0) pal.water else pal.ink, style = T.head)
                    if (ok) Note("Średnio ${num(out, 1)}° na dworze, woda: ${num(water(pts))}°" + if (d != 0) " → ${num(water(Curve.shift(pts, d)))}°" else "") else Note("Czytam krzywą z kotła…")
                }
                IconBtn(Glyph.Plus, "Cieplej", filled = true, enabled = ok && d < 10, size = 64.dp) { d++ }
            }
            if (ok) CurveChart(Curve.shift(pts, d), if (d != 0) pts else null, out, max, null, Modifier.fillMaxWidth().height(150.dp)) { _, _ -> }
            Note("Zmiana o 1–2° wystarcza, efekt w domu poczujesz po kilku godzinach.")
            Btn(if (d == 0) "Ustaw" else "Ustaw ${if (d > 0) "cieplej" else "chłodniej"}", Modifier.fillMaxWidth(), enabled = ok && d != 0) {
                val ps = Curve.pids(k).toMap(); val new = Curve.shift(pts, d); val dd = d
                scope.launch { if (b.put(new.filterIndexed { i, x -> x.second != pts[i].second }.map { ps[it.first]!! to it.second })) Nav.say(if (dd > 0) "Krzywa wyżej o $dd°" else "Krzywa niżej o ${-dd}°", undo = { scope.launch { if (b.put(pts.map { ps[it.first]!! to it.second })) Nav.say("Przywrócono") } }) }; close()
            }
        }
    }
    Btn("Więcej ustawień: ${b.circuitName(k)}", Modifier.fillMaxWidth(), Look.BARE) { close(); Nav.go("co$k") }
} }

fun waterSheet(b0: Boiler) { Nav.sheet = { close -> val b = boiler; var which by remember { mutableIntStateOf(if (b.i("0x2014") == 1) 1 else 0) }; val pid = if (which == 0) "0x2010" else "0x2012"
    var v by remember(which, b.n(pid) == null) { mutableStateOf(b.n(pid) ?: 45.0) }
    SheetTitle("Ciepła woda", if (which == 0) "Temperatura w godzinach komfortu" else "Temperatura poza godzinami komfortu")
    Segments(listOf(Seg(0, "Komfort", Glyph.Comfort), Seg(1, "Eko", Glyph.Leaf)), which) { which = it }
    Dial(v, 20.0, 70.0, 1.0, "°", pal.water, b.n(pid)) { v = it }
    b.n("0x2212")?.let { Note("Podgrzewanie rusza, gdy woda spadnie do ${num(v - it)}°.") }
    Btn("Ustaw ${num(v)}°", Modifier.fillMaxWidth(), enabled = b.n(pid) != null && v != b.n(pid)) { b.save(pid, v, "Woda, ${if (which == 0) "komfort" else "eko"}: ${num(v)}°", undo = b.n(pid)); close() }
} }

fun fuelSheet(b0: Boiler) { Nav.sheet = { close -> val b = boiler; val cap = (b.n("0x3600") ?: 0.0).let { if (it > 0) it else 135.0 }; val cur = b.n("0x3601"); var v by remember(cur == null) { mutableStateOf(cur ?: 0.0) }; val day = rememberPerDay()
    SheetTitle("Pelet w zasobniku", "Kocioł sam odejmuje spalone paliwo. Po dosypaniu wpisz nowy stan.")
    Dial(v, 0.0, cap, 1.0, "kg", androidx.compose.ui.graphics.Color(0xFFC9A06A), cur) { v = it }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Btn("+ worek 15 kg", Modifier.weight(1f), Look.SOFT) { v = (v + 15).coerceAtMost(cap) }; Btn("Pełny", Modifier.weight(1f), Look.SOFT) { v = cap } }
    Btn("Zapisz ${num(v)} kg", Modifier.fillMaxWidth(), enabled = cur != null && Math.round(v) != Math.round(cur)) { b.save("0x3601", v, "Pelet: ${num(v)} kg", undo = cur); close() }
    Column(Modifier.fillMaxWidth().clip(InnerShape).background(pal.raised.copy(alpha = .6f)).padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        val left = Fuel.daysLeft(cur ?: 0.0, b.n("0x3604") ?: 0.0, day)
        Text(if (day != null) "Zużycie ok. ${num(day, 1)} kg na dobę" + (left?.let { ", starczy na ${Fuel.daysText(it)}" } ?: "") else "Prognoza pojawi się, gdy aplikacja zbierze co najmniej 12 godzin odczytów.", color = pal.ink, style = T.small)
        Note("Rezerwa od ${num(b.n("0x3603"))} kg" + (b.n("0x3604")?.takeIf { it > 0 }?.let { ", palnik stanie poniżej ${num(it)} kg" } ?: ""))
    }
    FeedNow(b)
} }

/** "Podaj paliwo" jak w panelu: 0x2259 = 2, licznik pozostalego czasu 0x2267. */
@Composable
private fun FeedNow(b: Boiler) {
    var feeding by remember { mutableStateOf(false) }; var left by remember { mutableStateOf<Int?>(null) }
    LaunchedEffect(feeding) { if (feeding) { val t0 = System.currentTimeMillis(); var seen = 0; while (true) { val n = b.src.read(listOf("0x2267"))["0x2267"]?.let { Math.round(it).toInt() }; left = n; if (n != null && n > seen) seen = n
        if ((seen > 0 && n == 0) || (System.currentTimeMillis() - t0) / 1000 > maxOf(seen, 30) + 10) break; delay(1000) }; feeding = false } }
    val scope = rememberCoroutineScope()
    Btn(if (feeding) "Podaję paliwo" + (left?.takeIf { it > 0 }?.let { ", jeszcze $it s" } ?: "") else "Uruchom podajnik (po pustym zasobniku)", Modifier.fillMaxWidth(), Look.BARE, enabled = !feeding) { scope.launch { val e = b.src.write("0x2259", 2.0); if (e != null) Nav.say(e, bad = true) else feeding = true } }
}

fun pinSheet(need: Int, then: () -> Unit = {}) { Nav.sheet = { close -> var pin by remember { mutableStateOf("") }; var err by remember { mutableStateOf<String?>(null) }
    fun go() { when (val r = BoilerAccess.unlock(pin)) { -1 -> { Nav.say("Opcje deweloperskie włączone"); close() }; -2 -> err = "Zbyt wiele prób. Spróbuj za minutę."; 0 -> { err = "To nie jest PIN sterownika."; pin = "" }
        else -> if (r >= need) { Nav.say("Odblokowano poziom $r na 5 minut"); close(); then() } else err = "To PIN poziomu $r, a potrzebny jest poziom $need." } }
    SheetTitle("Podaj PIN sterownika", if (need > 0) "Te nastawy są dla instalatora (poziom $need). PIN jest taki sam jak w panelu kotła." else "PIN jest taki sam jak w panelu kotła.")
    Field("PIN", pin, secret = true, digits = true, onDone = { go() }) { pin = it.filter(Char::isDigit).take(8); err = null }
    err?.let { Note(it, pal.bad) }
    Btn("Odblokuj", Modifier.fillMaxWidth(), icon = Glyph.Unlock, enabled = pin.isNotEmpty()) { go() }
} }

fun confirmSheet(title: String, text: String, yes: String, bad: Boolean = false, act: () -> Unit) { Nav.sheet = { close -> SheetTitle(title, text); Btn(yes, Modifier.fillMaxWidth(), if (bad) Look.BAD else Look.MAIN) { close(); act() }; Btn("Anuluj", Modifier.fillMaxWidth(), Look.BARE) { close() } } }
