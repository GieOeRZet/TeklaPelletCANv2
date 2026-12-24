package pl.tekla.nowa

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@Composable
fun MoreScreen() {
    val b = boiler; var q by remember { mutableStateOf("") }; val a = b.alarm
    TabPage("Więcej") {
        SearchField(q) { q = it }
        if (q.isNotBlank()) { SearchResults(q); return@TabPage }
        Lines(
            { Line("Alarmy", if (a != null) a.text else "Wszystko w porządku", icon = Glyph.Bell, valueColor = pal.bad, value = if (a != null) "1" else null, chevron = true) { Nav.go("alarms") } },
            { Line("Pelet i statystyki", "Zużycie, rozpalenia, czas pracy", icon = Glyph.Chart, chevron = true) { Nav.go("stats") } },
            { Line("Nastawy kotła", "Wszystkie ustawienia z opisami", icon = Glyph.Tune, chevron = true) { Nav.go("settings") } })
        val units = listOfNotNull(if (b.on("0x2107")) Triple("bufor", "Bufor", Glyph.Buffer) else null, if (b.on("0x2108")) Triple("solary", "Solary", Glyph.Sun) else null, if (b.on("0x3525")) Triple("magazyn", "Magazyn paliwa", Glyph.Store) else null, if (b.on("0x350C")) Triple("kaskada", "Kaskada kotłów", Glyph.Net) else null)
        if (units.isNotEmpty()) LineList(units.map { (r, n, i) -> { Line(n, icon = i, chevron = true) { Nav.go(r) } } })
        Section("Połączenie")
        Lines(
            { Line(if (b.src.isDemo) "Połącz z kotłem" else Ctl.activeName(), if (b.src.isDemo) "Teraz widzisz dane przykładowe" else if (b.connected) "Połączono" else "Moduł nie odpowiada", icon = Glyph.Module, chevron = true) { Nav.go(if (b.src.isDemo) "connect" else "module") } },
            { Line("Aktualizacje", "Aplikacja i moduł", icon = Glyph.Download, chevron = true) { Nav.go("updates") } })
        Section("Narzędzia")
        Lines(
            { Line("Tabele nastaw i czas podawania", "Kalkulator producenta dla Twojego kotła", icon = Glyph.Table, chevron = true) { Nav.go("tables") } },
            { Line("Test wyjść", "Ręczne włączanie pomp i silników", icon = Glyph.Outputs, dim = b.level < 1, chevron = b.level >= 1, end = if (b.level < 1) ({ Ico(Glyph.Lock, 17.dp, pal.ink3, "Potrzebny PIN") }) else null) { if (b.level < 1) pinSheet(1) { Nav.go("outputs") } else Nav.go("outputs") } })
        Section("Aplikacja")
        Lines({ Line("Wygląd i blokada", "Motyw, PIN aplikacji, odcisk palca", icon = Glyph.Phone, chevron = true) { Nav.go("app") } }, { Line("Informacje", "Wersje, model kotła, serwis", icon = Glyph.Info, chevron = true) { Nav.go("info") } })
    }
}

/** Co zrobic przy najczestszych alarmach. Przyczyny wg RE (ALARMY.md, SPECYFIKACJA_ZAMIENNIKA.md), kroki sa zwyklymi czynnosciami uzytkownika. */
private val ALARM_HELP = mapOf(
    50 to "Peletu jest mniej niż ustawiona rezerwa. Dosyp i wpisz nowy stan.", 51 to "Sterownik liczy, że pelet się skończył, i zatrzymał palnik. Dosyp i wpisz nowy stan.", 139 to "Trzy próby rozpalenia się nie udały. Sprawdź, czy pelet dochodzi do palnika i czy palenisko jest czyste.",
    140 to "Płomień zgasł podczas pracy. Sprawdź pelet w zasobniku, podajnik i palenisko.", 2 to "Kocioł przekroczył 90°. Sprawdź, czy pompy pracują i czy instalacja odbiera ciepło.", 5 to "Zadziałało zabezpieczenie STB. Poczekaj, aż kocioł ostygnie, i znajdź przyczynę przegrzania.",
    6 to "Temperatura przy podajniku jest za wysoka. Wyłącz kocioł i sprawdź palnik.", 53 to "Ciśnienie wody jest poza ustawionym zakresem. Sprawdź manometr.", 52 to "Minął termin corocznego przeglądu.", 131 to "Wygaszanie trwało za długo. Sprawdź palenisko.", 160 to "Czas wyczyścić wymiennik.", 161 to "Czas wyczyścić palnik.",
    203 to "Za mało tlenu w spalinach przez dłuższy czas. Sprawdź powietrze i czystość kotła.", 110 to "Sterownik nie widzi głównego modułu wejść i wyjść. Wezwij serwis, jeśli alarm wraca.")

@Composable
fun AlarmsScreen() {
    val b = boiler; val l = b.alarms
    Page("Alarmy") {
        if (l == null) Panel { Note("Czytam alarmy z kotła…") }
        else if (l.isEmpty()) Panel { Text("Nie było żadnych alarmów", color = pal.ink, style = T.title); Note("Kocioł nie zapisał żadnego zdarzenia.") }
        else {
            val hot = l.filter { it.active || it.unconfirmed }
            if (hot.isEmpty()) Panel { Row(verticalAlignment = Alignment.CenterVertically) { Ico(Glyph.Check, 26.dp, pal.ok); Spacer(Modifier.width(14.dp)); Column { Text("Wszystko w porządku", color = pal.ink, style = T.title); Note("Żaden alarm nie jest aktywny.") } } }
            for (a in hot) Panel(color = pal.bad.copy(alpha = .16f)) {
                Text(a.text.ifBlank { "Alarm ${a.code}" }, color = pal.ink, style = T.title); Note(listOfNotNull(if (a.active) "Trwa" else "Minął", boilerTime(a.ts), "kod ${a.code}").joinToString(", "))
                ALARM_HELP[a.code]?.let { Spacer(Modifier.height(8.dp)); Text(it, color = pal.ink, style = T.body) }
                Row(Modifier.padding(top = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) { if (a.unconfirmed) Btn("Potwierdź", icon = Glyph.Check) { ackAlarm(b, a) }; if (a.code == 50 || a.code == 51) Btn("Wpisz stan peletu", look = Look.SOFT) { fuelSheet(b) } }
            }
            val old = l - hot.toSet(); if (old.isNotEmpty()) { Section("Wcześniejsze"); LineList(old.map { a -> { Line(a.text.ifBlank { "Alarm ${a.code}" }, listOfNotNull(boilerTime(a.ts), "kod ${a.code}").joinToString(", ")) } }) }
        }
    }
}

@Composable
fun StatsScreen() {
    val b = boiler; val rows = (b.m.lists["0x11|STATYSTYKI|inst1"] ?: emptyList()).filter { it.pid != null && !b.gone(it.pid) }; Probe(rows.mapNotNull { it.pid } + "0x2124"); val day = rememberPerDay(); val kg = b.n("0x3601")
    val oxygen = b.on("0x2123")
    Page("Pelet i statystyki") {
        Panel(onClick = { fuelSheet(b) }) { Row { Stat("${num(kg)} kg", "w zasobniku", Modifier.weight(1f)); Stat(if (day != null) "${num(day, 1)} kg" else "–", "na dobę", Modifier.weight(1f)); Stat(b.n("0x3507")?.let { if (it >= 1000) "${num(it / 1000, 1)} t" else "${num(it)} kg" } ?: "–", "od początku", Modifier.weight(1f)) }
            Spacer(Modifier.height(10.dp)); Note(if (day != null && kg != null) "Przy takim zużyciu peletu starczy na ${Fuel.daysText(Fuel.daysLeft(kg, b.n("0x3604") ?: 0.0, day) ?: 0.0)}." else "Zużycie na dobę pojawi się po co najmniej 12 godzinach odczytów.") }
        Section("Praca kotła")
        LineList(rows.filter { it.pid != "0x3507" && (oxygen || !it.label.startsWith("Średni tlen")) }.map { r -> { val (n, u) = splitUnit(r.label); Line(n, value = b.n(r.pid!!)?.let { unitText(num(it * b.m.dispFactor(r.pid), if (b.m.dispFactor(r.pid) < 1) 1 else 0), u) } ?: "…") } })
    }
}

@Composable
fun InfoScreen() {
    val b = boiler; Probe(listOf("0x3664", "0x0004", "0x3718")); val ver = b.n("0x3664")?.toInt()?.takeIf { it > 0 }?.let { if (it < 2100) "${it / 100}.%02d".format(it % 100) else "${it / 1000}.${it / 100 % 10}${it / 10 % 10}${it % 10}" }
    val model = b.n("0x0004")?.toInt()?.let { b.m.modelNames[it.toString()] }; val service = b.n("0x3718")?.toLong()?.takeIf { it > 0 }?.let { val c = java.util.Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC")); c.timeInMillis = it * 1000; "${c.get(java.util.Calendar.DAY_OF_MONTH)}.${c.get(java.util.Calendar.MONTH) + 1}.${c.get(java.util.Calendar.YEAR)}" }
    Page("Informacje") {
        LineList(listOfNotNull<@Composable () -> Unit>({ Line("Aplikacja", "Nowa wersja testowa", value = BuildConfig.VERSION_NAME) }, model?.let { { Line("Model kotła", value = it) } }, ver?.let { { Line("Panel kotła", value = "igneoTouch $it") } }, service?.let { { Line("Następny serwis", value = it) } }, { Line("Dane", value = if (b.src.isDemo) "przykładowe" else "z modułu") }))
        Note("Krój pisma: Instrument Sans (OFL). Ikony: Lucide (ISC).", modifier = Modifier.padding(horizontal = 6.dp))
    }
}

@Composable
fun NetworkScreen() { val b = boiler; var l by remember { mutableStateOf<List<NodeRow>?>(null) }; LaunchedEffect(b.src) { while (true) { l = b.src.network(); delay(5000) } }
    Page("Sieć CAN") { if (l == null) Panel { Note("Czytam…") } else if (l!!.isEmpty()) Panel { Note("Moduł nie widzi żadnych urządzeń na magistrali.") } else LineList(l!!.map { n -> { Line(n.name, "węzeł ${n.node}", value = n.state) } }) } }

@Composable
fun LogScreen() { val b = boiler; var l by remember { mutableStateOf<List<String>?>(null) }; LaunchedEffect(b.src) { l = b.src.log() }
    Page("Dziennik modułu") { Panel { if (l == null) Note("Czytam…") else if (l!!.isEmpty()) Note("Brak wpisów.") else for (x in l!!) Text(x, color = pal.ink2, style = T.tiny.copy(fontWeight = FontWeight.Normal), modifier = Modifier.padding(vertical = 2.dp)) } } }

// ---- Test wyjsc (RE outputs_test.json): 0 = automat, 1 = wylacz/zamknij, 2 = wlacz/otworz; dmuchawy maja dodatkowo moc
private class Out(val label: String, val pid: String, val power: String? = null, val valve: Boolean = false)
@Composable
fun OutputsScreen() {
    val b = boiler; val sel = remember { mutableStateMapOf<String, Int>() }; val scope = Ctl.scope
    fun send(pid: String, v: Double, ok: () -> Unit = {}) { scope.launch { val e = b.src.write(pid, v); if (e != null) Nav.say(e, bad = true) else ok() } }
    val co = (1..b.circuits).flatMap { n -> val nm = if (b.circuits > 1) " $n" else ""; listOf(Out("Pompa ogrzewania$nm", pidPlus("0x229D", n - 1)), Out("Mieszacz$nm", pidPlus("0x214A", n - 1), valve = true)) }
    val groups = listOf("Pompy i mieszacze" to listOf(Out("Pompa kotła", "0x2286")) + co + (if (b.hasWater) listOf(Out("Pompa ciepłej wody", "0x2296"), Out("Pompa cyrkulacji", "0x374A")) else emptyList()) + listOfNotNull(if (b.on("0x2108")) Out("Pompa solarna", "0x311F") else null, if (b.on("0x350A")) Out("Mieszacz powrotu", "0x216D", valve = true) else null),
        "Palnik" to listOf(Out("Podajnik zasobnika", "0x2259"), Out("Podajnik palnika", "0x2295"), Out("Zapalarka", "0x2284"), Out("Ruszt", "0x2279", valve = true), Out("Wymiennik", "0x2285"), Out("Dmuchawa", "0x2283", "0x2288"), Out("Wentylator wyciągowy", "0x2293", "0x2298")),
        "Magazyn paliwa" to if (b.on("0x3525")) listOf(Out("Silnik transportu", "0x351E"), Out("Silnik podajnika", "0x351F")) else emptyList())
    Probe(groups.flatMap { g -> g.second.flatMap { listOfNotNull(it.pid, it.power) } })
    Page("Test wyjść") {
        Notice("Wymuszasz pracę prawdziwych urządzeń. Po teście ustaw wszystko na Auto.", Glyph.Alert, pal.warn)
        val forced = sel.filterValues { it != 0 }.keys; if (forced.isNotEmpty()) Btn("Przywróć Auto (${forced.size})", Modifier.fillMaxWidth()) { for (p in forced.toList()) send(p, 0.0) { sel[p] = 0 } }
        for ((t, l) in groups) { val vis = l.filter { !b.gone(it.pid) }; if (vis.isEmpty()) continue; Section(t)
            for (o in vis) Panel(pad = 14.dp) { Text(o.label, color = pal.ink, style = T.strong); Spacer(Modifier.height(8.dp))
                Segments(listOf(Seg(0, "Auto"), Seg(1, if (o.valve) "Zamknij" else "Wyłącz"), Seg(2, if (o.valve) "Otwórz" else "Włącz")), sel[o.pid] ?: 0) { v -> send(o.pid, v.toDouble()) { sel[o.pid] = v } }
                if (o.power != null && sel[o.pid] == 2) { var pw by remember { mutableStateOf(50.0) }; Row(Modifier.padding(top = 10.dp).fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) { IconBtn(Glyph.Minus, "Mniej", filled = true) { pw = (pw - 10).coerceAtLeast(0.0); send(o.power, pw) }; Text("Moc ${num(pw)}%", Modifier.weight(1f), color = pal.ink, style = T.body, textAlign = androidx.compose.ui.text.style.TextAlign.Center); IconBtn(Glyph.Plus, "Więcej", filled = true) { pw = (pw + 10).coerceAtMost(100.0); send(o.power, pw) } } } } }
        Note("Kocioł nie oddaje stanu tego przełącznika, więc ekran pamięta tylko Twoje dotknięcia od otwarcia.", modifier = Modifier.padding(horizontal = 6.dp))
    }
}

// ---- Tabele nastaw producenta i kalkulator czasu podawania (data/tabele_nastaw.json); nic nie zapisuje sam
class TabModel(val name: String, val alt: List<String>, val page: Int, val kgh: List<Double>, val time: List<Double>, val rows: List<Pair<String, String>>, val note: String?) { val title get() = (listOf(name) + alt).joinToString(" / ") }
class TabData(val groups: List<Pair<String, List<TabModel>>>, val codes: Map<String, Pair<String, String?>>)
fun parseTables(json: String): TabData {
    val j = org.json.JSONObject(json); fun nums(a: org.json.JSONArray) = (0 until a.length()).map { a.getDouble(it) }
    val groups = j.getJSONArray("grupy").objs().map { g -> g.getString("grupa") to g.getJSONArray("modele").objs().map { m -> TabModel(m.getString("model"), m.getJSONArray("alt_models").strs(), m.getInt("strona"), nums(m.getJSONArray("test_kgh")), nums(m.getJSONArray("czas_s")),
        listOf("Powietrze najmniejsze" to m.getString("powietrze_min").replace('-', '–'), "Powietrze największe" to m.getString("powietrze_max").replace('-', '–'), "Podawanie fabryczne" to num(m.getDouble("podawanie_fabryczne_s"), 1) + " s", "Moc najmniejsza" to m.get("moc_min").toString(), "Moc największa" to m.get("moc_max").toString(), "Próg foto" to m.get("prog_foto").toString(), "Dawka startowa" to m.get("dawka_startowa").toString()), m.str("uwagi")) } }
    val kk = j.getJSONObject("kody_kotla"); return TabData(groups, kk.keys().asSequence().associateWith { k -> kk.getJSONObject(k).let { it.getString("nazwa") to it.str("model") } })
}
/** Czas podawania dla wyniku testu [kg/h]: tabela, a miedzy kolumnami interpolacja; poza zakresem skrajna kolumna i flaga. */
fun feedTime(m: TabModel, x: Double): Pair<Double, Boolean> { val k = m.kgh; val t = m.time; if (x <= k.first()) return t.first() to (x < k.first()); if (x >= k.last()) return t.last() to (x > k.last()); val i = k.indices.first { k[it + 1] >= x }; return t[i] + (t[i + 1] - t[i]) * (x - k[i]) / (k[i + 1] - k[i]) to false }

@Composable
fun TablesScreen() {
    val b = boiler; val data = remember { parseTables(Ctl.ctx.text("tabele_nastaw.json")) }; Probe(listOf("0x0004", "0x2257", "0x2272")); val all = data.groups.flatMap { g -> g.second.map { g.first to it } }
    val code = b.n("0x0004")?.toInt()?.toString(); val auto = code?.let { data.codes[it]?.second }?.let { nm -> all.indexOfFirst { it.second.name == nm } }?.takeIf { it >= 0 }
    var pick by rememberSaveable { mutableStateOf<Int?>(null) }; val i = pick ?: auto ?: 0; val m = all[i].second; var kg by rememberSaveable { mutableStateOf("") }; val x = kg.replace(',', '.').toDoubleOrNull()?.let { it * 6 }
    Page("Czas podawania") {
        Lines({ Line("Kocioł", if (pick == null && auto != null) "Rozpoznany z kotła" else all[i].first, value = m.name, chevron = true) { Nav.sheet = { close -> SheetTitle("Wybierz kocioł"); for ((g, l) in data.groups) { Text(g, color = pal.ink2, style = T.small); Column { for (y in l) Text(y.title, Modifier.fillMaxWidth().clip(InnerShape).clickable { pick = all.indexOfFirst { it.second === y }; close() }.padding(vertical = 13.dp, horizontal = 4.dp), color = pal.ink, style = if (y === m) T.strong else T.body) } } } } })
        Panel {
            Text("Policz dla swojego peletu", color = pal.ink, style = T.title); Spacer(Modifier.height(6.dp))
            Note("Wyłącz kocioł. Uruchom podajnik na 10 minut, zbierz pelet do wiadra i zważ go."); Spacer(Modifier.height(12.dp)); Field("Waga peletu z 10 minut [kg]", kg, decimal = true, hint = "np. 2,2") { kg = it }
            if (x != null && x > 0) { val (t, out) = feedTime(m, x); Spacer(Modifier.height(16.dp)); Row { Stat("${num(t, 1)} s", "Podawanie max", Modifier.weight(1f), 38); Stat("${num(x, 1)} kg/h", "wydajność podajnika", Modifier.weight(1f), 38) }
                if (out) { Spacer(Modifier.height(10.dp)); Notice("Wynik jest poza tabelą producenta (${num(m.kgh.first(), 1)}–${num(m.kgh.last(), 1)} kg/h). Zważ jeszcze raz.", Glyph.Alert, pal.warn) }
                Spacer(Modifier.height(10.dp)); Note("Wpisz obie liczby w nastawach palnika.") }
            b.n("0x2257")?.let { Spacer(Modifier.height(10.dp)); Note("Teraz w kotle: podawanie ${num(it, 1)} s, wydajność ${num(b.n("0x2272"), 1)} kg/h.") }
            Spacer(Modifier.height(10.dp)); Btn("Otwórz nastawy palnika", look = Look.SOFT) { Nav.go("set:0x0A|PALNIK|inst1") }
        }
        Section("Tabela producenta")
        Panel { Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) { for ((k, t) in m.kgh.zip(m.time)) { val hit = x != null && Math.abs(k - x) < .05; Column(Modifier.clip(RoundedCornerShape(12.dp)).background(if (hit) pal.ink else pal.raised).padding(horizontal = 14.dp, vertical = 10.dp), horizontalAlignment = Alignment.CenterHorizontally) { Text("${num(t, 1)} s", color = if (hit) pal.onInk else pal.ink, style = figure(18.sp, FontWeight.SemiBold)); Text("${num(k, 1)} kg/h", color = if (hit) pal.onInk else pal.ink2, style = T.tiny) } } } }
        LineList(m.rows.map { (l, v) -> { Line(l, value = v) } }); if (m.note != null) Note(m.note, modifier = Modifier.padding(horizontal = 6.dp))
        Note("Źródło: Tekla, Tabele nastaw kotłów serii BIO (02/2025), str. ${m.page}. Dotyczy peletu 6 mm.", modifier = Modifier.padding(horizontal = 6.dp))
    }
}
