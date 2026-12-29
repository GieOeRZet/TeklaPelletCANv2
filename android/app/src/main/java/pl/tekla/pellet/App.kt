package pl.tekla.pellet

import android.widget.Toast
import androidx.biometric.BiometricManager
import androidx.biometric.BiometricPrompt
import androidx.compose.ui.platform.LocalContext
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.Image
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.ui.draw.scale
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.text.drawText
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import dev.chrisbanes.haze.HazeState
import dev.chrisbanes.haze.hazeSource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import kotlinx.coroutines.launch
import kotlin.math.max
import kotlin.math.min

sealed class Dlg {
    object Pin : Dlg()
    object Mode : Dlg()
    object Fuel : Dlg()
    class Chart(val label: String, val pids: List<String>) : Dlg()   // okno charakterystyki 5 punktow (ChartDialog.kt)
    object Power : Dlg()
    class EditRow(val row: SetRow, val cur: Double?, val done: (Double) -> Unit) : Dlg()
    class EditCfg(val row: CfgRow, val done: (Double) -> Unit) : Dlg()
    object ClearAlarms : Dlg()   // rozkaz konfiguracja.request_reset_alarm_memory "Wyczyść alarmy" (z potwierdzeniem)
    class EditName(val row: SetRow, val cur: String, val done: (List<Pair<String, Double>>) -> Unit) : Dlg()
}

class Ui(val src: DataSource, val v: Map<String, Double>, val level: Int, val full: Boolean, val go: (String) -> Unit, val open: (Dlg) -> Unit, val toast: (String) -> Unit, val alarmActive: Boolean = false, val hist: List<Float> = emptyList(), val absent: Set<String> = emptySet()) {
    val m get() = Ctl.model
    /** PID nieobecny w kotle (wg modulu) - pozycja ma byc ukryta calkowicie. */
    fun gone(p: String?): Boolean = p != null && absent.isNotEmpty() && p in absent
    fun rowGone(r: SetRow): Boolean = r.pid != null && gone(r.pid)   // wiersz "Nazwa" (3 czesci) znika tylko gdy brak 1. czesci (pid wiersza) - jak w karcie HA
    fun n(p: String?): Double? = if (p == null) null else v[p]
}

/** Liczba obwodow CO z konfiguracji kotla (konfiguracja.heating_configuration). Jeden obwod = "CO" / okno "Ogrzewanie"; wiecej = numerowane ("CO 1", "Ogrzewanie - obwod 1"). */
fun coCount(v: Map<String, Double>): Int = (v["konfiguracja.heating_configuration"] ?: 1.0).toInt().coerceIn(0, 4)
fun coLabel(i: Int, v: Map<String, Double>): String = if (coCount(v) <= 1) "CO" else "CO $i"
fun fixCoTitle(t: String, v: Map<String, Double>): String { val m = Regex("^Ogrzewanie (\\d)$").matchEntire(t) ?: return t; return if (coCount(v) <= 1) "Ogrzewanie" else "Ogrzewanie - obwód ${m.groupValues[1]}" }

/** Kafelek zadanej jak w panelu Estyma (Home): liczba + ikona trybu wg RE (kociol kociol.program: 0 = zegar A bm133, 1 = zegar M bm135, 2 = AUTO bm122, 3 = MAN bm128; MEASURED, uzupelnienia_edytory_progi.json mode_labels_home; CO/CWU: ikona i nazwa trybu z program_modes).
 *  Podpis (AUTO/MAN dla kotla, nazwa trybu dla CO/CWU) jest NASZ (nie-RE; panel ma tylko ikony): sluzy jako opis dostepnosci i zostaje.
 *  Ten sam kafelek na wszystkich ekranach podrzednych; dotkniecie = to samo co wiersz "Tryb pracy" ponizej (okno wyboru trybu). */
@Composable
fun SetBadge(value: Double, icon: Int?, caption: String?, onClick: (() -> Unit)? = null) {
    val t = LocalTeklaGlassTheme.current
    val shape = RoundedCornerShape(8.dp)
    Row(Modifier.clip(shape).background(t.text.copy(alpha = 0.06f)).border(1.dp, t.text.copy(alpha = 0.14f), shape).then(if (onClick != null) Modifier.clickable { onClick() } else Modifier).padding(horizontal = 10.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        Text(if (value % 1.0 == 0.0) f1(value, 0) else f1(value, 1), color = t.text, fontSize = 22.sp, fontWeight = FontWeight.SemiBold)
        if (icon != null) Ic(icon, 20.dp)   // ikona panelu (RE)
        if (!caption.isNullOrBlank()) Text(caption, color = t.textSecondary, fontSize = 10.sp, fontWeight = FontWeight.Bold)
    }
}

/** Tryb pracy ekranu: PID, tabela trybow i aktualny tryb (kociol: kociol.program z wlasna tabela ikon panelu; CO/CWU: s.mode i program_modes). Wspolne dla kafelka zadanej i wiersza "Tryb pracy". */
fun screenModes(ui: Ui, s: ScreenDef): Triple<String?, List<ProgramMode>, Int?> {
    val pid = s.mode ?: if (s.id == "kociol") "kociol.program" else null
    val modes = if (s.id == "kociol") BoilerModes else ui.m.programModes
    return Triple(pid, modes, pid?.let { ui.n(it)?.toInt() })
}
fun screenModeRow(pid: String?, modes: List<ProgramMode>): SetRow? = pid?.let { SetRow(it, "Tryb pracy", 0, 0.0, 3.0, 1.0, 0.0, modes.map { m -> Opt(m.v, m.label) }) }

/** Zadana kotla przy strzalce: wynikowa kociol.set_result_temp (zakres 60..150), a gdy kociol zwraca wartosc spoza zakresu (postoj: 7) - zadana reczna kociol.set_manual_temp (decyzja wlasciciela). */
fun boilerSet(v: Map<String, Double>, pid: String?): Double? { val x = v[pid ?: return null]; return if (pid == "kociol.set_result_temp" && (x == null || x < 60.0)) v["kociol.set_manual_temp"] else x }

fun f1(x: Double?, d: Int = 1): String = if (x == null || x.isNaN()) "--" else if (d == 0) Math.round(x).toString() else String.format(java.util.Locale.US, "%.${d}f", x)
val PROGICON = listOf(133, 135, 122, 128, 120)
fun navTabs(v: Map<String, Double>): List<Triple<String, String, String>> {
    val out = mutableListOf(Triple("kociol", "Kocioł", "60"), Triple("palnik", "Palnik", "61"))
    val co = (v["konfiguracja.heating_configuration"] ?: 1.0).toInt().coerceIn(0, 4)
    if (co >= 1) out += Triple("co1", if (co >= 2) "CO1" else "CO", "62")
    if (co >= 2) out += Triple("co2", "CO2", "63")
    if ((v["konfiguracja.hot_water_configuration"] ?: 0.0) != 0.0) out += Triple("cwu", "CWU", "66")
    out += Triple("more", "Menu", "≡")
    return out
}

/** Kropki zasobnika i rezerwa wg RE (patrz FuelRe w Compat.kt): (liczba kropek, rezerwa). Zastepuje progi INFERENCE. */
fun fuelDots(fuel: Double, cap: Double, reserveFlag: Double?, legacyReserveKg: Double?): Pair<Int, Boolean> {
    val res = FuelRe.reserve(reserveFlag, fuel, legacyReserveKg)
    return (if (res) 0 else FuelRe.dots(FuelRe.px(fuel, cap))) to res
}

@Composable
fun TeklaApp() {
    Pal.systemDark = androidx.compose.foundation.isSystemInDarkTheme()
    val view = androidx.compose.ui.platform.LocalView.current
    androidx.compose.runtime.SideEffect { view.keepScreenOn = FwJob.busy }   // ekran nie gasnie w trakcie wgrywania firmware (uspiony telefon wstrzymuje Wi-Fi)
    androidx.compose.runtime.SideEffect {   // ikony paska stanu/nawigacji czytelne na jasnym i ciemnym tle
        val w = (view.context as? android.app.Activity)?.window
        if (w != null) androidx.core.view.WindowCompat.getInsetsController(w, view).apply { isAppearanceLightStatusBars = !Pal.dark; isAppearanceLightNavigationBars = !Pal.dark }
    }
    TeklaTheme {
        CompositionLocalProvider(LocalTeklaGlassTheme provides (if (Pal.dark) TeklaGlassTheme() else TeklaGlassLight)) {
            if (AppLock.isSet() && !Ctl.appUnlocked) { LockScreen { Ctl.appUnlocked = true }; return@CompositionLocalProvider }
            val src = Ctl.source ?: return@CompositionLocalProvider
            val ctx = Ctl.ctx
            val vals by src.values.collectAsState()
            val level by BoilerAccess.flow.collectAsState()
            LaunchedEffect(Unit) { while (true) { BoilerAccess.level(); delay(5000) } }
            val full by src.fullMode.collectAsState()
            val conn by src.connected.collectAsState()
            val boilerOk by src.boilerOk.collectAsState()
            val tabs = navTabs(vals)
            val frame = remember { mutableIntStateOf(0) }   // klatke animacji czytaja tylko aktywne wskazniki (LiveIndicator); tu bez odczytu, zeby caly ekran nie przebudowywal sie co 130 ms
            LaunchedEffect(Unit) { while (true) { delay(130); Ctl.awaitVisible(); frame.intValue++ } }
            val stack = remember { mutableStateListOf("home").also { l -> Ctl.startScreen?.let { if (it != "home") l.add(it) } } }
            var dlg by remember { mutableStateOf<Dlg?>(null) }
            val hist = remember(src) { mutableStateListOf<Float>().also { l ->
                if (src.isDemo) {
                    val base = (src.values.value["kociol.temp"] ?: 60.0).toFloat()
                    for (i in 0 until 120) l.add(base + 3.5f * kotlin.math.sin((i - 119) / 11.0).toFloat() - 1.5f)
                }
            } }
            LaunchedEffect(src) { while (true) { delay(15000); src.values.value["kociol.temp"]?.let { hist.add(it.toFloat()); while (hist.size > 120) hist.removeAt(0) } } }
            LaunchedEffect(src) {   // powiadomienie o nowej wersji (raz na uruchomienie): aplikacja i firmware modulu
                delay(6000); val a = Updates.latest()
                if (Updates.appUpdate(a)) Ctl.notify("Dostępna nowa wersja aplikacji ${a!!.version} (Ustawienia › Dostęp › Aktualizacje)")
                if (!src.isDemo) { val f = src.fwUpdateInfo(); if (f != null && f.third) Ctl.notify("Dostępna nowa wersja firmware modułu ${f.second} (Ustawienia › Dostęp › Aktualizacje)") }
            }
            var alarmActive by remember { mutableStateOf(false) }
            LaunchedEffect(src) { while (true) { src.alarms()?.let { l -> alarmActive = l.any { it.active || it.unconfirmed } }; delay(5000) } }
            fun go(s: String) {
                if (s == "home") { stack.clear(); stack.add("home") }
                else if (stack.last() != s) stack.add(s)
            }
            BackHandler(stack.size > 1) { stack.removeAt(stack.lastIndex) }
            val absentPids by src.absent.collectAsState()
            val ui = Ui(src, vals, level, full, ::go, { dlg = it }, { Toast.makeText(ctx, it, Toast.LENGTH_SHORT).show() }, alarmActive, hist.toList(), absentPids)
            val screen = stack.last()
            CompositionLocalProvider(LocalFrame provides frame) {
                val homeHaze = remember { HazeState() }
                Box(Modifier.fillMaxSize()) {
                    // Tlo: z motywu HA "Frosted Glass" (ciemne: frosted-glass-dark-background.jpg, kadr pionowy "center / cover");
                    // jasne = wersja wyprowadzona z ciemnego (ten sam uklad poswiat, jasne pastele). Pliki: res/raw/bg_dark_ha.webp, bg_light_ha.webp.
                    val bgBmp = remember(Pal.dark) {
                        runCatching { ctx.resources.openRawResource(if (Pal.dark) R.raw.bg_dark_ha else R.raw.bg_light_ha).use { android.graphics.BitmapFactory.decodeStream(it)?.asImageBitmap() } }.getOrNull()
                    }
                    Box(Modifier.fillMaxSize().background(LocalTeklaGlassTheme.current.background).hazeSource(state = homeHaze)) {
                        if (bgBmp != null) Image(bitmap = bgBmp, contentDescription = null, contentScale = ContentScale.Crop, modifier = Modifier.fillMaxSize())
                    }

                    CompositionLocalProvider(LocalHazeState provides homeHaze, LocalHazeOpt provides homeHaze) {
                        Scaffold(
                            containerColor = Color.Transparent,
                            topBar = { if (screen == "home") GlassHomeHeader(ui, conn, boilerOk) else TopBar(ui, screen, conn, src.isDemo, boilerOk) },
                            bottomBar = {
                                if (screen != "home") GlassBottomBar(ui, screen, Modifier.padding(horizontal = 10.dp).offset(y = (-15).dp))   // jak na Pulpicie: 10 dp z boku i ta sama wysokosc paska (zmierzone na zrzutach CI)
                            }
                        ) { pad ->
                            Box(Modifier.padding(pad).fillMaxSize()) {
                                if (screen == "home") {
                                    Box(
                                        Modifier.fillMaxSize().padding(horizontal = 10.dp, vertical = 7.dp)
                                    ) {
                                        key(screen) { Body(ui, screen) }
                                    }
                                } else if (ui.m.screens.containsKey(screen)) {
                                    // ekrany podrzedne (kociol, palnik, CO, CWU...): kafel na gorze zablokowany, pod nim przewijane nastawy
                                    Column(Modifier.fillMaxSize().padding(start = 10.dp, end = 10.dp, top = 7.dp, bottom = 12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {   // jak Pulpit: 10 dp z boku, 7 dp od naglowka
                                        key(screen) { ScreenTile(ui, ui.m.screens[screen]!!) }
                                        Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                                            key(screen) { ScreenSettings(ui, ui.m.screens[screen]!!) }
                                        }
                                    }
                                } else {
                                    Column(
                                        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp),
                                        verticalArrangement = Arrangement.spacedBy(10.dp)
                                    ) {
                                        key(screen) { Body(ui, screen) }
                                    }
                                }
                            }
                        }
                    }
                }
                dlg?.let { Dialogs(ui, it) { dlg = null } }
            }
        }
    }
}

@Composable
fun TopBar(ui: Ui, screen: String, conn: Boolean, demo: Boolean, boilerOk: Boolean) {
    if (screen == "home") return
    val title = when {
        screen == "more" -> "Menu"
        screen == "module" -> "Moduł ESP"
        screen == "log" -> "Dziennik"
        screen == "appset" -> "Ustawienia aplikacji"
        screen == "tabele" -> "Tabele nastaw"
        screen.startsWith("set:") -> "Nastawy"
        screen.startsWith("sched:") -> "Harmonogram"
        else -> fixCoTitle(ui.m.screens[screen]?.title ?: ui.m.menu.firstOrNull { ui.m.routeOf(it) == screen }?.title ?: screen, ui.v)
    }
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(Unit) { while (true) { delay(1000); now = System.currentTimeMillis() } }
    val t = LocalTeklaGlassTheme.current
    Row(
        Modifier.fillMaxWidth()
            .statusBarsPadding().height(44.dp)   // ta sama wysokosc co naglowek Pulpitu => glowny kafel zaczyna sie na tej samej wysokosci na wszystkich ekranach
            .padding(horizontal = 14.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(Modifier.weight(1f)) {
            Text(title, color = Txt, fontSize = 17.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis)
            Text(java.text.SimpleDateFormat("EEE, d MMM · HH:mm", java.util.Locale("pl")).format(now), color = Mut, fontSize = 11.sp)
        }
        // poziom dostepu: klucz z cyfra (bitmapy panelu 91-93) tylko gdy odblokowany; na poziomie 0 nic nie widac (dotyk w to miejsce otwiera okno PIN)
        if (ui.level in 1..3) Box(Modifier.glassFace(RoundedCornerShape(20.dp), radius = 16.dp).clickable { ui.open(Dlg.Pin) }.padding(horizontal = 12.dp, vertical = 5.dp)) { Ic(90 + ui.level, 24.dp, tint = if (!Pal.dark) Color(0xFF3F4E5A) else null) }
        else Box(Modifier.size(44.dp, 34.dp).clickable { ui.open(Dlg.Pin) })
        Spacer(Modifier.width(6.dp))
        Chip(if (demo) "Demo" else if (!conn) "Brak połączenia" else if (!boilerOk) "Kocioł nie odpowiada" else "Połączono", if (demo) Warn else if (conn && boilerOk) Okc else Bad) { ui.go("appset") }   // stan polaczenia: zolty = tryb demo (brak sparowanego modulu), zielony = polaczono, czerwony = brak polaczenia

    }
}
@Composable
fun Chip(t: String, dot: Color, click: () -> Unit) {
    Row(Modifier.glassFace(RoundedCornerShape(20.dp)).clickable(onClick = click).padding(horizontal = 10.dp, vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.size(7.dp).background(dot, RoundedCornerShape(4.dp))); if (t.isNotEmpty()) { Spacer(Modifier.width(6.dp)); Text(t, color = Mut, fontSize = 12.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, softWrap = false) }
    }
}

@Composable
fun Card(title: String?, modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) {
    val t = LocalTeklaGlassTheme.current
    Column(
        modifier.fillMaxWidth()
            .glassFace(RoundedCornerShape(18.dp), radius = 18.dp, depth = true, hazeState = LocalHazeOpt.current)   // ta sama szklana tafla co kafle Pulpitu
            .padding(14.dp)
    ) {
        if (title != null) {
            Text(title.uppercase(), color = t.textSecondary, fontSize = 11.sp, letterSpacing = 0.9.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(8.dp))
        }
        content()
    }
}

@Composable
fun RowItem(label: String, value: String, locked: Boolean = false, click: (() -> Unit)? = null) = RowItemV(label, value, locked, click, null)

/** RowItem z opcjonalnym kolorem wartosci (np. czerwona nazwa modelu kotla na ekranie INFO). */
@Composable
fun RowItemV(label: String, value: String, locked: Boolean, click: (() -> Unit)?, valueColor: Color?) {
    Row(Modifier.fillMaxWidth().then(if (click != null) Modifier.clickable(onClick = click) else Modifier).padding(vertical = 13.dp, horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(label + if (locked) " 🔒" else "", color = if (locked) Mut else Txt, fontSize = 15.sp, modifier = Modifier.weight(1f))
        Text(value, color = valueColor ?: Txt, fontWeight = FontWeight.SemiBold, fontSize = 15.sp)
    }
    HorizontalDivider(color = Line)
}

/** Wiersz odczytu "brak danych" wg RE (Kaskada, slave bez danych): tekst czerwony (#ff0000) migajacy, widoczny/ukryty co `blinkMs` (RE: 20 tikow = 500 ms, INFERENCE). Uklad jak RowItem. */
@Composable
fun NoDataRow(label: String, text: String, blinkMs: Long) {
    var on by remember { mutableStateOf(true) }
    LaunchedEffect(blinkMs) { while (true) { delay(blinkMs); on = !on } }
    Row(Modifier.fillMaxWidth().padding(vertical = 13.dp, horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(label, color = Txt, fontSize = 15.sp, modifier = Modifier.weight(1f))
        Text(text, color = Color(0xFFFF0000), fontWeight = FontWeight.SemiBold, fontSize = 15.sp, modifier = Modifier.alpha(if (on) 1f else 0f))
    }
    HorizontalDivider(color = Line)
}

@Composable
fun BigValue(v: String, unit: String) { Row(verticalAlignment = Alignment.Bottom) { Text(v, color = Txt, fontSize = 46.sp, fontWeight = FontWeight.Light); Text(unit, color = Acc, fontSize = 18.sp, modifier = Modifier.padding(start = 3.dp, bottom = 6.dp)) } }

@Composable
fun Body(ui: Ui, screen: String) {
    when {
        screen == "home" -> GlassHome(ui, Ctl.source?.connected?.value ?: false)
        screen == "more" -> MoreView(ui)
        screen == "appset" -> AppSettings(ui)
        screen == "tabele" -> TabeleNastawView(ui)
        screen == "config" -> ConfigView(ui)
        screen == "alarms" -> AlarmsView(ui)
        screen == "info" -> InfoView(ui)
        screen == "stats" -> ListView(ui, "0x11|STATYSTYKI|inst1", readOnly = true)
        screen == "network" -> NetworkView(ui)
        screen == "circuits" -> CircuitsView(ui)
        screen == "module" -> ModuleView(ui)
        screen == "internet" -> InternetView(ui)
        screen == "log" -> LogView(ui)
        screen == "outtest" -> OutTestView(ui)
        screen.startsWith("set:") -> ListView(ui, screen.removePrefix("set:"))
        screen.startsWith("sched:") -> SchedView(ui, screen.removePrefix("sched:"))
        ui.m.screens.containsKey(screen) -> ScreenView(ui, ui.m.screens[screen]!!)
        else -> Text("Brak ekranu: $screen", color = Mut)
    }
}

@Composable
fun BoilerImage(ui: Ui) {
    val id = ui.m.boilerImages[ui.n("kociol.image_selector")?.toInt() ?: 2] ?: 12
    Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) { Ic(id, 170.dp) }
}

@Composable
fun BarView(ui: Ui, cells0: List<Cell>, compact: Boolean = false, start: Boolean = false, mini: Boolean = false) {
    val cells = cells0.filter { IndicatorMemory.visible(ui, it) }
    if (cells.isEmpty()) return
    Row((if (compact) Modifier.fillMaxWidth().padding(top = 8.dp) else Modifier.fillMaxWidth().padding(top = 12.dp).background(Panel2, RoundedCornerShape(12.dp)).border(1.dp, Line, RoundedCornerShape(12.dp)).padding(10.dp).heightIn(min = 66.dp)), horizontalArrangement = if (mini) Arrangement.spacedBy(0.dp, Alignment.CenterHorizontally) else if (compact && !start) Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally) else Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.Top) {
        for (c in cells) {
            val s = ui.n(c.p)?.toInt() ?: 0
            // stan 0: statyczny blady slad ikony (jak wypalenie na wyswietlaczu), bez animacji; stały układ komórki => ikony zawsze na tej samej wysokości
            Column(Modifier.width(if (mini) 26.dp else 44.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Box(Modifier.size(if (mini) 26.dp else 32.dp), contentAlignment = Alignment.Center) { LiveIndicator(ui.m, c, s) { if (mini) minOf(it.dp, 20) else it.dp } }
            }
        }
    }
}

class IxData(val label: String, val value: String, val on: Boolean, val color: Color)
val CCLOSE = Color(0xFF5AB4FF); val COPEN = Color(0xFFFF5D5D)

/** Delikatny wskaźnik wyjścia: mała kropka (świeci kolorem funkcji gdy aktywne, inaczej ledwie widoczna) + drobna etykieta. Mieszacz: O (otwieranie, czerwony) / Z (zamykanie, niebieski). */
@Composable
fun Ix(d: IxData) {
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
        Box(Modifier.size(6.dp).drawBehind { if (d.on) drawCircle(d.color.copy(alpha = 0.35f), radius = size.minDimension * 0.95f); drawCircle(if (d.on) d.color else Mut.copy(alpha = .35f)) })
        Text(d.label, color = if (d.on) Txt else Mut, fontSize = 10.5.sp, maxLines = 1, softWrap = false)
        if (d.value.isNotEmpty()) Text(d.value, color = d.color, fontSize = 10.5.sp, fontWeight = FontWeight.Bold, maxLines = 1)
    }
}

fun barIx(ui: Ui, c: Cell, id: String): IxData? {
    if (ui.n(c.p) == null) return null     // wyjście nie istnieje (kocioł nie zwraca danych) - bez wskaźnika
    val v = ui.n(c.p)?.toInt() ?: 0; val on = v != 0
    return when (c.k) {
        "mixer" -> IxData("Mieszacz", if (v == 1) "Z" else if (v == 2) "O" else "", on, if (v == 1) CCLOSE else COPEN)
        "pump" -> IxData(c.l ?: "Pompa", "", on, Okc)
        "grate" -> IxData("Ruszt", if (v == 1) "◀" else if (on) "▶" else "", on, Okc)
        else -> {
            var value = ""
            if (c.n != null && on) { val x = ui.n(c.n) ?: 0.0; value = if (c.hm) { val mi = Math.round(x).toInt(); "${mi / 60}:${(mi % 60).toString().padStart(2, '0')}" } else if (c.nd) f1(x, 1) + " s" else if (x != 0.0) Math.round(x).toString() + "%" else "" }
            IxData(c.l ?: "Wyjście", value, on, if (id == "palnik") Acc2 else Okc)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun IxRow(items: List<IxData>) { FlowRow(horizontalArrangement = Arrangement.spacedBy(12.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) { for (d in items) Ix(d) } }

@Composable
fun KvRow(l: String, v: String) {
    Row(Modifier.fillMaxWidth().padding(top = 6.dp), horizontalArrangement = Arrangement.SpaceBetween) { Text(l, color = Mut, fontSize = 12.5.sp, modifier = Modifier.weight(1f)); Text(v, color = Txt, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, maxLines = 1) }
}

val CardShape = RoundedCornerShape(18.dp)
val CardBrush: Brush get() = if (Pal.dark) Brush.verticalGradient(listOf(Color(0xFF1B2833), Color(0xFF15202A))) else Brush.verticalGradient(listOf(Color(0xFFFFFFFF), Color(0xFFF1F5F8)))

/** Karta/kafel z cienką linią LED przy górnej krawędzi (kolor stanu; gdy null - wygaszona). */
@Composable
fun GlowCard(modifier: Modifier, led: Color?, click: (() -> Unit)?, content: @Composable ColumnScope.() -> Unit) {
    Box(modifier.glassFace(CardShape).then(if (click != null) Modifier.clickable(onClick = click) else Modifier)) {
        Box(Modifier.align(Alignment.TopCenter).fillMaxWidth(0.64f).height(2.dp).background(Brush.horizontalGradient(listOf(Color.Transparent, led ?: Mut.copy(alpha = .35f), Color.Transparent))))
        Column(Modifier.fillMaxSize().padding(horizontal = 13.dp, vertical = 11.dp), content = content)
    }
}

@Composable
fun Tile(title: String, modeIcon: Int?, led: Color?, modifier: Modifier, go: () -> Unit, ixs: List<IxData>, value: @Composable () -> Unit) {
    GlowCard(modifier.heightIn(min = 100.dp), led, go) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) { Text(title.uppercase(), color = Mut, fontSize = 11.5.sp, fontWeight = FontWeight.SemiBold, letterSpacing = 0.4.sp, modifier = Modifier.weight(1f)); if (modeIcon != null) Ic(modeIcon, 17.dp) }
        Spacer(Modifier.height(4.dp)); value(); Spacer(Modifier.weight(1f).heightIn(min = 6.dp)); if (ixs.isNotEmpty()) IxRow(ixs)
    }
}

@Composable
fun BigNum(big: String, small: String = "", size: Int = 26) {
    Row(verticalAlignment = Alignment.Bottom) { Text(big, color = Txt, fontSize = size.sp, fontWeight = FontWeight.Light, style = androidx.compose.ui.text.TextStyle(fontFeatureSettings = "tnum")); if (small.isNotEmpty()) Text(small, color = Mut, fontSize = 12.sp, modifier = Modifier.padding(start = 3.dp, bottom = 3.dp)) }
}

fun tileTitle(id: String, s: ScreenDef) = if (id.startsWith("co") && id.length == 3) "CO ${id.last()}" else if (id == "cwu") "CWU" else s.title   // (kafle starego widoku; nazwy CO: coLabel)

@Composable
fun SysTile(ui: Ui, id: String, modifier: Modifier) {
    val s = ui.m.screens.getValue(id)
    val active = (id.startsWith("co") || id == "cwu") && (ui.n(s.mode)?.toInt() ?: 0) > 0
    val mi = s.mode?.let { m -> ui.m.programModes.firstOrNull { it.v == (ui.n(m)?.toInt() ?: -1) }?.icon }
    Tile(tileTitle(id, s), mi, if (active) (if (Pal.dark) Color(0xFFE8E8EE) else Acc) else null, modifier, { ui.go(id) }, s.bar.mapNotNull { barIx(ui, it, id) }) {
        if (s.state != null) Text(ui.m.statusTables[s.state]?.getOrNull(ui.n(s.stateP ?: s.big)?.toInt() ?: 0) ?: "?", color = Txt, fontSize = 20.sp, fontWeight = FontWeight.Medium)
        else if (s.big != null) BigNum(f1(ui.n(s.big)), (if (s.bigUnit == "°C") "°" else s.bigUnit) + (if (s.pill != null) " / ${f1(ui.n(s.pill), 0)}°" else ""))
    }
}

/** Zbiornik paliwa: szklany zasobnik z płynnym poziomem napełnienia od dołu. */
@Composable
fun HopperIcon(
    level: Float,
    empty: Boolean,
    w: androidx.compose.ui.unit.Dp = 40.dp,
    h: androidx.compose.ui.unit.Dp = 48.dp
) {
    Canvas(Modifier.size(w, h)) {
        val sc = size.width / 40f
        val outline = if (Pal.dark) Color(0xFFB8C0C8) else Color(0xFF55636E)
        val fill = Acc2
        val stroke = 1.8f * sc
        val left = 5f * sc
        val top = 5f * sc
        val width = 30f * sc
        val height = 36f * sc
        val bottom = top + height

        // Ikona ma czytać się jak szklany pojemnik z płynem:
        // ciągłe wypełnienie od dołu, bez pelletowych kropek.
        drawRoundRect(
            color = outline.copy(alpha = .80f),
            topLeft = Offset(left, top),
            size = Size(width, height),
            cornerRadius = androidx.compose.ui.geometry.CornerRadius(5f * sc),
            style = Stroke(stroke)
        )
        drawRoundRect(
            color = outline.copy(alpha = .28f),
            topLeft = Offset(left + 3f * sc, top + 1f * sc),
            size = Size(width - 6f * sc, 3f * sc),
            cornerRadius = androidx.compose.ui.geometry.CornerRadius(1.5f * sc),
            style = Stroke(1f * sc)
        )

        val pct = level.coerceIn(0f, 1f)
        if (pct > 0f) {
            val innerLeft = left + stroke
            val innerRight = left + width - stroke
            val innerTop = top + stroke
            val innerBottom = bottom - stroke
            val fillHeight = (innerBottom - innerTop) * pct
            val fillTop = innerBottom - fillHeight

            clipRect(innerLeft, innerTop, innerRight, innerBottom) {
                drawRect(
                    brush = Brush.verticalGradient(
                        colors = listOf(
                            fill.copy(alpha = .36f),
                            fill.copy(alpha = .16f),
                            fill.copy(alpha = .10f)
                        ),
                        startY = fillTop,
                        endY = innerBottom
                    ),
                    topLeft = Offset(innerLeft, fillTop),
                    size = Size(innerRight - innerLeft, fillHeight)
                )

                // Spokojna powierzchnia „cieczy” — delikatna fala zamiast kropek.
                val wave = androidx.compose.ui.graphics.Path().apply {
                    moveTo(innerLeft, fillTop + 1.5f * sc)
                    cubicTo(
                        innerLeft + (innerRight-innerLeft) * .22f, fillTop - 1.0f * sc,
                        innerLeft + (innerRight-innerLeft) * .42f, fillTop + 3.0f * sc,
                        innerLeft + (innerRight-innerLeft) * .62f, fillTop + 1.0f * sc
                    )
                    cubicTo(
                        innerLeft + (innerRight-innerLeft) * .78f, fillTop - .5f * sc,
                        innerLeft + (innerRight-innerLeft) * .90f, fillTop + 2.0f * sc,
                        innerRight, fillTop + 1.0f * sc
                    )
                }
                drawPath(
                    wave,
                    color = fill.copy(alpha = .72f),
                    style = Stroke(width = 1.25f * sc, cap = androidx.compose.ui.graphics.StrokeCap.Round)
                )
            }
        }

        if (empty) {
            drawLine(
                color = Acc2.copy(alpha = .72f),
                start = Offset(left + 5f * sc, bottom - 5f * sc),
                end = Offset(left + width - 5f * sc, bottom - 5f * sc),
                strokeWidth = 1.4f * sc
            )
        }
    }
}


@Composable
fun FuelTile(ui: Ui, modifier: Modifier) {
    val fuel = ui.n("statystyki.how_much_fuel_left_in_tank") ?: 0.0; val cap = ui.n("konfiguracja.tank_capacity") ?: 0.0; val empty = FuelRe.reserve(ui.n("magazyn.is_fuel_reserve"), fuel, ui.n("konfiguracja.fuel_reserve")); val level = FuelRe.level(fuel, cap, empty)
    Tile("Paliwo", null, if (empty) Acc2 else null, modifier, { ui.open(Dlg.Fuel) }, listOf(IxData(if (empty) "rezerwa" else "z ${f1(cap, 0)} kg", "", empty, Acc2))) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) { HopperIcon(level, empty); BigNum(f1(fuel, 0), "kg") }
    }
}

@Composable
fun PowerTile(ui: Ui, modifier: Modifier, wide: Boolean = false) {
    val on = ui.n("kociol.on_off") != 0.0; val prog = PROGICON[if (on) min((ui.n("kociol.program") ?: 0.0).toInt(), 4) else 4]
    if (wide) { GlowCard(modifier, if (on) Okc else null, { ui.go("kociol") }) {   // samotny kafel w ostatnim wierszu: jedna kompaktowa linia
        Row(Modifier.fillMaxSize(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Column(Modifier.weight(1f)) { Text("ZASILANIE", color = Mut, fontSize = 11.5.sp, fontWeight = FontWeight.SemiBold, letterSpacing = 0.4.sp); Text(if (on) "Włączone" else "Wyłączone", color = Txt, fontSize = 19.sp, fontWeight = FontWeight.Medium) }
            Ix(IxData("Kocioł", "", on, Okc)); Ic(prog, 22.dp)
        } }; return }
    Tile("Zasilanie", prog, if (on) Okc else null, modifier, { ui.go("kociol") }, listOf(IxData("Kocioł", "", on, Okc))) { Text(if (on) "Włączone" else "Wyłączone", color = Txt, fontSize = 19.sp, fontWeight = FontWeight.Medium) }
}

@Composable
fun TileGrid(ui: Ui, entries: List<String>, rowH: androidx.compose.ui.unit.Dp = 116.dp) {
    for (pair in entries.chunked(2)) {
        Row(Modifier.height(if (pair.size == 1) 70.dp else rowH), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            for (id in pair) { val m = if (pair.size == 1) Modifier.fillMaxWidth().fillMaxHeight() else Modifier.weight(1f).fillMaxHeight(); when (id) { "fuel" -> FuelTile(ui, m); "power" -> PowerTile(ui, m, pair.size == 1); else -> SysTile(ui, id, m) } }
        }
    }
}

fun visibleTileIds(ui: Ui): List<String> = ui.m.menu.filter { ui.m.menuVisible(it, ui.v, ui.level) }.mapNotNull { ui.m.routeOf(it) }.filter { it != "kociol" && it != "palnik" && ui.m.screens.containsKey(it) }

@Composable
fun CircuitsView(ui: Ui) {
    val ids = visibleTileIds(ui).filter { (it.startsWith("co") && it.length == 3) || it == "cwu" }
    if (ids.isEmpty()) Text("Brak skonfigurowanych obwodów", color = Mut) else TileGrid(ui, ids)
}

@Composable
fun Spark(hist: List<Float>, set: Float?, modifier: Modifier) {
    Canvas(modifier) {
        if (hist.size < 2) return@Canvas
        val lo = minOf(hist.min(), set ?: hist.min()) - 1f; val hi = maxOf(hist.max(), set ?: hist.max()) + 1f; val span = (hi - lo).coerceAtLeast(1f)
        fun px(i: Int): Float = size.width * i / (hist.size - 1)
        fun py(v: Float): Float = size.height * (1f - (v - lo) / span)
        val line = androidx.compose.ui.graphics.Path().apply { moveTo(px(0), py(hist[0])); for (i in 1 until hist.size) lineTo(px(i), py(hist[i])) }
        val fill = androidx.compose.ui.graphics.Path().apply { addPath(line); lineTo(size.width, size.height); lineTo(0f, size.height); close() }
        drawPath(fill, Brush.verticalGradient(listOf(Acc.copy(alpha = 0.22f), Color.Transparent)))
        if (set != null) drawLine(Mut, Offset(0f, py(set)), Offset(size.width, py(set)), 1.dp.toPx(), pathEffect = androidx.compose.ui.graphics.PathEffect.dashPathEffect(floatArrayOf(8f, 8f)))
        drawPath(line, Acc2, style = Stroke(1.6.dp.toPx(), cap = androidx.compose.ui.graphics.StrokeCap.Round, join = androidx.compose.ui.graphics.StrokeJoin.Round))
        drawCircle(Acc2, 3.dp.toPx(), Offset(size.width, py(hist.last())))
    }
}

@Composable
fun HomeView(ui: Ui) {
    val t = ui.n("kociol.temp"); val set = ui.n("kociol.set_result_temp"); val bs = ui.n("palnik.state")?.toInt() ?: 0
    val on = ui.n("kociol.on_off") != 0.0; val prog = PROGICON[if (on) min((ui.n("kociol.program") ?: 0.0).toInt(), 4) else 4]
    val run = bs in 1..8; val solar = (ui.n("konfiguracja.solar_configuration") ?: 0.0) != 0.0; val buffer = (ui.n("konfiguracja.buffer_configuration") ?: 0.0) != 0.0
    val fuel = ui.n("statystyki.how_much_fuel_left_in_tank") ?: 0.0; val cap = ui.n("konfiguracja.tank_capacity") ?: 0.0; 
    val (dots, emptyFuel) = fuelDots(fuel, cap, ui.n("magazyn.is_fuel_reserve"), ui.n("konfiguracja.fuel_reserve")); val wx = ui.n("konfiguracja.outside_temperature")
    val mode = ui.m.statusTables["burner"]?.getOrNull(bs) ?: "—"
    val entries = (visibleTileIds(ui).filter { it != "kociol" && it != "palnik" } + listOf("fuel")).distinct()
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal=2.dp, vertical=4.dp), verticalAlignment=Alignment.CenterVertically) {
            Box(Modifier.size(36.dp).clip(RoundedCornerShape(10.dp)).background(Panel2).border(1.dp,Line,RoundedCornerShape(10.dp)).clickable{ui.go("more")}, contentAlignment=Alignment.Center){Text("≡",color=Txt,fontSize=21.sp)}
            Spacer(Modifier.width(9.dp)); var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
            LaunchedEffect(Unit){while(true){delay(1000);now=System.currentTimeMillis()}}
            Column(Modifier.weight(1f)){Text(if(ui.src.isDemo)"TeklaPellet" else Ctl.activeName(),color=Txt,fontSize=14.sp,fontWeight=FontWeight.SemiBold,maxLines=1);Text(java.text.SimpleDateFormat("EEE, d MMM",java.util.Locale("pl")).format(now),color=Mut,fontSize=10.sp)}
            if(ui.alarmActive){Ic(78,17.dp);Spacer(Modifier.width(8.dp))}
            Box(Modifier.size(8.dp).background(if(ui.src.isDemo)Warn else if(Ctl.source?.connected?.value==true&&ui.src.boilerOk.value)Okc else Bad,RoundedCornerShape(4.dp)));Spacer(Modifier.width(10.dp))
            Text(java.text.SimpleDateFormat("HH:mm",java.util.Locale("pl")).format(now),color=Acc2,fontSize=19.sp,fontWeight=FontWeight.SemiBold)
        }
        GlowCard(Modifier.fillMaxWidth().heightIn(min=300.dp,max=340.dp),if(run)Warn else null,{ui.go("kociol")}){
            Row(Modifier.fillMaxWidth(),verticalAlignment=Alignment.CenterVertically){
                Box(Modifier.weight(1.35f).aspectRatio(1f),contentAlignment=Alignment.Center){
                    Canvas(Modifier.fillMaxSize().padding(4.dp)){val sw=size.width*.055f;val d=size.minDimension-sw;val frac=(((t?:20.0)-20.0)/70.0).coerceIn(.02,1.0).toFloat();drawArc(Color(0xFF1D1D23),135f,270f,false,Offset(sw/2,sw/2),Size(d,d),style=Stroke(sw,cap=androidx.compose.ui.graphics.StrokeCap.Round));drawArc(Brush.sweepGradient(listOf(Acc,Warn,Acc)),135f,270f*frac,false,Offset(sw/2,sw/2),Size(d,d),style=Stroke(sw,cap=androidx.compose.ui.graphics.StrokeCap.Round))}
                    Column(horizontalAlignment=Alignment.CenterHorizontally){Row(verticalAlignment=Alignment.Top){Text(f1(t,1),color=Txt,fontSize=44.sp,fontWeight=FontWeight.Light);Text("°C",color=Acc,fontSize=12.sp,modifier=Modifier.padding(top=5.dp,start=2.dp))};Text(mode,color=Acc2,fontSize=14.sp,fontWeight=FontWeight.SemiBold);Text("zadana " + f1(set,0) + " °C",color=Mut,fontSize=10.sp)}
                }
                Column(Modifier.weight(.95f).padding(end=4.dp),verticalArrangement=Arrangement.spacedBy(9.dp)){KvRow("Moc palnika",f1(ui.n("palnik.power"),0)+" %");KvRow("Spalanie",f1(ui.n("palnik.fuel_consumption"),1)+" kg/h");if((ui.n("konfiguracja.return_to_boiler_temperature_sensor")?:0.0)!=0.0)KvRow("Powrót",f1(ui.n("kociol.return_temp"),1)+" °C");if((ui.n("konfiguracja.pressure_sensor")?:0.0)!=0.0)KvRow("Ciśnienie",f1(ui.n("kociol.pressure"),0)+" mbar");KvRow("Palnik",f1(ui.n("palnik.feeder_temperature"),0)+" °C")}
            }
            Spacer(Modifier.height(5.dp));IxRow(ui.m.screens.getValue("palnik").bar.mapNotNull{barIx(ui,it,"palnik")}+ui.m.screens.getValue("kociol").bar.filter{it.k!="anim"}.mapNotNull{barIx(ui,it,"kociol")})
            if(ui.hist.size>=2){Spacer(Modifier.height(5.dp));Row(Modifier.fillMaxWidth()){Text("Temperatura kotła",color=Mut,fontSize=10.sp,modifier=Modifier.weight(1f));Text("trend",color=Color(0xFF5D5D68),fontSize=10.sp)};Spark(ui.hist,set?.toFloat(),Modifier.fillMaxWidth().height(32.dp))}
        }
        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.spacedBy(10.dp)){
            GlowCard(Modifier.weight(1f).height(92.dp),null,null){Text("ZEWN.",color=Mut,fontSize=9.sp,letterSpacing=.8.sp);BigNum(f1(wx,0),"°C",27);Text(if((ui.n("system.is_summer_time")?:0.0)==1.0)"AUTO" else "RĘCZNY",color=OnAcc,fontSize=9.sp,fontWeight=FontWeight.Bold,modifier=Modifier.padding(horizontal=8.dp,vertical=3.dp).background(Acc,RoundedCornerShape(6.dp)))}
            GlowCard(Modifier.weight(1f).height(92.dp),if(on)Okc else null,{ui.go("kociol")} ){Text("ZASILANIE",color=Mut,fontSize=9.sp,letterSpacing=.8.sp);Text(if(on)"Włączone" else "Wyłączone",color=Txt,fontSize=18.sp,fontWeight=FontWeight.Medium);Row(verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.spacedBy(7.dp)){Ix(IxData("Kocioł","",on,Okc));Ic(prog,20.dp)}}
        }
        if(entries.isNotEmpty())TileGrid(ui,entries,112.dp)
        if(ui.src.isDemo&&Ctl.devices.isEmpty()){GlowCard(Modifier.fillMaxWidth(),Warn,null){Row(verticalAlignment=Alignment.CenterVertically){Column(Modifier.weight(1f)){Text("TRYB DEMO",color=Warn,fontSize=10.sp,fontWeight=FontWeight.Bold,letterSpacing=.8.sp);Text("Połącz aplikację z własnym modułem",color=Txt,fontSize=14.sp,fontWeight=FontWeight.Medium);Text("Dane powyżej są demonstracyjne.",color=Mut,fontSize=11.sp)};GlassButton({ui.go("appset")}){Text("Połącz")}}}}
        if(solar||buffer){Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.spacedBy(10.dp)){if(solar)GlowCard(Modifier.weight(1f).height(70.dp),Okc,{ui.go("more")}){Text("SOLARY",color=Mut,fontSize=9.sp);Text("Aktywne",color=Txt,fontSize=14.sp)};if(buffer)GlowCard(Modifier.weight(1f).height(70.dp),Okc,{ui.go("more")}){Text("BUFOR",color=Mut,fontSize=9.sp);Text("Aktywny",color=Txt,fontSize=14.sp)}}}
    }
}
@Composable
fun Led(t: String, on: Boolean, c: Color) {
    Column(horizontalAlignment = Alignment.CenterHorizontally) { Box(Modifier.size(34.dp, 7.dp).background(if (on) c else Mut.copy(alpha = .35f), RoundedCornerShape(4.dp))); Text(t, color = Mut, fontSize = 11.sp) }
}

/** Grafika ekranu jak w panelu Estyma (kociol wg kociol.image_selector, palnik, grzejnik CO, zasobnik CWU/bufor, solary, magazyn). */
@Composable
fun PanelArt(ui: Ui, s: ScreenDef, artH: Int = 130) {
    if (s.image) { val id = ui.m.boilerImages[ui.n("kociol.image_selector")?.toInt() ?: 2] ?: 12; Ic(id, artH.dp); return }
    val res = when {
        s.id == "palnik" -> R.drawable.panel_burner
        s.id.startsWith("co") -> R.drawable.panel_radiator
        s.id == "cwu" -> R.drawable.panel_tank_cwu
        s.id == "bufor" -> R.drawable.panel_tank_buffer
        s.id == "solary" -> R.drawable.panel_solar
        s.id == "magazyn" -> R.drawable.panel_warehouse
        else -> 0
    }
    if (res != 0) Image(androidx.compose.ui.res.painterResource(res), null, Modifier.fillMaxWidth().height(artH.dp), contentScale = ContentScale.Fit)
}

/** Miniatura dobowego harmonogramu (0-24 h) dzisiejszego dnia, jak przycisk z paskiem czasu w panelu; dotkniecie otwiera harmonogram. */
@Composable
fun SchedMini(ui: Ui, id: String, framed: Boolean = true) {
    val c = ui.m.circuits.firstOrNull { it.id == id } ?: return
    val day = (java.util.Calendar.getInstance().get(java.util.Calendar.DAY_OF_WEEK) + 5) % 7   // pon=0 .. nie=6
    val pid = c.pids.getOrNull(day) ?: return
    var mask by remember(pid) { mutableIntStateOf(0) }
    LaunchedEffect(pid) { mask = ui.src.read(listOf(pid))[pid]?.toLong()?.toInt() ?: 0 }
    val on = Acc; val off = Mut.copy(alpha = .25f)
    Column(Modifier.fillMaxWidth().then(if (framed) Modifier.glassFace(RoundedCornerShape(10.dp), radius = 10.dp) else Modifier).clickable { ui.go("sched:" + id) }.padding(horizontal = 8.dp, vertical = 6.dp)) {
        Canvas(Modifier.fillMaxWidth().height(12.dp)) { val w = size.width / 24f; for (h in 0 until 24) drawRect(if ((mask shr h) and 1 == 1) on else off, Offset(h * w + .5f, 0f), androidx.compose.ui.geometry.Size(w - 1f, size.height)) }
        Row(Modifier.fillMaxWidth().padding(top = 2.dp), horizontalArrangement = Arrangement.SpaceBetween) { for (t in listOf("0", "6", "12", "18", "24")) Text(t, color = Mut, fontSize = 8.sp) }
    }
}

@Composable
fun ScreenView(ui: Ui, s: ScreenDef) { remember(s.id) { ScreenLatch.reset() }; ScreenTile(ui, s); ScreenSettings(ui, s) }   // wejscie na ekran = nowe zatrzasniecie widocznosci (Bufor T1-T3, RE)

/** Glowny kafel ekranu podrzednego: przypiety na gorze, nie przewija sie razem z nastawami. */
@Composable
fun ScreenTile(ui: Ui, s: ScreenDef) {
    // Jednolity uklad glownego kafla wszystkich ekranow podrzednych (ta sama wysokosc 214 dp, te same pozycje): grafika po lewej, po prawej kolejno
    // stale "sloty" (status 26 dp, duza wartosc, nastawa 36 dp), a wskazniki wyjsc w stalym rzedzie na dole kafla (44 dp, bez liczb nad ikonami) - zawsze na tej samej wysokosci
    val kvMode = s.big == null || s.state != null   // palnik/solary/magazyn/kaskada: lista wartosci zamiast slotow
    Column(Modifier.fillMaxWidth().glassFace(RoundedCornerShape(18.dp), radius = 18.dp, depth = true, hazeState = LocalHazeOpt.current).height(214.dp).padding(horizontal = 14.dp, vertical = 14.dp)) {
        Row(Modifier.fillMaxWidth().weight(1f), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Box(Modifier.weight(.38f).fillMaxHeight(), contentAlignment = Alignment.Center) { PanelArt(ui, s, 104) }
            Column(Modifier.weight(.62f).fillMaxHeight(), verticalArrangement = Arrangement.Center) {
                val statusText = when {
                    s.state != null -> null
                    s.status != null -> ui.m.statusTables["ch"]?.getOrNull(ui.n(s.status)?.toInt() ?: 0)
                    s.image -> ui.m.statusTables["burner"]?.getOrNull((ui.n("palnik.state") ?: 0.0).toInt())?.takeIf { it.isNotBlank() } ?: "Wyłączony"   // nazwa stanu palnika wg tabeli panelu
                    else -> null
                }
                val burnerIdle = s.image && (ui.n("palnik.state") ?: 0.0).toInt() !in 1..8   // kociol: dioda szara poza stanami 1-8
                val statusRow: @Composable () -> Unit = {
                    if (!statusText.isNullOrBlank()) Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Box(Modifier.size(10.dp).clip(CircleShape).background(if (burnerIdle) Mut.copy(alpha = .5f) else Okc)); Text(statusText, color = if (burnerIdle) Mut else Okc, fontSize = 16.sp, fontWeight = FontWeight.Medium)
                    }
                }
                if (kvMode) statusRow() else Box(Modifier.fillMaxWidth().height(26.dp), contentAlignment = Alignment.CenterStart) { statusRow() }
                if (s.big != null) {
                    if (s.state != null) Text(ui.m.statusTables[s.state]?.getOrNull(ui.n(s.stateP ?: s.big)?.toInt() ?: 0) ?: "?", color = Txt, fontSize = 24.sp, fontWeight = FontWeight.Light)
                    else Row(verticalAlignment = Alignment.Bottom) {
                        Text(f1(ui.n(s.big)), color = Txt, fontSize = 48.sp, fontWeight = FontWeight.Light)
                        Text(s.bigUnit, color = Mut, fontSize = 17.sp, modifier = Modifier.padding(bottom = 7.dp, start = 2.dp))
                    }
                }
                val pillRow: @Composable () -> Unit = {
                    if (s.pill != null && (boilerSet(ui.v, s.pill) != null || s.mode != null || s.id == "kociol")) { val (mp, mm, mc) = screenModes(ui, s); val cm = mm.firstOrNull { it.v == mc }; val mrow = screenModeRow(mp, mm)
                        SetBadge(boilerSet(ui.v, s.pill) ?: Double.NaN, cm?.icon, if (s.id == "kociol") (if (mc == 1 || mc == 3) "MAN" else "AUTO") else cm?.label, if (mrow != null) { { ui.open(Dlg.EditRow(mrow, mc?.toDouble()) { }) } } else null) }
                }
                if (kvMode) pillRow() else Box(Modifier.fillMaxWidth().height(36.dp), contentAlignment = Alignment.CenterStart) { pillRow() }
                if (kvMode) for (k in s.kv.filter { kvVisible(ui, s, it) }.take(5)) KvLine(ui, k)
            }
        }
        Box(Modifier.fillMaxWidth().height(44.dp)) { if (s.bar.isNotEmpty()) BarView(ui, s.bar, compact = true, start = true) }
    }
}

/** Wiersz wskaznika w kaflu: czujniki Magazynu (magazyn.level_sens_state poziom, magazyn.reserve_sens_state rezerwa) jako kropka szara (0) / zielona (!= 0) wg RE (bm29 / bm30); pozostale jako tekst "etykieta: wartosc". */
@Composable
fun KvLine(ui: Ui, k: Kv) {
    if (k.pid == "magazyn.level_sens_state" || k.pid == "magazyn.reserve_sens_state") {
        val x = ui.rn(k.pid)
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (x != null) Box(Modifier.size(10.dp).clip(CircleShape).background(if (x != 0.0) Okc else Mut.copy(alpha = .5f)))
            Text(if (x == null) "${k.label}: …" else k.label, color = Txt, fontSize = 12.sp)
        }
    } else Text("${k.label}: ${kvText(ui, k)}".trim(), color = Txt, fontSize = 12.sp)
}

/** Nastawy pod glownym kaflem (przewijane). */
private val BoilerModes = listOf(ProgramMode(0, "Harmonogram auto", 133), ProgramMode(1, "Harmonogram ręczny", 135), ProgramMode(2, "Auto", 122), ProgramMode(3, "Ręczny", 128))

@Composable
fun ScreenSettings(ui: Ui, s: ScreenDef) {
    // Nastawy: tryb pracy zmienia kafelek zadanej na gorze ekranu (nie wiersz); gdy tryb zwiazany z harmonogramem (kociol: zawsze) - ponizej wiersz "Harmonogram"
    val (_, _, curMode) = screenModes(ui, s)   // kociol.program = "Boiler program" (u16 0..3) - program kotla
    // Kociol ma wlasna tabele trybow (MEASURED, ikony panelu 133/135/122/128): 0 harmonogram auto, 1 harmonogram reczny, 2 AUTO, 3 MAN; obwody CO/CWU: Wylaczony/Eko/Harmonogram/Komfort
    val showSched = s.sched != null && (if (s.id == "kociol") curMode == 0 || curMode == 1 else curMode == 2)
    AbsentProbe(ui, readoutPids(s))
    ListView(ui, s.list, top = {
        // Wskazniki wg RE, ktorych kafel nie pokazuje (Kociol/CO/CWU/Bufor: wszystkie; Palnik i inne: od 6. oraz warunkowe Tlen/Spaliny/Tmax/Termostat); brak odczytu = "…"
        val ro = screenReadouts(ui, s, s.big == null || s.state != null)
        if (ro.isNotEmpty()) { for (r in ro) if (r.nodata) NoDataRow(r.label, r.value, ui.m.noDataBlinkMs) else RowItem(r.label, r.value) }   // wiersze same rysuja kreske; karta ma juz naglowek "Nastawy", wiec bez drugiego separatora "NASTAWY" (byl dubel)
        // Wiersza "Tryb pracy" (wyl./eko/harmonogram/komfort, kociol: harmonogram/AUTO/MAN) tu NIE MA: tryb zmienia sie z klikanego kafelka zadanej na gorze (wlasciciel 2026-12-09); wiersz "Tryb pracy" reczny/pogodowy (co1.mode) jest z modelu panelu i zostaje
        if (showSched) RowItem("Harmonogram", "›") { ui.go("sched:" + s.sched) }
    })
}

/** Odczyt w tle PID-ow, ktore ekran pokazuje, ale ktorych nie czyta lista nastaw (wskazniki, test wyjsc, okno Zasilanie): modul na ich podstawie uzupelnia ui.absent.
 *  Rytm jak w listach nastaw: co ~1,2 s do 8 razy dopoki cos czeka na odczyt (PENDING), potem co 10 s - PID, ktory pozniej dostal wartosc, wraca. */
@Composable
fun AbsentProbe(ui: Ui, pids: List<String>) {
    val key = pids.joinToString(",")
    LaunchedEffect(key) {
        if (pids.isEmpty()) return@LaunchedEffect
        val got = HashSet<String>(); var tries = 0
        while (true) { val rd = ui.src.read(pids); ReCache.put(ui.src, rd); got += rd.keys; val ab = ui.src.absent.value; val pending = pids.any { it !in got && it !in ab }; delay(if (pending && tries < 8) 1200L else 10000L); tries++ }
    }
}

@Composable
fun ModeChips(ui: Ui, pid: String) {
    val cur = ui.n(pid)?.toInt(); val scope = rememberCoroutineScope()
    Row(Modifier.fillMaxWidth().padding(vertical = 10.dp), horizontalArrangement = Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally)) {
        for (m in ui.m.programModes) {
            val sel = cur == m.v
            Row(Modifier.then(if (sel) Modifier.background(Acc, RoundedCornerShape(20.dp)).border(1.dp, Acc, RoundedCornerShape(20.dp)) else Modifier.glassFace(RoundedCornerShape(20.dp)))
                .clickable { scope.launch { val e = ui.src.write(pid, m.v.toDouble()); ui.toast(e ?: "Zapisano") } }.padding(horizontal = 7.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                Ic(m.icon, 16.dp); Spacer(Modifier.width(3.dp)); Text(m.label, color = if (sel) OnAcc else Mut, fontSize = 10.sp, maxLines = 1, softWrap = false, fontWeight = FontWeight.SemiBold)
            }
        }
    }
}

@Composable
fun ListView(ui: Ui, key: String, readOnly: Boolean = false, top: (@Composable ColumnScope.() -> Unit)? = null) {
    val rows = ui.m.lists[key] ?: emptyList(); var lv by remember { mutableStateOf<Map<String, Double>>(emptyMap()) }
    // wartosci nastaw: modul podaje je z pamieci podrecznej (odczyt w tle) - brakujace dociagamy co ~1,2 s (do 8 razy), potem odswiezamy co 10 s
    // PID nieobecne w kotle (ui.absent, z odpowiedzi /api/params) nie liczą się jako brakujące (koniec szybkiego odpytywania) i wiersz jest ukryty całkowicie
    val chartDefs = CHART_ROWS[key].orEmpty()   // wiersze-wykresy (Kociol idx 3, Palnik idx 5): okno charakterystyki 5 punktow zamiast edytora liczby
    LaunchedEffect(key) { val pids = rows.flatMap { r -> if (r.text && r.pid != null) CoName.partPids(r.pid) else listOfNotNull(r.pid) } + chartDefs.values.flatMap { it.pids }; var tries = 0; while (true) { lv = lv + ui.src.read(pids); val ab = ui.src.absent.value; val missing = pids.any { lv[it] == null && it !in ab }; delay(if (missing && tries < 8) 1200L else 10000L); tries++ } }
    val visible = rows.mapIndexedNotNull { i, r -> chartDefs[i]?.let { c -> SetRow("chart$i", c.label, c.level, 0.0, 100.0, 1.0, 0.0, null, "chart") } ?: r.takeIf { it.pid != null && it.label.isNotBlank() && !ui.rowGone(it) } }
    // Jak w panelu: nastawy poziomu 0 zawsze; po wpisaniu PIN poziomu N dochodzi odciecie "Poziom 1..N" z nastawami danego poziomu
    for (level in 0..3) {
        if (level > ui.level) break
        val grp = visible.filter { it.levelMin == level }
        if (grp.isEmpty() && !(level == 0 && top != null)) continue
        Card(if (level == 0) "Nastawy" else "Nastawy - poziom $level") {
            if (level == 0 && top != null) top()
            for (r in grp) {
                if (r.kind == "chart") { val cd = chartDefs.values.first { it.label == r.label }; RowItem(r.label, "›", false, if (readOnly) null else { { ui.open(Dlg.Chart(cd.label, cd.pids)) } }); continue }
                val pid = r.pid ?: continue
                val cur = lv[pid]
                val shown = if (cur == null) "…" else r.options?.firstOrNull { it.v == Math.round(cur).toInt() }?.label ?: f1(cur, if (ui.m.scale(pid) < 1.0) 1 else 0)
                if (r.text) { val parts = CoName.partPids(pid); val nm = CoName.decode(parts.map { lv[it] })
                    RowItem(r.label, nm ?: "…", false, if (readOnly || nm == null) null else { { ui.open(Dlg.EditName(r, nm) { ws -> lv = lv + ws }) } }) }   // wartosc jako TEKST (3 x u32 BE); dotkniecie = okno edycji tekstu
                else if (pid == CLEAR_ALARMS) RowItem(r.label, "›", false, if (readOnly) null else { { ui.open(Dlg.ClearAlarms) } })
                else if (!readOnly && r.kind == "switch" && r.dialog != "radio") SwitchRow(ui, r.label, pid, cur) { nv -> lv = lv + (pid to nv) }   // jak w oryginale: przelacznik w wierszu, bez okna z suwakiem 0-1
                else RowItem(r.label, shown, false, if (readOnly) null else { { ui.open(Dlg.EditRow(r, cur) { nv -> lv = lv + (pid to nv) }) } })
            }
        }
    }
}

/** Wiersz z przelacznikiem (parametry 0/1 z listy nastaw): zapis od razu po dotknieciu, potem odczyt zwrotny z kotla. */
@Composable
fun SwitchRow(ui: Ui, label: String, pid: String, cur: Double?, onSet: (Double) -> Unit) {
    val scope = rememberCoroutineScope()
    val on = (cur ?: 0.0) != 0.0
    fun toggle(to: Boolean) {
        scope.launch {
            val v = if (to) 1.0 else 0.0; val e = ui.src.write(pid, v)
            if (e == null) { onSet(ui.src.read(listOf(pid))[pid] ?: v); ui.toast(if (to) "Włączono" else "Wyłączono") } else ui.toast(e)
        }
    }
    // smukly przelacznik (skalowany do ok. 80%, bez 48 dp minimalnego pola dotyku); dotkniecie calego wiersza tez przelacza
    Row(Modifier.fillMaxWidth().clickable(enabled = cur != null) { toggle(!on) }.padding(vertical = 6.dp, horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(label.trim(), color = Txt, fontSize = 15.sp, modifier = Modifier.weight(1f))
        CompositionLocalProvider(LocalMinimumInteractiveComponentSize provides androidx.compose.ui.unit.Dp.Unspecified) {
            Switch(checked = on, enabled = cur != null, onCheckedChange = { toggle(it) }, modifier = Modifier.scale(0.78f),
                colors = SwitchDefaults.colors(checkedTrackColor = Acc, checkedThumbColor = OnAcc, uncheckedTrackColor = Color.Transparent, uncheckedThumbColor = Mut, uncheckedBorderColor = Mut.copy(alpha = .6f)))
        }
    }
    HorizontalDivider(color = Line)
}

@Composable
fun ConfigView(ui: Ui) {
    // wartosci jak w listach nastaw: z pamieci podrecznej modulu, brakujace dociagane (do 8 razy co 1,2 s), potem odswiezanie co 10 s
    var lv by remember { mutableStateOf<Map<String, Double>>(emptyMap()) }
    LaunchedEffect(Unit) { val pids = ui.m.config.map { it.pid }; var tries = 0; while (true) { val got = ui.src.read(pids); lv = lv + got; CfgCache.m.putAll(got); val ab = ui.src.absent.value; val missing = pids.any { lv[it] == null && it !in ab }; delay(if (missing && tries < 8) 1200L else 10000L); tries++ } }
    // jak w panelu: poziom 0 zawsze, po PIN-ie dochodza odciecia "poziom 1..N"
    for (level in 0..3) {
        if (level > ui.level) break
        val grp = ui.m.config.filter { it.levelMin == level && !ui.gone(it.pid) }
        if (grp.isEmpty()) continue
        Card(if (level == 0) "Konfiguracja kotła" else "Konfiguracja kotła - poziom $level") {
            for (r in grp) {
                val cur = lv[r.pid] ?: ui.n(r.pid); val csc = ui.m.scale(r.pid)
                val onOff = r.min == 0.0 && r.max == 1.0 && r.options != null && r.options.firstOrNull()?.label == "Wyłączone"   // BIG/STD i STD/MINI to w panelu listy radio, nie przelaczniki
                if (r.pid == CLEAR_ALARMS) RowItem(r.label, "›", false) { ui.open(Dlg.ClearAlarms) }
                else if (onOff) SwitchRow(ui, r.label, r.pid, cur) { nv -> lv = lv + (r.pid to nv); CfgCache.m[r.pid] = nv }
                else RowItem(r.label, if (cur == null) "…" else r.options?.firstOrNull { it.v == Math.round(cur).toInt() }?.label ?: f1(cur, if (csc < 1.0) 1 else 0), false) { ui.open(Dlg.EditCfg(r) { nv -> lv = lv + (r.pid to nv); CfgCache.m[r.pid] = nv }) }
            }
        }
    }
}

/** "Wyczyść alarmy" w listach nastaw i konfiguracji: rozkaz kasujacy cala pamiec alarmow kotla, a nie ustawienie wl./wyl. (kociol sam zeruje konfiguracja.request_reset_alarm_memory po wykonaniu). */
const val CLEAR_ALARMS = "konfiguracja.request_reset_alarm_memory"

/** Ostatnio odczytane wartosci parametrow konfiguracji (dla okna edycji, gdy PID nie jest w zestawie "na zywo"). */
object CfgCache { val m = HashMap<String, Double>() }

@Composable
fun SchedView(ui: Ui, id: String) {
    val c = ui.m.circuits.first { it.id == id }; var day by remember { mutableIntStateOf(0) }; val masks = remember { mutableStateMapOf<String, Int>() }; val scope = rememberCoroutineScope()
    LaunchedEffect(id) { var tries = 0; while (tries < 8) { for ((k, v) in ui.src.read(c.pids)) masks[k] = v.toLong().toInt(); if (c.pids.all { masks.containsKey(it) }) break; delay(1200L); tries++ } }
    val pid = c.pids[day]; val mask = masks[pid] ?: 0
    Card("Harmonogram - " + c.title) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            for ((i, d) in ui.m.days.withIndex()) Box(Modifier.weight(1f).then(if (i == day) Modifier.background(Acc, RoundedCornerShape(20.dp)) else Modifier.glassFace(RoundedCornerShape(20.dp))).clickable { day = i }.padding(vertical = 7.dp), contentAlignment = Alignment.Center) { Text(d, color = if (i == day) OnAcc else Mut, fontSize = 12.sp, fontWeight = FontWeight.SemiBold) }
        }
        Text(ui.m.dayNames[day], color = Txt, fontWeight = FontWeight.SemiBold, modifier = Modifier.fillMaxWidth().padding(top = 10.dp), textAlign = TextAlign.Center)
        for (row in 0 until 4) Row(Modifier.fillMaxWidth().padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            for (col in 0 until 6) { val h = row * 6 + col; val on = (mask shr h) and 1 == 1
                Box(Modifier.weight(1f).height(44.dp).then(if (on) Modifier.background(Acc, RoundedCornerShape(10.dp)).border(1.dp, Acc, RoundedCornerShape(10.dp)) else Modifier.glassFace(RoundedCornerShape(10.dp))).clickable(enabled = masks.containsKey(pid)) { masks[pid] = mask xor (1 shl h) }, contentAlignment = Alignment.Center) { Text("$h", color = if (on) OnAcc else Mut, fontWeight = FontWeight.SemiBold) } }
        }
        Text(if (masks.containsKey(pid)) "podświetlone = komfort, pozostałe = eko" else "Odczyt harmonogramu z kotła…", color = Mut, fontSize = 12.sp, modifier = Modifier.fillMaxWidth().padding(top = 8.dp), textAlign = TextAlign.Center)
        Row(Modifier.fillMaxWidth().padding(top = 12.dp), horizontalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterHorizontally)) {
            GlassButton(enabled = masks.containsKey(pid), onClick = { for (p in c.pids) masks[p] = mask; ui.toast("Skopiowano na wszystkie dni (zapisz każdy dzień)") }) { Text("Kopiuj na wszystkie dni", color = Txt, fontSize = 12.sp) }
            Button(enabled = masks.containsKey(pid), onClick = { scope.launch { val e = ui.src.write(pid, mask.toLong().and(0xFFFFFF).toDouble()); ui.toast(e ?: "Zapisano") } }) { Text("Zapisz") }
        }
    }
}

@Composable
fun AlarmsView(ui: Ui) {
    var a by remember { mutableStateOf<List<AlarmRow>?>(null) }; var rev by remember { mutableStateOf(0) }
    var failed by remember { mutableStateOf(false) }
    LaunchedEffect(rev) { while (true) { val r = ui.src.alarms(); failed = r == null; if (r != null) { a = r; break }; delay(5000) } }   // blad odczytu: komunikat i ponawianie, nie "Brak alarmow"
    val scope = rememberCoroutineScope(); val th = LocalTeklaGlassTheme.current
    Card("Historia alarmów") {
        if (failed) Text("Nie udało się odczytać alarmów z kotła. Ponawiam…", color = th.alarm) else if (a == null) Text("…", color = Mut) else if (a!!.isEmpty()) Text("Brak alarmów", color = Mut)
        for (r in a ?: emptyList()) {
            val hot = r.active || r.unconfirmed
            Row(Modifier.fillMaxWidth().padding(vertical = 10.dp, horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("${r.n}. [${r.code}] ${r.text}", color = if (hot) th.alarm else Txt, fontSize = 15.sp)
                    Text(r.state, color = if (hot) th.alarm else Mut, fontSize = 12.sp)
                }
                if (r.unconfirmed) GlassButton({
                    if (!ui.full) ui.toast("Potwierdzanie wymaga tokenu z uprawnieniem zapisu")
                    else scope.launch { val e = ui.src.alarmAck(r.n); ui.toast(e ?: "Alarm potwierdzony"); rev++ }
                }) { Text("POTWIERDŹ", color = Txt, fontSize = 12.sp) }
            }
            HorizontalDivider(color = Line)
        }
    }
}

@Composable
fun NetworkView(ui: Ui) {
    var a by remember { mutableStateOf<List<NodeRow>?>(null) }; LaunchedEffect(Unit) { a = ui.src.network() }
    Card("Sieć CAN") { if (a == null) Text("…", color = Mut); for (r in a ?: emptyList()) RowItem("${r.node} - ${r.name}", r.state) }
}

@Composable
fun InfoView(ui: Ui) {
    AbsentProbe(ui, InfoRe.pids)
    Card("Informacje o programie") {
        RowItem("Aplikacja", "PelletCAN " + BuildConfig.VERSION_NAME); RowItem("Źródło danych", if (ui.src.isDemo) "demo (dane przykładowe)" else "urządzenie ESP")
        RowItem("Tryb", if (ui.full) "pełna kontrola" else "tylko odczyt"); RowItem("Poziom PIN", ui.level.toString())
        // Ekran INFO panelu (RE, patrz InfoRe w Compat.kt): wersja panelu, nazwa modelu kotla (tabela 23 wg PID system.parameters_set_number), data nastepnego serwisu; wiersz pokazany dopiero po odczycie wartosci
        InfoRe.version(ui)?.let { RowItem("Oprogramowanie panelu", it) }
        InfoRe.model(ui)?.let { (name, red) -> RowItemV("Model kotła", name, false, null, if (red) Color(0xFFFF0000) else null) }
        InfoRe.serviceDate(ui)?.let { RowItem("Następny serwis", it) }
    }
}

// Test wyjsc wg oryginalu (outputs_test.json, MEASURED): 22 wyjscia, przy kazdym trzy pola A (auto) / OFF / ON = zapis PID testowego 0/1/2;
// ruszt i mieszacze: A / CLOSE / OPEN; dmuchawa i wentylator wyciagowy maja dodatkowo suwak mocy 0..100 (PID test_wyjsc.blower_test_power / test_wyjsc.exhaust_fan_test_power).
// Zapis tylko po stuknieciu przez uzytkownika (token z zapisem); aplikacja niczego nie wysyla sama.
private data class OutRow(val label: String, val pid: String, val cmd: String = "OFF/ON", val power: String? = null)
private val OUT_ROWS = listOf(
    OutRow("Pompa CWU", "test_wyjsc.hw1_pump"), OutRow("Pompa cyrkulacyjna CWU", "test_wyjsc.hw1_circular_pump"), OutRow("Pompa kotłowa", "test_wyjsc.boiler_pump"), OutRow("Pompa solarna", "test_wyjsc.solar_pump"),
    OutRow("Podajnik", "test_wyjsc.storage_feeder"), OutRow("Ruszt", "test_wyjsc.grate", "CLOSE/OPEN"), OutRow("Wymiennik", "test_wyjsc.exchanger_cleaner"), OutRow("Zapalarka", "test_wyjsc.igniter"), OutRow("Podajnik palnika", "test_wyjsc.feeder"),
    OutRow("Magazyn paliwa transport(1)", "test_wyjsc.external_fuel_storage_motor_1"), OutRow("Magazyn paliwa podajnik(2)", "test_wyjsc.external_fuel_storage_motor_2"),
    OutRow("Dm. (dmuchawa)", "test_wyjsc.blower", power = "test_wyjsc.blower_test_power"), OutRow("WentWyc (wentylator wyciągowy)", "test_wyjsc.exhaust_fan", power = "test_wyjsc.exhaust_fan_test_power"),
    OutRow("Pompa CO1", "test_wyjsc.co1_pump"), OutRow("Pompa CO2", "test_wyjsc.co2_pump"), OutRow("Pompa CO3", "test_wyjsc.co3_pump"), OutRow("Pompa CO4", "test_wyjsc.co4_pump"),
    OutRow("Mieszacz CO1", "test_wyjsc.co1_mixer", "CLOSE/OPEN"), OutRow("Mieszacz CO2", "test_wyjsc.co2_mixer", "CLOSE/OPEN"), OutRow("Mieszacz CO3", "test_wyjsc.co3_mixer", "CLOSE/OPEN"), OutRow("Mieszacz CO4", "test_wyjsc.co4_mixer", "CLOSE/OPEN"),
    OutRow("Mieszacz powrotu", "test_wyjsc.boiler_return_mixer", "CLOSE/OPEN"))

/** Przelacznik 3-polowy o stalej szerokosci (te same wymiary w kazdym wierszu): A (auto) / OFF / ON albo A / CLOSE / OPEN. */
@Composable
private fun OutSegments(names: List<String>, cur: Int, onPick: (Int) -> Unit) {
    Row(Modifier.width(168.dp).height(34.dp).clip(RoundedCornerShape(10.dp)).border(1.dp, Mut.copy(alpha = .45f), RoundedCornerShape(10.dp))) {
        for ((i, n) in names.withIndex()) {
            val on = cur == i
            Box(Modifier.weight(1f).fillMaxHeight().background(if (on) Acc.copy(alpha = .30f) else Color.Transparent).clickable { onPick(i) }, contentAlignment = Alignment.Center) {
                Text(n, color = if (on) Acc else Txt, fontSize = 12.sp, fontWeight = if (on) FontWeight.Bold else FontWeight.Normal, maxLines = 1, softWrap = false)
            }
            if (i < names.size - 1) Box(Modifier.width(1.dp).fillMaxHeight().background(Mut.copy(alpha = .3f)))
        }
    }
}

@Composable
fun OutTestView(ui: Ui) {
    val scope = rememberCoroutineScope(); val sel = remember { mutableStateMapOf<String, Int>() }; val pw = remember { mutableStateMapOf<String, Float>() }
    fun send(pid: String, v: Double, onFail: () -> Unit = {}) { scope.launch { val e = ui.src.write(pid, v); if (e != null) { onFail(); ui.toast(e) } } }
    val coN = ((ui.n("konfiguracja.heating_configuration") ?: 4.0).toInt()).coerceIn(0, 4); val cwuOn = (ui.n("konfiguracja.hot_water_configuration") ?: 1.0) != 0.0
    AbsentProbe(ui, OUT_ROWS.flatMap { listOfNotNull(it.pid, it.power) })   // wiersze/PID nieobecne w kotle znikaja
    // grupy wg ekranow panelu; obwody CO ponad liczbe z konfiguracji i CWU bez zbiornika sa ukryte
    fun visible(r: OutRow): Boolean { val m = Regex("CO([1-4])$").find(r.label); if (m != null) return m.groupValues[1].toInt() <= coN; return cwuOn || !r.label.contains("CWU") }
    val groups = listOf(
        "Pompy" to listOf("test_wyjsc.hw1_pump", "test_wyjsc.hw1_circular_pump", "test_wyjsc.boiler_pump", "test_wyjsc.solar_pump", "test_wyjsc.co1_pump", "test_wyjsc.co2_pump", "test_wyjsc.co3_pump", "test_wyjsc.co4_pump"),
        "Palnik" to listOf("test_wyjsc.storage_feeder", "test_wyjsc.grate", "test_wyjsc.exchanger_cleaner", "test_wyjsc.igniter", "test_wyjsc.feeder", "test_wyjsc.blower", "test_wyjsc.exhaust_fan"),
        "Magazyn paliwa" to listOf("test_wyjsc.external_fuel_storage_motor_1", "test_wyjsc.external_fuel_storage_motor_2"),
        "Mieszacze" to listOf("test_wyjsc.co1_mixer", "test_wyjsc.co2_mixer", "test_wyjsc.co3_mixer", "test_wyjsc.co4_mixer", "test_wyjsc.boiler_return_mixer"))
    for ((title, pids) in groups) {
        val rows = pids.mapNotNull { p -> OUT_ROWS.firstOrNull { it.pid == p } }.filter { visible(it) && !ui.gone(it.pid) }
        if (rows.isEmpty()) continue
        Card(title) {
            for ((ri, r) in rows.withIndex()) {
                val cur = sel[r.pid] ?: 0; val names = listOf("A") + r.cmd.split("/")
                val main = r.label.substringBefore(" ("); val sub = if (r.label.contains(" (")) r.label.substringAfter(" (").removeSuffix(")") else null
                Column(Modifier.fillMaxWidth().padding(vertical = 8.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f).padding(end = 8.dp)) { Text(main, color = Txt, fontSize = 15.sp, maxLines = 2); if (sub != null) Text(sub, color = Mut, fontSize = 11.sp, maxLines = 1) }
                        OutSegments(names, cur) { i -> val old = cur; sel[r.pid] = i; send(r.pid, i.toDouble()) { sel[r.pid] = old } }
                    }
                    if (r.power != null && !ui.gone(r.power)) { val p = r.power; val v = pw[p] ?: (if (p == "test_wyjsc.blower_test_power") 100f else 50f)
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Moc", color = Mut, fontSize = 12.sp, modifier = Modifier.width(40.dp))
                            Slider(v, { pw[p] = it }, valueRange = 0f..100f, onValueChangeFinished = { send(p, Math.round(pw[p] ?: v).toDouble()) }, modifier = Modifier.weight(1f))
                            Text("${Math.round(v)}%", color = Txt, fontSize = 13.sp, modifier = Modifier.width(44.dp), textAlign = TextAlign.End) } }
                }
                if (ri < rows.size - 1) HorizontalDivider(color = Mut.copy(alpha = .2f))
            }
        }
    }
    Text("A = sterowanie przez logikę kotła, OFF/ON (ruszt i mieszacze: CLOSE/OPEN) = wymuszenie. Zapis wymaga uprawnienia zapisu; wybór nie jest odczytywany z kotła, ekran pokazuje ostatnie stuknięcie.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(horizontal = 6.dp))
}

@Composable
fun LevelSep(t: String) { Row(Modifier.fillMaxWidth().padding(top = 14.dp, bottom = 2.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) { HorizontalDivider(Modifier.weight(1f), color = Line); Text(t, color = Mut, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp); HorizontalDivider(Modifier.weight(1f), color = Line) } }

@Composable
fun MoreView(ui: Ui) {
    val items = ui.m.menu.filter { ui.m.menuVisible(it, ui.v, ui.level) }.mapNotNull { m -> ui.m.routeOf(m)?.let { it to m } }
    val names = mapOf(1 to "POZIOM 1 — INSTALATOR", 2 to "POZIOM 2", 3 to "POZIOM 3")
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (Ctl.devices.isEmpty()) {
            GlowCard(Modifier.fillMaxWidth(), Warn, null) { Row(verticalAlignment=Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text("BRAK MODUŁU",color=Warn,fontSize=10.sp,fontWeight=FontWeight.Bold,letterSpacing=.8.sp); Text("Dodaj moduł TeklaPellet",color=Txt,fontSize=16.sp,fontWeight=FontWeight.Medium); Text("Wykrywanie mDNS, adres ręczny lub Bluetooth.",color=Mut,fontSize=11.sp) }; Button({ui.go("appset")}){Text("Dodaj")} } }
        } else { Card("URZĄDZENIE") { RowItem("Aktywny moduł",Ctl.activeName()){ui.go("appset")}; RowItem("Moduły",Ctl.devices.size.toString()){ui.go("appset")} } }
        Card("MENU KOTŁA") {
            // kolejnosc i poziomy jak w panelu (menu_rows: wiersze 0-20): ekrany, Poziom menu (PIN), Jezyk, Alarm dzwiekowy, Test wyjsc, Statystyki, Siec, Internet; widocznosc wg PIN i konfiguracji
            var lastLv = 0
            for (m in ui.m.menu) {
                if (!ui.m.menuVisible(m, ui.v, ui.level)) continue
                val route = ui.m.routeOf(m)
                val kind = when { route != null -> 0; m.target == "DLG_PIN" -> 1; m.title.startsWith("Jezyk") -> 2; m.title.startsWith("Alarm dzwiekowy") -> 3; else -> -1 }
                if (kind < 0) continue
                if (m.levelMin != lastLv) { lastLv = m.levelMin; if (m.levelMin >= 1) LevelSep(names.getValue(m.levelMin)) }
                when (kind) {
                    0 -> Row(Modifier.fillMaxWidth().heightIn(min=52.dp).clickable{ui.go(route!!)}.padding(horizontal=4.dp),verticalAlignment=Alignment.CenterVertically){Ic(m.icon,24.dp);Spacer(Modifier.width(12.dp));Text(m.title,color=Txt,fontSize=15.sp,modifier=Modifier.weight(1f));if(m.levelMin>0)Text("PIN "+m.levelMin,color=Mut,fontSize=10.sp);Text("›",color=Mut,fontSize=22.sp)}
                    1 -> Row(Modifier.fillMaxWidth().heightIn(min=52.dp).clickable{ui.open(Dlg.Pin)}.padding(horizontal=4.dp),verticalAlignment=Alignment.CenterVertically){Text("Poziom menu (PIN)",color=Txt,fontSize=15.sp,modifier=Modifier.weight(1f));Text("poziom "+ui.level,color=Mut,fontSize=11.sp)}
                    2 -> LanguageRow(ui)
                    else -> BeepRow(ui)
                }
            }
        }
        Card("NARZĘDZIA") {
            Row(Modifier.fillMaxWidth().heightIn(min=52.dp).clickable{ui.go("tabele")}.padding(horizontal=4.dp),verticalAlignment=Alignment.CenterVertically){Text("Tabele nastaw i czas podawania",color=Txt,fontSize=15.sp,modifier=Modifier.weight(1f));Text("›",color=Mut,fontSize=22.sp)}
        }
        Card("USTAWIENIA APLIKACJI I MODUŁU") {
            Row(Modifier.fillMaxWidth().heightIn(min=52.dp).clickable{ui.go("appset")}.padding(horizontal=4.dp),verticalAlignment=Alignment.CenterVertically){Text("Dodaj / przełącz moduł",color=Txt,fontSize=15.sp,modifier=Modifier.weight(1f));Text("›",color=Mut,fontSize=22.sp)}
            Row(Modifier.fillMaxWidth().heightIn(min=52.dp).clickable{ui.go("module")}.padding(horizontal=4.dp),verticalAlignment=Alignment.CenterVertically){Text("Konfiguracja modułu ESP",color=Txt,fontSize=15.sp,modifier=Modifier.weight(1f));Text("Wi‑Fi · CAN · OTA ›",color=Mut,fontSize=11.sp)}
            Row(Modifier.fillMaxWidth().heightIn(min=52.dp).clickable{ui.go("appset")}.padding(horizontal=4.dp),verticalAlignment=Alignment.CenterVertically){Text("Aktualizacje (aplikacja i moduł)",color=Txt,fontSize=15.sp,modifier=Modifier.weight(1f));Text("›",color=Mut,fontSize=22.sp)}
        }
    }
}
@Composable
fun Dialogs(ui: Ui, d: Dlg, close: () -> Unit) {
    val scope = rememberCoroutineScope(); var err by remember(d) { mutableStateOf("") }
    when (d) {
        is Dlg.Pin -> { var pin by remember { mutableStateOf("") }
            AlertDialog(onDismissRequest = close, title = { Text("PIN poziomu") }, text = { Column { OutlinedTextField(pin, { pin = it }, singleLine = true, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword)); if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
                confirmButton = { TextButton({ scope.launch { val level = BoilerAccess.unlock(pin); ui.toast(when { level > 0 -> "Poziom $level"; level == -1 -> "Opcje deweloperskie włączone"; level == -2 -> "Zbyt wiele prób - spróbuj za minutę"; else -> "Błędny PIN" }); if (level != 0 && level != -2) close() } }) { Text("OK") } }, dismissButton = { TextButton(close) { Text("Anuluj") } }) }
        is Dlg.Chart -> ChartDialog(ui, d, close)
        is Dlg.Fuel -> { val fuelLive = ui.n("statystyki.how_much_fuel_left_in_tank") ?: 0.0; var shown by remember { mutableStateOf<Double?>(null) }
            val cap = (ui.n("konfiguracja.tank_capacity") ?: 0.0).let { if (it > 0.0) it else 135.0 }; val res = ui.n("konfiguracja.fuel_reserve") ?: 0.0
            val fuel = shown ?: fuelLive; val empty = FuelRe.reserve(if (shown == null) ui.n("magazyn.is_fuel_reserve") else null, fuel, res); val level = FuelRe.level(fuel, cap, empty)   // RE: ikona = px/29 (FuelRe); w oknie po lokalnej zmianie flaga magazyn.is_fuel_reserve jest nieaktualna, wiec liczymy starsza regula
            // okno paliwa (wzor: panel Estyma): zbiornik z poziomem, suwak 0..pojemnosc (konfiguracja.tank_capacity z konfiguracji kotla), przyciski -15/-1/+1/+15 kg; kazda zmiana = zapis licznika statystyki.how_much_fuel_left_in_tank przez modul (token z zapisem) z odczytem zwrotnym
            fun commit(nv0: Double) { shown = nv0.coerceIn(0.0, cap) }   // jak w panelu: zmiana lokalna, zapis statystyki.how_much_fuel_left_in_tank dopiero po OK
            AlertDialog(onDismissRequest = close, text = {
                Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.fillMaxWidth()) {
                    Text("Paliwo", color = Txt, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(18.dp), modifier = Modifier.padding(vertical = 10.dp)) {
                        HopperIcon(level, empty, 80.dp, 100.dp)
                        Text(f1(fuel, 0) + " kg", color = Txt, fontSize = 34.sp, fontWeight = FontWeight.Light)
                    }
                    var drag by remember { mutableFloatStateOf(fuel.toFloat()) }
                    LaunchedEffect(fuel) { drag = fuel.toFloat() }
                    Slider(value = drag.coerceIn(0f, cap.toFloat()), onValueChange = { drag = it; shown = Math.round(it).toDouble() }, onValueChangeFinished = { commit(Math.round(drag).toDouble()) }, valueRange = 0f..cap.toFloat())
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) { Text("0", color = Mut, fontSize = 11.sp); Text(f1(cap, 0) + " kg", color = Mut, fontSize = 11.sp) }
                    Row(Modifier.fillMaxWidth().padding(top = 10.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        for ((lbl, dv) in listOf("−15" to -15.0, "−1" to -1.0, "+1" to 1.0, "+15" to 15.0)) OutlinedButton({ commit(fuel + dv) }, Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 2.dp)) { Text(lbl, fontSize = 16.sp, maxLines = 1, softWrap = false) }
                    }
                    Text("rezerwa " + f1(res, 0) + " kg (z konfiguracji kotła)", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 10.dp))
                    // "Podaj paliwo" jak w panelu i na karcie HA (widget 0x2001adf8, MEASURED): dotkniecie ustawia test_wyjsc.storage_feeder = 2 (test podajnika zasobnika), dalej steruje kociol; licznik palnik.storage_feeder_left_time_during_refueling = czas podawania, ktory pozostal [s], odczyt co 1 s
                    var feeding by remember { mutableStateOf(false) }; var feedLeft by remember { mutableStateOf<Int?>(null) }
                    LaunchedEffect(feeding) { if (feeding) { val t0 = System.currentTimeMillis(); var seen = 0; while (true) { val n = ui.src.read(listOf("palnik.storage_feeder_left_time_during_refueling"))["palnik.storage_feeder_left_time_during_refueling"]; if (n != null) { feedLeft = Math.round(n).toInt(); if (n > seen) seen = Math.round(n).toInt() }
                        val el = (System.currentTimeMillis() - t0) / 1000; if ((seen > 0 && n != null && n <= 0.0) || el > maxOf(seen, 30) + 10) break; delay(1000) }; feeding = false } }
                    OutlinedButton({ if (!ui.full) ui.toast("Sterowanie wymaga tokenu z uprawnieniem zapisu") else scope.launch { val e = ui.src.write("test_wyjsc.storage_feeder", 2.0); if (e != null) ui.toast(e) else feeding = true } }, Modifier.fillMaxWidth().padding(top = 10.dp), enabled = !feeding) {
                        Text(if (feeding) "Podawanie…" + (feedLeft?.let { " ${it}s" } ?: "") else "Podaj paliwo", fontSize = 15.sp, maxLines = 1)
                    }
                }
            }, confirmButton = { TextButton({ val nv = shown; if (nv == null) close() else scope.launch { val e = ui.src.write("statystyki.how_much_fuel_left_in_tank", nv); if (e == null) { ui.toast("Zapisano"); close() } else ui.toast(e) } }) { Text("OK") } }, dismissButton = { TextButton(close) { Text("Anuluj") } }) }
        is Dlg.Power -> { // okno Zasilanie jak w panelu: Kociol (przelacznik wl./wyl., wylaczenie z potwierdzeniem) + po wierszu trybow na kazdy obwod (CO 1..n, CWU)
            var confirmOff by remember { mutableStateOf(false) }
            val pendModes = remember { mutableStateMapOf<String, Int>() }; var pendPower by remember { mutableStateOf<Boolean?>(null) }   // jak w panelu: zmiany zbierane lokalnie, zapis dopiero po OK (zamkniecie okna = anulowanie)
            val on = pendPower ?: ((ui.n("kociol.on_off") ?: 0.0) > 0.0); val coN = ((ui.n("konfiguracja.heating_configuration") ?: 1.0).toInt()).coerceIn(0, 4); val cwuOn = (ui.n("konfiguracja.hot_water_configuration") ?: 0.0) != 0.0
            AbsentProbe(ui, listOf("kociol.on_off") + (1..coN).map { "co$it.program" } + (if (cwuOn) listOf("cwu.program") else emptyList()))   // tryby obwodow nieobecne w kotle znikaja z okna
            fun setPower(want: Boolean) { pendPower = want }
            fun applyAll() { if (!ui.full) { ui.toast("Sterowanie wymaga tokenu z uprawnieniem zapisu"); close(); return }
                scope.launch { var fail: String? = null; pendPower?.let { w -> if (w != ((ui.n("kociol.on_off") ?: 0.0) > 0.0)) fail = ui.src.write("kociol.on_off", if (w) 1.0 else 0.0) }
                    for ((pid, v) in pendModes) if (fail == null) fail = ui.src.write(pid, v.toDouble())
                    ui.toast(fail ?: if (pendPower != null || pendModes.isNotEmpty()) "Zapisano" else ""); close() } }
            if (confirmOff) AlertDialog(onDismissRequest = { confirmOff = false }, title = { Text("Wyłączyć kocioł?") }, text = { Text("Kocioł zostanie wyłączony.") },
                confirmButton = { TextButton({ confirmOff = false; setPower(false) }) { Text("Wyłącz") } }, dismissButton = { TextButton({ confirmOff = false }) { Text("Anuluj") } })
            @Composable fun modeRow(label: String, pid: String) {
                val cur = pendModes[pid] ?: ui.n(pid)?.toInt()
                Text(label, color = Txt, fontSize = 15.sp, fontWeight = FontWeight.Medium, modifier = Modifier.padding(top = 12.dp, bottom = 6.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    for (m in ui.m.programModes) {
                        val sel = cur == m.v
                        Column(Modifier.weight(1f).height(62.dp).clip(RoundedCornerShape(12.dp)).then(if (sel) Modifier.background(Acc.copy(alpha = .30f)).border(1.dp, Acc, RoundedCornerShape(12.dp)) else Modifier.border(1.dp, Mut.copy(alpha = .4f), RoundedCornerShape(12.dp)))
                            .clickable { pendModes[pid] = m.v }, horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                            Ic(m.icon, 22.dp); Spacer(Modifier.height(4.dp)); Text(m.label, color = if (sel) Acc else Mut, fontSize = 10.sp, maxLines = 1, softWrap = false, fontWeight = if (sel) FontWeight.Bold else FontWeight.Normal)
                        }
                    }
                }
            }
            AlertDialog(onDismissRequest = close, modifier = Modifier.fillMaxWidth(.95f), properties = androidx.compose.ui.window.DialogProperties(usePlatformDefaultWidth = false), title = { Text("Zasilanie") }, text = {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text("Kocioł", color = Txt, fontSize = 16.sp, fontWeight = FontWeight.Medium, modifier = Modifier.weight(1f)); Switch(checked = on, onCheckedChange = { want -> if (want) setPower(true) else confirmOff = true }) }
                    for (i in 1..coN) { if (ui.gone("co$i.program")) continue; HorizontalDivider(color = Line, modifier = Modifier.padding(top = 6.dp)); modeRow(if (coN > 1) "Ogrzewanie $i" else "Ogrzewanie", "co$i.program") }
                    if (cwuOn && !ui.gone("cwu.program")) { HorizontalDivider(color = Line, modifier = Modifier.padding(top = 6.dp)); modeRow("Woda użytkowa", "cwu.program") }
                }
            }, confirmButton = { TextButton({ applyAll() }) { Text("OK") } }, dismissButton = { TextButton(close) { Text("Anuluj") } }) }
        is Dlg.Mode -> { AlertDialog(onDismissRequest = close, title = { Text("Dostęp ESP") }, text = { Text("ESP pracuje w trybie Full. Uprawnienia zapisu są kontrolowane lokalnie przez poziom dostępu aplikacji oraz walidację modelu urządzenia.") }, confirmButton = { TextButton(close) { Text("OK") } }) }
        is Dlg.EditRow -> { val r = d.row; val pid = r.pid!!
            if (ui.level < r.levelMin) { LaunchedEffect(Unit) { ui.toast("Wymagany PIN poziomu ${r.levelMin}"); close(); ui.open(Dlg.Pin) }; return }
            val sc = ui.m.scale(pid)
            val enumSlider = r.dialog == "slider" && r.options != null && r.options.isNotEmpty() && r.options.all { it.label == it.v.toString() }   // w panelu suwak z liczbami (np. Kaskada, Palnik), nie lista radio
            if (r.options != null && !enumSlider) ChooseDialog(r.label, r.options, d.cur?.let { Math.round(it).toInt() }, err, close) { v -> scope.launch { val e = ui.src.write(pid, v.toDouble()); if (e == null) { d.done(v.toDouble()); ui.toast("Zapisano"); close() } else err = e } }
            else if (d.cur == null) WaitForValue(ui, close)   // wartosc jeszcze nie odczytana z kotla: nie podstawiamy fabrycznej, bo zapis poszedlby do kotla
            else if (enumSlider) NumberDialog(r.label, r.options!!.first().v.toDouble(), r.options.last().v.toDouble(), 1.0, d.cur, err, close) { v -> scope.launch { val e = ui.src.write(pid, v); if (e == null) { d.done(v); ui.toast("Zapisano"); close() } else err = e } }
            else NumberDialog(r.label, r.min * sc, r.max * sc, (r.step * sc).let { if (it <= 0.0) 1.0 else it }, d.cur, err, close) { v -> scope.launch { val e = ui.src.write(pid, v); if (e == null) { d.done(v); ui.toast("Zapisano"); close() } else err = e } } }
        is Dlg.ClearAlarms -> { var busy by remember { mutableStateOf(false) }
            AlertDialog(onDismissRequest = close, title = { Text("Wyczyścić alarmy?") }, text = { Column { Text("Skasuje całą pamięć alarmów kotła. Znikną też alarmy aktywne i ich blokady."); if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
                confirmButton = { TextButton({ busy = true; scope.launch { val e = ui.src.write(CLEAR_ALARMS, 1.0); busy = false; if (e == null) { ui.toast("Alarmy wyczyszczone"); close() } else err = e } }, enabled = !busy) { Text("Wyczyść") } }, dismissButton = { TextButton(close) { Text("Anuluj") } }) }
        is Dlg.EditCfg -> { val r = d.row; val cur = CfgCache.m[r.pid] ?: ui.n(r.pid)
            if (r.options != null) ChooseDialog(r.label, r.options, cur?.let { Math.round(it).toInt() }, err, close) { v -> scope.launch { val e = ui.src.write(r.pid, v.toDouble()); if (e == null) { d.done(v.toDouble()); ui.toast("Zapisano"); close() } else err = e } }
            else if (cur == null) WaitForValue(ui, close)
            else { val sc = ui.m.scale(r.pid); NumberDialog(r.label, r.min * sc, r.max * sc, if (sc > 0.0) sc else 1.0, cur, err, close) { v -> scope.launch { val e = ui.src.write(r.pid, v); if (e == null) { d.done(v); ui.toast("Zapisano"); close() } else err = e } } } }
        is Dlg.EditName -> { val r = d.row; val pids = CoName.partPids(r.pid!!); var txt by remember { mutableStateOf(d.cur) }
            AlertDialog(onDismissRequest = close, title = { Text(r.label) }, text = { Column {
                OutlinedTextField(txt, { s -> txt = CoName.sanitize(s) }, singleLine = true, label = { Text("Nazwa obwodu (do ${CoName.MAX} znaków)") }, supportingText = { Text("ASCII 0x20-0x7E: litery, cyfry, symbole (jak edytor panelu)", fontSize = 11.sp) })   // systemowa klawiatura z filtrem znakow zamiast rolki panelu (decyzja Androida, nie-RE); pole startuje od biezacej nazwy (RE: prefill)
                Text("${txt.length}/${CoName.MAX}", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp))
                if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
                confirmButton = { TextButton({ val vals = CoName.encode(txt); scope.launch {   // zapis dopiero po OK: trzy u32 big-endian (czesci 1-3), kazdy z odczytem zwrotnym w module
                    var e: String? = null; for (i in 0 until 3) { if (e == null) e = ui.src.write(pids[i], vals[i]) }
                    if (e == null) { d.done(pids.indices.map { pids[it] to vals[it] }); ui.toast("Zapisano"); close() } else err = e } }) { Text("Zapisz") } },
                dismissButton = { TextButton(close) { Text("Anuluj") } }) }
    }
}

/** Nastawa liczbowa bez odczytanej wartosci: komunikat zamiast okna edycji. */
@Composable
private fun WaitForValue(ui: Ui, close: () -> Unit) { LaunchedEffect(Unit) { ui.toast("Czekam na odczyt wartości z kotła. Spróbuj za chwilę."); close() } }

@Composable
fun ChooseDialog(title: String, opts: List<Opt>, cur: Int?, err: String, close: () -> Unit, pick: (Int) -> Unit) {
    var sel by remember { mutableStateOf(cur) }   // wybor lokalny, zapis dopiero po OK (jak w panelu)
    AlertDialog(onDismissRequest = close, title = { Text(title) }, text = { Column { for (o in opts) Row(Modifier.fillMaxWidth().clickable { sel = o.v }.padding(vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) { RadioButton(o.v == sel, { sel = o.v }); Text(o.label) }; if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
        confirmButton = { TextButton({ sel?.let { if (it == cur) close() else pick(it) } ?: close() }) { Text("OK") } }, dismissButton = { TextButton(close) { Text("Anuluj") } })
}

@Composable
fun NumberDialog(title: String, lo: Double, hi: Double, step: Double, cur: Double, err: String, close: () -> Unit, save: (Double) -> Unit) {
    var v by remember { mutableFloatStateOf(min(max(cur, lo), hi).toFloat()) }
    val steps = if (step > 0) max(0, Math.round((hi - lo) / step).toInt() - 1) else 0
    AlertDialog(onDismissRequest = close, title = { Text(title) }, text = { Column(horizontalAlignment = Alignment.CenterHorizontally) {
        val st = if (step > 0) step else 1.0
        fun nudge(d: Double) { v = (Math.round((v - lo) / st + d / st) * st + lo).coerceIn(lo, max(hi, lo)).toFloat() }
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
            OutlinedButton({ nudge(-st) }, Modifier.width(60.dp), contentPadding = PaddingValues(0.dp)) { Text("−", fontSize = 24.sp) }
            Text(f1(v.toDouble(), if (step < 1.0) 1 else 0), fontSize = 40.sp, fontWeight = FontWeight.Light, textAlign = TextAlign.Center)
            OutlinedButton({ nudge(st) }, Modifier.width(60.dp), contentPadding = PaddingValues(0.dp)) { Text("+", fontSize = 24.sp) }
        }
        Slider(v, { v = it }, valueRange = lo.toFloat()..max(hi, lo + 0.001).toFloat(), steps = steps)
        Row(Modifier.fillMaxWidth()) { Text(f1(lo, if (step < 1.0) 1 else 0), color = Mut, fontSize = 12.sp, modifier = Modifier.weight(1f)); Text(f1(hi, if (step < 1.0) 1 else 0), color = Mut, fontSize = 12.sp) }
        if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
        confirmButton = { TextButton({ save(Math.round((lo + Math.round((v - lo) / step) * step) * 10000.0) / 10000.0) }) { Text("Zapisz") } }, dismissButton = { TextButton(close) { Text("Anuluj") } })
}

@Composable
fun AppPinCard(ui: Ui) {
    var set by remember { mutableStateOf(AppLock.isSet()) }
    var bio by remember { mutableStateOf(AppLock.biometricEnabled()) }
    var pin by remember { mutableStateOf("") }
    val activity = LocalContext.current as? androidx.fragment.app.FragmentActivity
    Card("Zabezpieczenie aplikacji") {
        Text("Chroni wejście do aplikacji. Jest niezależne od poziomów dostępu kotła.", color = Mut, fontSize = 13.sp)
        OutlinedTextField(pin, { pin = it.filter(Char::isDigit).take(12) }, label = { Text("Nowy PIN (4–12 cyfr)") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), modifier = Modifier.fillMaxWidth().padding(top = 8.dp))
        Row(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Button({ if (pin.length >= 4) { AppLock.set(pin); pin = ""; set = true; Ctl.appUnlocked = true; ui.toast("PIN ustawiony") } else ui.toast("Min. 4 cyfry") }) { Text(if (set) "Zmień PIN" else "Ustaw PIN") }
            if (set) GlassButton({ AppLock.clear(); BoilerAccess.lock(); set = false; bio = false; Ctl.appUnlocked = true; ui.toast("Zabezpieczenie wyłączone") }) { Text("Wyłącz", color = Txt) }
        }
        if (set) {
            Row(Modifier.fillMaxWidth().padding(top = 10.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Biometria", color = Txt)
                    Text("Odcisk palca / twarz, jeśli telefon obsługuje.", color = Mut, fontSize = 12.sp)
                }
                Switch(checked = bio, onCheckedChange = { want ->
                    val a = activity
                    val ok = a != null && BiometricManager.from(a).canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_WEAK) == BiometricManager.BIOMETRIC_SUCCESS
                    if (want && !ok) ui.toast("Biometria nie jest dostępna na tym telefonie.") else { bio = want; AppLock.setBiometric(want) }
                })
            }
        }
    }
}

private fun showBiometric(activity: androidx.fragment.app.FragmentActivity, ok: () -> Unit, fail: (String) -> Unit) {
    val prompt = BiometricPrompt(activity, object : BiometricPrompt.AuthenticationCallback() {
        override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) { ok() }
        override fun onAuthenticationError(code: Int, msg: CharSequence) { fail(msg.toString()) }
    })
    val info = BiometricPrompt.PromptInfo.Builder()
        .setTitle("Odblokuj TeklaPellet")
        .setSubtitle("Użyj biometrii telefonu")
        .setNegativeButtonText("Użyj PIN-u")
        .build()
    prompt.authenticate(info)
}

@Composable
fun LockScreen(onOk: () -> Unit) {
    var pin by remember { mutableStateOf("") }; var err by remember { mutableStateOf("") }
    val ctx = LocalContext.current
    Column(Modifier.fillMaxSize().background(Bg).padding(32.dp), verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
        Text("TeklaPellet", color = Txt, fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(16.dp))
        OutlinedTextField(pin, { pin = it.filter(Char::isDigit).take(12) }, label = { Text("PIN aplikacji") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword))
        if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp))
        Button({ val e = AppLock.check(pin); if (e == null) onOk() else { err = e; pin = "" } }, Modifier.padding(top = 12.dp)) { Text("Odblokuj PIN-em") }
        if (AppLock.biometricEnabled() && ctx is androidx.fragment.app.FragmentActivity) {
            GlassButton({ showBiometric(ctx, onOk) { err = it } }, Modifier.padding(top = 8.dp)) { Text("Odblokuj biometrią") }
        }
    }
}

@Composable
fun LogView(ui: Ui) {
    var l by remember { mutableStateOf<List<String>?>(null) }; LaunchedEffect(Unit) { l = ui.src.log() }
    Card("Dziennik") { if (l == null) Text("…", color = Mut) else if (l!!.isEmpty()) Text("Brak wpisów", color = Mut); for (x in l ?: emptyList()) Text(x, color = Mut, fontSize = 12.sp, fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace) }
}

@Composable
fun ModuleView(ui: Ui) {
    val scope = rememberCoroutineScope(); var wifi by remember { mutableStateOf("…") }; var nets by remember { mutableStateOf<List<Pair<String, Int>>?>(null) }
    var ask by remember { mutableStateOf<String?>(null) }; var ssid by remember { mutableStateOf("") }; var txt by remember { mutableStateOf("") }; var err by remember { mutableStateOf("") }
    var unlocked by remember { mutableStateOf(ui.src.serviceUnlocked) }; var cl by remember { mutableStateOf<List<ClientRow>>(emptyList()) }; var recCode by remember { mutableStateOf("") }; var recSaved by remember { mutableStateOf(false) }; var beta by remember { mutableStateOf<Pair<String, String>?>(null) }; var bst by remember { mutableStateOf<Pair<Int, String>?>(null) }; var ipi by remember { mutableStateOf<IpInfo?>(null) }; var ipBusy by remember { mutableStateOf(false) }
    val clip = androidx.compose.ui.platform.LocalClipboardManager.current
    val picker = androidx.activity.compose.rememberLauncherForActivityResult(androidx.activity.result.contract.ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) scope.launch { val data = withContext(kotlinx.coroutines.Dispatchers.IO) { Ctl.ctx.contentResolver.openInputStream(uri)?.use { it.readBytes() } }; if (data == null) ui.toast("Nie można odczytać pliku") else if (!ui.src.serviceUnlocked) ui.toast("Najpierw odblokuj operacje serwisowe") else FwJob.start(ui.src, null, "plik firmware", "") { data to null } }
    }
    var ant by remember { mutableStateOf<Antenna?>(null) }; var antAsked by remember { mutableStateOf(false) }; var antBusy by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { wifi = ui.src.wifiStatus(); ant = ui.src.antenna(); antAsked = true }
    Card("Moduł ESP") {
        RowItem("Operacje serwisowe", if (unlocked) "odblokowane ✓" else "odblokuj ›") { txt = ""; err = ""; ask = "unlock" }
        RowItem("Nazwa urządzenia", "zmień ›") { txt = ""; err = ""; ask = "name" }
        RowItem("Adres IP (DHCP / stały)", "ustaw ›") { scope.launch { ipi = ui.src.ipInfo(); if (ipi == null && !unlocked) ui.toast("Najpierw odblokuj operacje serwisowe") else if (ipi != null) { err = ""; ask = "ip" } } }
        RowItem("Wi-Fi (z wykrywaniem sieci)", wifi) { scope.launch { val n = ui.src.wifiScan(); if (n.isEmpty() && !unlocked) ui.toast("Najpierw odblokuj operacje serwisowe") else { nets = n; ask = "scan" } } }
        RowItem("Antena Wi-Fi", ant?.let { (if (it.external) "zewnętrzna" else "wbudowana") + (if (it.rssi != 0) " · ${it.rssi} dBm" else "") + " ›" } ?: if (antAsked) "sprawdź ›" else "…") { scope.launch { ant = ui.src.antenna(); if (ant == null) ui.toast("Brak danych o antenie. Potrzebny firmware modułu 0.5.59 lub nowszy.") else { err = ""; ask = "antenna" } } }
        RowItem("Hasło urządzenia", "zmień ›") { txt = ""; err = ""; ask = "pw" }
        RowItem("Zegar kotła z telefonu", "ustaw teraz ›") { scope.launch { val e = ui.src.syncClockNow(); ui.toast(e ?: "Zegar kotła ustawiony") } }
        if (BoilerAccess.dev()) { RowItem("Aktualizacja: plik firmware (.bin)", "wgraj ›") { picker.launch("*/*") }
            FwProgressView()
            RowItem("Kanał BETA (OTA z GitHub)", "›") { txt = ""; err = ""; scope.launch { beta = ui.src.betaInfo(); ask = "beta" } } }
        RowItem("Sparowani klienci", "›") { scope.launch { cl = ui.src.clients(); if (cl.isEmpty() && !unlocked) ui.toast("Najpierw odblokuj operacje serwisowe") else ask = "clients" } }
        RowItem("Kod odzyskiwania hasła", "nowy ›") { recCode = newRecoveryCode(); recSaved = false; err = ""; ask = "recovery" }
        RowItem("Dziennik", "›") { ui.go("log") }
        RowItem("Sieć CAN (moduły)", "›") { ui.go("network") }
        RowItem("Restart modułu", "›") { txt = ""; err = ""; ask = "restart" }
        RowItem("Reset fabryczny", "›") { txt = ""; err = ""; ask = "factory" }
        Text("Operacje serwisowe (Wi-Fi, hasło, nazwa, klienci, aktualizacje, restart) wymagają jednorazowego podania hasła urządzenia (ważne 5 min, aplikacja odnawia je w tle do zamknięcia). Podpisy plików sprawdza urządzenie.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 8.dp))
    }
    when (ask) {
        "unlock", "name" -> AlertDialog(onDismissRequest = { ask = null }, title = { Text(if (ask == "unlock") "Hasło urządzenia" else "Nowa nazwa urządzenia (max 23 znaki)") }, text = { Column { OutlinedTextField(txt, { txt = it }, singleLine = true, visualTransformation = if (ask == "unlock") PasswordVisualTransformation() else androidx.compose.ui.text.input.VisualTransformation.None); if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
            confirmButton = { TextButton({ scope.launch { val a = ask; val e = if (a == "unlock") ui.src.serviceUnlock(txt) else ui.src.setDeviceName(txt.trim()); if (e == null) { if (a == "unlock") unlocked = true; ui.toast(if (a == "unlock") "Odblokowano" else "Zapisano"); ask = null } else err = e } }) { Text("OK") } }, dismissButton = { TextButton({ ask = null }) { Text("Anuluj") } })
        "ip" -> { val cur = ipi!!; var dh by remember { mutableStateOf(cur.dhcp) }; var a by remember { mutableStateOf(cur.ip) }; var m by remember { mutableStateOf(cur.mask) }; var g by remember { mutableStateOf(cur.gw) }; var d1 by remember { mutableStateOf(cur.dns1) }; var d2 by remember { mutableStateOf(cur.dns2) }
            AlertDialog(onDismissRequest = { if (!ipBusy) ask = null }, title = { Text("Adres IP modułu") }, text = { Column {
                Row(verticalAlignment = Alignment.CenterVertically) { Text("Automatycznie (DHCP)", color = Txt, modifier = Modifier.weight(1f)); Switch(dh, { dh = it }) }
                if (!dh) for ((l, v, set) in listOf(Triple("Adres IP", a, { x: String -> a = x }), Triple("Maska", m, { x: String -> m = x }), Triple("Brama", g, { x: String -> g = x }), Triple("DNS 1", d1, { x: String -> d1 = x }), Triple("DNS 2 (opcjonalnie)", d2, { x: String -> d2 = x })))
                    OutlinedTextField(v, set, label = { Text(l) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                Text("Po zmianie aplikacja połączy się z nowym adresem i potwierdzi go (do 60 s). Bez potwierdzenia moduł wraca do poprzednich ustawień.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 6.dp))
                if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
                confirmButton = { TextButton({ ipBusy = true; err = ""; scope.launch { val e = ui.src.ipApply(IpInfo(dh, a.trim(), m.trim(), g.trim(), d1.trim(), d2.trim())); ipBusy = false; if (e == null) { ui.toast("Adres zmieniony i potwierdzony"); ask = null } else err = e } }, enabled = !ipBusy) { Text(if (ipBusy) "Zmieniam…" else "Zastosuj") } }, dismissButton = { TextButton({ ask = null }, enabled = !ipBusy) { Text("Anuluj") } }) }
        "antenna" -> { val ext = ant?.external == true
            AlertDialog(onDismissRequest = { if (!antBusy) ask = null }, title = { Text("Antena Wi-Fi modułu") }, text = { Column {
                Text("Pracuje: " + (if (ext) "zewnętrzna" else "wbudowana") + (ant?.rssi?.takeIf { it != 0 }?.let { ", sygnał $it dBm" } ?: ""), color = Txt)
                Text("Zewnętrzna wymaga anteny wpiętej w gniazdo U.FL na płytce ESP. Próba trwa do 45 s. Gdy na nowej antenie nie ma sieci albo zewnętrzna jest wyraźnie słabsza, moduł sam wraca do poprzedniej.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 6.dp))
                if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp)) } },
                confirmButton = { TextButton({ antBusy = true; err = ""; scope.launch { val e = ui.src.antennaSet(!ext); ant = ui.src.antenna() ?: ant; antBusy = false; if (e == null) ui.toast("Antena przełączona" + (ant?.takeIf { it.before != 0 && it.after != 0 }?.let { ": ${it.before} → ${it.after} dBm" } ?: "")) else err = e } }, enabled = !antBusy) { Text(if (antBusy) "Sprawdzam…" else if (ext) "Przełącz na wbudowaną" else "Przełącz na zewnętrzną") } },
                dismissButton = { TextButton({ ask = null }, enabled = !antBusy) { Text("Zamknij") } }) }
        "beta" -> AlertDialog(onDismissRequest = { ask = null }, title = { Text("Kanał BETA") }, text = { Column {
            Text("Pracuje: " + (beta?.first ?: "?") + " · w kanale: " + (beta?.second ?: "brak połączenia"), color = Txt)
            Text("Wymaga hasła konta DEV (osobne hasło w module, ustawiane na stronie serwisowej).", color = Mut, fontSize = 12.sp)
            OutlinedTextField(txt, { txt = it }, label = { Text("Hasło konta DEV") }, singleLine = true, visualTransformation = PasswordVisualTransformation())
            bst?.let { Text("Stan: " + it.first + " " + it.second, color = Acc2, fontSize = 13.sp) }
            if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
            confirmButton = { TextButton({ scope.launch { err = ""; var e = ui.src.devUnlock(txt); if (e == null) e = ui.src.betaStart(); if (e != null) err = e else { repeat(120) { kotlinx.coroutines.delay(2000); bst = ui.src.betaStatus() } } } }) { Text("Aktualizuj z BETA") } },
            dismissButton = { TextButton({ ask = null }) { Text("Zamknij") } })
        "clients" -> AlertDialog(onDismissRequest = { ask = null }, title = { Text("Sparowani klienci") }, text = { Column {
            Text("Zapis do kotła jest dozwolony tylko dla klientów z uprawnieniem „odczyt i zapis”. Zmiana wchodzi od razu.", color = Mut, fontSize = 12.sp)
            for (c in cl) Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text(c.name, color = Txt); Text(if (c.write) "odczyt i zapis" else "tylko odczyt", color = Mut, fontSize = 11.sp) }
                Switch(c.write, { v -> scope.launch { val e = ui.src.setClientWrite(c.i, v); if (e == null) cl = ui.src.clients() else ui.toast(e) } })
                TextButton({ scope.launch { val e = ui.src.revokeClient(c.i); if (e == null) cl = ui.src.clients() else ui.toast(e) } }) { Text("Usuń", color = Bad) } }
            if (cl.isEmpty()) Text("Brak") } }, confirmButton = {}, dismissButton = { TextButton({ ask = null }) { Text("Zamknij") } })
        "recovery" -> AlertDialog(onDismissRequest = { ask = null }, title = { Text("Kod odzyskiwania hasła") }, text = { Column {
            Text(recCode, color = Acc2, fontSize = 20.sp, fontWeight = FontWeight.Bold)
            Text(if (recSaved) "Zapisano w module. Zapisz ten kod w bezpiecznym miejscu - nie będzie już widoczny; poprzedni kod przestał działać." else "Nowy kod zastąpi poprzedni. Najpierw zapisz go w module, potem zanotuj. Pozwala ustawić nowe hasło bez fizycznego dostępu.", color = Mut, fontSize = 13.sp)
            if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
            confirmButton = { if (!recSaved) TextButton({ scope.launch { val e = ui.src.setRecovery(recCode); if (e == null) recSaved = true else err = e } }) { Text("Zapisz w module") } else TextButton({ clip.setText(androidx.compose.ui.text.AnnotatedString(recCode)) }) { Text("Kopiuj") } }, dismissButton = { TextButton({ ask = null }) { Text("Zamknij") } })
        "scan" -> AlertDialog(onDismissRequest = { ask = null }, title = { Text("Wi-Fi") }, text = { Column { for ((n, r) in nets ?: emptyList()) Row(Modifier.fillMaxWidth().clickable { ssid = n; txt = ""; err = ""; ask = "wifipw" }.padding(vertical = 10.dp)) { Text(n, modifier = Modifier.weight(1f)); Text("$r dBm", color = Mut) }; if (nets.isNullOrEmpty()) Text("Brak sieci") } }, confirmButton = {}, dismissButton = { TextButton({ ask = null }) { Text("Zamknij") } })
        "wifipw", "pw", "restart", "factory" -> {
            val title = when (ask) { "wifipw" -> "Hasło sieci $ssid"; "pw" -> "Nowe hasło (min. 8 znaków)"; "restart" -> "Restart - podaj hasło urządzenia"; else -> "Reset fabryczny kasuje hasło, sieć i ustawienia modułu. Podaj hasło" }
            AlertDialog(onDismissRequest = { ask = null }, title = { Text(title) }, text = { Column { OutlinedTextField(txt, { txt = it }, singleLine = true, visualTransformation = PasswordVisualTransformation()); if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
                confirmButton = { TextButton({ scope.launch { val a = ask; val e = when (a) { "wifipw" -> ui.src.wifiSave(ssid, txt); "pw" -> ui.src.changePassword(txt); "restart" -> ui.src.restart(txt); else -> ui.src.factoryReset(txt) }; if (e == null) { ui.toast("Wykonano"); ask = null } else err = e } }) { Text("OK") } }, dismissButton = { TextButton({ ask = null }) { Text("Anuluj") } })
        }
    }
}

/** Wiersz menu panelu "Jezyk (Language)", poziom 1 (PID system.language, 8 jezykow; panel przelacza cyklicznie). Zapis po wyborze i OK; indeks jezyka = INFERENCE (kolejnosc tablic tekstow PL EN LT SK CZ ES RO EST). */
@Composable
fun LanguageRow(ui: Ui) {
    var cur by remember { mutableStateOf<Int?>(null) }; var open by remember { mutableStateOf(false) }; var err by remember { mutableStateOf("") }; val scope = rememberCoroutineScope()
    LaunchedEffect(Unit) { cur = ui.src.read(listOf("system.language"))["system.language"]?.let { Math.round(it).toInt() } }
    if (ui.gone("system.language")) return
    Row(Modifier.fillMaxWidth().heightIn(min = 52.dp).clickable(enabled = cur != null) { open = true }.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Text("Język (Language)", color = Txt, fontSize = 15.sp, modifier = Modifier.weight(1f)); Text(cur?.let { PANEL_LANGUAGES.getOrNull(it) ?: it.toString() } ?: "…", color = Mut, fontSize = 13.sp)
    }
    if (open) ChooseDialog("Język (Language)", PANEL_LANGUAGES.mapIndexed { i, n -> Opt(i, n) }, cur, err, { open = false }) { v -> scope.launch { val e = ui.src.write("system.language", v.toDouble()); if (e == null) { cur = v; open = false } else err = e } }
}

/** Wiersz menu panelu "Alarm dźwiękowy" (przełącznik, PID system.sound_alarm_activation, poziom 1). */
@Composable
fun BeepRow(ui: Ui) {
    var on by remember { mutableStateOf<Boolean?>(null) }; val scope = rememberCoroutineScope()
    LaunchedEffect(Unit) { on = ui.src.read(listOf("system.sound_alarm_activation"))["system.sound_alarm_activation"]?.let { it != 0.0 } }
    if (ui.gone("system.sound_alarm_activation")) return
    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp, horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
        Text("Alarm dźwiękowy", color = Txt, fontSize = 15.sp, modifier = Modifier.weight(1f))
        Switch(on == true, { v -> scope.launch { val e = ui.src.write("system.sound_alarm_activation", if (v) 1.0 else 0.0); if (e == null) on = v else ui.toast(e) } }, enabled = on != null)
    }
}