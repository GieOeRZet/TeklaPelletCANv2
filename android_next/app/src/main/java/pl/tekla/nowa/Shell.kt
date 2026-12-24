package pl.tekla.nowa

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Komunikat na dole ekranu, opcjonalnie z cofnieciem zmiany. */
class Snack(val text: String, val bad: Boolean = false, val undo: (() -> Unit)? = null, val id: Long = System.nanoTime())

enum class Tab(val label: String, val icon: ImageVector) { HOME("Dom", Glyph.House), PLAN("Plan", Glyph.Plan), BOILER("Kocioł", Glyph.Flame), MORE("Więcej", Glyph.More) }

object Nav {
    var tab by mutableStateOf(Tab.HOME)
    val stack = mutableStateListOf<String>()
    var sheet by mutableStateOf<(@Composable (close: () -> Unit) -> Unit)?>(null)
    var snack by mutableStateOf<Snack?>(null)
    /** Zapisy w toku: PID -> wartosc, zeby ekran od razu pokazal wybor. */
    val pending = mutableStateMapOf<String, Double>()
    var plan by mutableStateOf<String?>(null)   // obieg wybrany w Planie
    fun go(r: String) { if (stack.lastOrNull() != r) stack.add(r) }
    fun back() { stack.removeLastOrNull() }
    fun pick(t: Tab) { stack.clear(); tab = t }
    fun openPlan(id: String) { plan = id; pick(Tab.PLAN) }
    fun say(t: String, bad: Boolean = false, undo: (() -> Unit)? = null) { snack = Snack(t, bad, undo) }
    fun reset() { tab = Tab.HOME; stack.clear(); sheet = null; snack = null; pending.clear(); plan = null }
}

/** Wartosci spoza zestawu na zywo, odczytane przez /api/params; czyszczone przy zmianie zrodla. */
object Extra {
    val m = mutableStateMapOf<String, Double>()
    private var owner: DataSource? = null
    fun put(src: DataSource, vals: Map<String, Double>) { if (owner !== src) { m.clear(); owner = src }; if (vals.isNotEmpty()) m.putAll(vals) }
    fun reset() { m.clear(); owner = null }
}

/** Kociol widziany przez ekrany: odczyt wartosci w jednostkach wyswietlanych, zapis z komunikatem i cofnieciem. */
class Boiler(val src: DataSource, private val v: Map<String, Double>, val connected: Boolean, val level: Int, private val absent: Set<String>, val alarms: List<AlarmRow>?) {
    val m get() = Ctl.model
    /** Surowa wartosc jak z modulu. */
    fun raw(p: String): Double? = v[p] ?: Extra.m[p]
    /** Wartosc do pokazania; null = brak odczytu albo brak czujnika. */
    fun n(p: String): Double? { val x = raw(p) ?: return null; return if (p in DC_PIDS) { if (Math.round(x).toInt() == m.noDataRaw) null else x / 10.0 } else x }
    val get: Get = { n(it) }
    fun i(p: String): Int? = (Nav.pending[p] ?: n(p))?.let { Math.round(it).toInt() }
    fun on(p: String) = (n(p) ?: 0.0) != 0.0
    fun gone(p: String?) = p != null && absent.isNotEmpty() && normPid(p) in absent
    fun busy(p: String) = Nav.pending.containsKey(p)
    val circuits get() = (n("0x2105") ?: 1.0).toInt().coerceIn(0, 4)
    val hasWater get() = on("0x2106")
    val alarm get() = alarms?.firstOrNull { it.active } ?: alarms?.firstOrNull { it.unconfirmed }

    fun save(pid: String, x: Double, done: String, undo: Double? = null, after: () -> Unit = {}) { Ctl.scope.launch { if (put(listOf(pid to x))) { Nav.say(done, undo = undo?.let { u -> { save(pid, u, "Przywrócono") } }); after() } } }
    /** Zapis kilku nastaw po kolei; przerywa na pierwszym bledzie i mowi, ile zapisano. */
    suspend fun put(ws: List<Pair<String, Double>>): Boolean {
        for ((p, x) in ws) Nav.pending[p] = x
        var ok = 0
        try { for ((p, x) in ws) { val e = src.write(p, x); if (e != null) { Nav.say(if (ok > 0) "$e Zapisano $ok z ${ws.size}." else e, bad = true); return false }; ok++; Extra.put(src, mapOf(p to x)); Nav.pending.remove(p) } }
        finally { for ((p, _) in ws) Nav.pending.remove(p) }
        return true
    }
    fun circuitName(n: Int): String { val own = CoName.decode(CoName.partPids(co("0x2321", n)).map { raw(it) })?.trim(); return if (!own.isNullOrEmpty()) own else if (circuits <= 1) "Ogrzewanie" else "Ogrzewanie $n" }
}
val LocalBoiler = compositionLocalOf<Boiler> { error("brak zrodla") }
val boiler: Boiler @Composable get() = LocalBoiler.current

/** Dociaganie wartosci spoza zestawu na zywo: szybko, dopoki czegos brakuje, potem co 10 s. */
@Composable
fun Probe(pids: List<String>) {
    val src = boiler.src; val key = pids.joinToString()
    LaunchedEffect(key, src) {
        if (pids.isEmpty()) return@LaunchedEffect
        val got = HashSet<String>(); var tries = 0
        while (true) { val r = src.read(pids); Extra.put(src, r); got += r.keys; val ab = src.absent.value; val miss = pids.any { normPid(it) !in got && normPid(it) !in ab }; delay(if (miss && tries < 8) 1200L else 10_000L); tries++ }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun Root() {
    AppTheme(Ctl.theme) {
        val p = pal; val view = LocalView.current
        SideEffect { (view.context as? android.app.Activity)?.window?.let { w -> androidx.core.view.WindowCompat.getInsetsController(w, view).apply { isAppearanceLightStatusBars = !p.dark; isAppearanceLightNavigationBars = !p.dark } } }
        Box(Modifier.fillMaxSize().background(p.bg)) {
            val src = Ctl.source
            if (AppLock.isSet() && !Ctl.unlocked) LockScreen()
            else if (src != null) {
                val vals by src.values.collectAsState(); val conn by src.connected.collectAsState(); val absent by src.absent.collectAsState(); val level by BoilerAccess.flow.collectAsState()
                var alarms by remember(src) { mutableStateOf<List<AlarmRow>?>(null) }
                LaunchedEffect(src) { while (true) { src.alarms()?.let { alarms = it }; delay(if (alarms == null) 2000 else 6000) } }
                LaunchedEffect(Unit) { while (true) { BoilerAccess.level(); delay(5000) } }
                var grace by remember(src) { mutableStateOf(!src.isDemo) }; LaunchedEffect(src) { delay(7000); grace = false }   // pierwsze sekundy: laczenie, nie awaria
                val b = Boiler(src, vals, conn || grace, level, absent, alarms)
                CompositionLocalProvider(LocalBoiler provides b) {
                    Watchers()
                    Column(Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Horizontal))) {
                        Box(Modifier.weight(1f).fillMaxWidth(), contentAlignment = Alignment.TopCenter) {
                            AnimatedContent(Nav.stack.lastOrNull() ?: Nav.tab.name, Modifier.widthIn(max = 620.dp).fillMaxSize(), transitionSpec = {
                                val deeper = targetState.first().isLowerCase()
                                (fadeIn(tween(180)) + if (deeper) slideInHorizontally(tween(220)) { it / 10 } else slideInHorizontally(tween(0)) { 0 }) togetherWith fadeOut(tween(90))
                            }, label = "ekran") { key -> Screen(key) }
                            SnackBar(Modifier.align(Alignment.BottomCenter))
                        }
                        TabBar()
                    }
                    BackHandler(Nav.stack.isNotEmpty() || Nav.tab != Tab.HOME) { if (Nav.stack.isNotEmpty()) Nav.back() else Nav.pick(Tab.HOME) }
                    Nav.sheet?.let { body ->
                        val st = rememberModalBottomSheetState(skipPartiallyExpanded = true); val scope = rememberCoroutineScope()
                        fun close() { scope.launch { st.hide() }.invokeOnCompletion { if (Nav.sheet === body) Nav.sheet = null } }
                        ModalBottomSheet({ Nav.sheet = null }, sheetState = st, containerColor = p.surface, shape = RoundedCornerShape(topStart = 32.dp, topEnd = 32.dp), scrimColor = Color.Black.copy(alpha = .5f)) { SheetFrame { body { close() } } }
                    }
                }
            }
        }
    }
}

@Composable
fun SheetFrame(content: @Composable () -> Unit) = Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 24.dp).padding(bottom = 24.dp).imePadding(), verticalArrangement = Arrangement.spacedBy(16.dp)) { content() }

@Composable
fun SheetTitle(title: String, sub: String? = null) = Column { Text(title, color = pal.ink, style = T.head.copy(fontSize = 27.sp, lineHeight = 31.sp)); if (sub != null) { Spacer(Modifier.height(6.dp)); Note(sub) } }

/** Prace w tle: probki paliwa do prognozy i odswiezenie odczytow Domu. */
@Composable
private fun Watchers() {
    val src = boiler.src
    LaunchedEffect(src) { if (!src.isDemo) while (true) { delay(15_000); val r = src.read(listOf("0x2124")); r["0x2124"]?.takeIf { it > 0 }?.let { Ctl.fuelKeep(it / 10.0) }; delay(10 * 60_000L) } }
    LaunchedEffect(src) { Trend.run(src) }
}

@Composable
private fun TabBar() {
    Row(Modifier.fillMaxWidth().background(pal.bg).navigationBarsPadding().height(68.dp).padding(horizontal = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        for (t in Tab.entries) {
            val sel = Nav.tab == t; val c = if (sel) pal.ink else pal.ink3
            Column(Modifier.weight(1f).clip(RoundedCornerShape(20.dp)).clickable(role = Role.Tab) { Nav.pick(t) }.semantics { selected = sel }.padding(vertical = 7.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Box(Modifier.clip(RoundedCornerShape(14.dp)).background(if (sel) pal.raised else Color.Transparent).padding(horizontal = 18.dp, vertical = 4.dp)) { Ico(t.icon, 22.dp, c) }
                Spacer(Modifier.height(2.dp)); Text(t.label, color = c, style = T.tiny)
            }
        }
    }
}

@Composable
private fun SnackBar(modifier: Modifier) {
    val s = Nav.snack
    LaunchedEffect(s?.id) { if (s != null) { delay(if (s.undo != null || s.bad) 6500 else 3200); if (Nav.snack === s) Nav.snack = null } }
    var last by remember { mutableStateOf<Snack?>(null) }; if (s != null) last = s
    AnimatedVisibility(s != null, modifier.padding(horizontal = 14.dp, vertical = 8.dp), enter = slideInVertically { it } + fadeIn(), exit = slideOutVertically { it } + fadeOut()) {
        last?.let { x ->
            Row(Modifier.widthIn(max = 560.dp).fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(if (x.bad) pal.bad else pal.ink).padding(start = 18.dp, end = 6.dp).heightIn(min = 54.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(x.text, Modifier.weight(1f).padding(vertical = 12.dp), color = pal.onInk, style = T.small, maxLines = 4, overflow = TextOverflow.Ellipsis)
                val c = pal.onInk
                Text(if (x.undo != null) "Cofnij" else "OK", Modifier.clip(RoundedCornerShape(16.dp)).clickable { Nav.snack = null; x.undo?.invoke() }.padding(horizontal = 14.dp, vertical = 12.dp), color = c, style = T.strong.copy(fontSize = 15.sp))
            }
        }
    }
}

/** Ekran podrzedny: powrot, tytul, przewijana tresc. */
@Composable
fun Page(title: String, action: (@Composable RowScope.() -> Unit)? = null, content: @Composable ColumnScope.() -> Unit) = Column(Modifier.fillMaxSize().statusBarsPadding()) {
    Row(Modifier.fillMaxWidth().padding(start = 6.dp, end = 12.dp, top = 4.dp, bottom = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        IconBtn(Glyph.Back, "Wstecz") { Nav.back() }; Spacer(Modifier.width(4.dp))
        Text(title, Modifier.weight(1f), color = pal.ink, style = T.head.copy(fontSize = 25.sp, lineHeight = 29.sp), maxLines = 2); action?.invoke(this)
    }
    Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 14.dp).padding(top = 4.dp, bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(10.dp), content = content)
}
/** Ekran zakladki: duzy tytul bez powrotu. */
@Composable
fun TabPage(title: String, content: @Composable ColumnScope.() -> Unit) = Column(Modifier.fillMaxSize().statusBarsPadding().verticalScroll(rememberScrollState()).padding(horizontal = 14.dp).padding(top = 10.dp, bottom = 20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
    Text(title, Modifier.padding(start = 6.dp, bottom = 2.dp), color = pal.ink, style = T.head); content()
}

@Composable
private fun Screen(key: String) {
    val b = boiler
    when {
        key == Tab.HOME.name -> HomeScreen(); key == Tab.PLAN.name -> PlanScreen(); key == Tab.BOILER.name -> BoilerScreen(); key == Tab.MORE.name -> MoreScreen()
        key.startsWith("co") && key.length == 3 -> HeatScreen(key.last() - '0')
        key == "cwu" -> WaterScreen(); key == "bufor" -> BufferScreen(); key in listOf("solary", "magazyn", "kaskada") -> UnitScreen(key)
        key.startsWith("set:") -> SettingsScreen(key.removePrefix("set:")); key == "config" -> ConfigScreen(); key == "settings" -> SettingsHub()
        key == "alarms" -> AlarmsScreen(); key == "stats" -> StatsScreen(); key == "info" -> InfoScreen(); key == "tables" -> TablesScreen(); key == "outputs" -> OutputsScreen()
        key == "module" -> ModuleScreen(); key == "connect" -> ConnectScreen(); key == "bluetooth" -> BluetoothScreen(); key == "updates" -> UpdatesScreen(); key == "network" -> NetworkScreen(); key == "log" -> LogScreen(); key == "internet" -> InternetScreen(); key == "app" -> AppScreen()
        else -> Page("Nie ma takiego ekranu") { Note(b.src.toString()) }
    }
}
