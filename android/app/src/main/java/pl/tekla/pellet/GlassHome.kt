package pl.tekla.pellet

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.max
import kotlinx.coroutines.launch

private data class GlassModule(
    val id: String,
    val title: String,
    val icon: Int,
    val valuePid: String? = null,
    val setPid: String? = null,
    val secondPid: String? = null,
    val secondLabel: String? = null,
    val active: Boolean = false,
    val accent: Color
)

@Composable
fun GlassHomeHeader(ui: Ui, connected: Boolean) {
    val t = LocalTeklaGlassTheme.current
    Row(Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 10.dp, vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.width(42.dp), contentAlignment = Alignment.Center) {
            Ic(61, 34.dp)
        }
        Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
            Text("TeklaPellet", color = t.text, fontSize = 25.sp, fontWeight = FontWeight.SemiBold)
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Box(Modifier.size(10.dp).clip(CircleShape).background(if (connected) t.activeGreen else t.alarm))
                Text(if (connected) "Połączono" else "Brak połączenia", color = t.textSecondary, fontSize = 14.sp)
            }
        }
        Box(Modifier.width(42.dp).height(54.dp).clickable { ui.go("alarms") }, contentAlignment = Alignment.Center) {
            Ic(78, 26.dp)
            if (ui.alarmActive) Box(Modifier.align(Alignment.TopEnd).size(12.dp).clip(CircleShape).background(t.alarm).border(1.dp, t.background, CircleShape))
        }
    }
}

@Composable
fun GlassHome(ui: Ui, connected: Boolean) {
    val t = LocalTeklaGlassTheme.current
    val modules = glassModules(ui)
    val pages = modules.chunked(6).ifEmpty { listOf(emptyList()) }
    val pager = rememberPagerState(pageCount = { pages.size })
    Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        GlassBoilerCard(ui)
        HorizontalPager(state = pager, modifier = Modifier.fillMaxWidth().weight(1f), pageSpacing = 10.dp) { page ->
            Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                val rows = pages[page]
                // Home ma stałą siatkę 2×3. Kafelki nie rozciągają się pionowo,
                // gdy na danej stronie jest mniej modułów — zachowujemy proporcje
                // Modern Glass i miejsce na kolejne moduły konfiguracji.
                for (row in 0 until 3) {
                    Row(
                        Modifier.fillMaxWidth().weight(1f),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        val left = rows.getOrNull(row * 2)
                        val right = rows.getOrNull(row * 2 + 1)
                        if (left != null) {
                            GlassModuleTile(left, Modifier.weight(1f)) { ui.go(left.id) }
                        } else {
                            Spacer(Modifier.weight(1f))
                        }
                        if (right != null) {
                            GlassModuleTile(right, Modifier.weight(1f)) { ui.go(right.id) }
                        } else {
                            Spacer(Modifier.weight(1f))
                        }
                    }
                }
            }
        }
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Center) {
            repeat(pages.size) { i ->
                Box(Modifier.padding(horizontal = 4.dp).size(if (i == pager.currentPage) 9.dp else 8.dp).clip(CircleShape).background(if (i == pager.currentPage) t.accent else t.idleLed))
            }
        }
    }
}

@Composable
private fun GlassBoilerCard(ui: Ui) {
    val t = LocalTeklaGlassTheme.current
    val temp = ui.n("0x2001")
    val set = ui.n("0x2004")
    val state = ui.n("0x2007")?.toInt() ?: 0
    val running = state in 1..8
    val power = ui.n("0x4005") ?: 0.0
    val burn = ui.n("0x3710") ?: 0.0
    val image = ui.m.boilerImages[ui.n("0x370A")?.toInt() ?: 2] ?: 12

    GlassSurface(Modifier.fillMaxWidth().height(250.dp).clickable { ui.go("kociol") }) {
        Column(Modifier.fillMaxSize()) {
            Row(
                Modifier.fillMaxWidth().height(190.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(Modifier.width(116.dp).fillMaxHeight(), contentAlignment = Alignment.Center) {
                    Ic(image, 112.dp)
                }
                Column(
                    Modifier.weight(1f).fillMaxHeight(),
                    verticalArrangement = Arrangement.Center
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("Kocioł", color = t.text, fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
                        Spacer(Modifier.weight(1f))
                        Text("›", color = t.text, fontSize = 36.sp, fontWeight = FontWeight.Light)
                    }
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Box(Modifier.size(11.dp).clip(CircleShape).background(if (running) t.activeGreen else t.idleLed))
                        Text(if (running) "Praca" else "Postój", color = if (running) t.activeGreen else t.textSecondary, fontSize = 17.sp, fontWeight = FontWeight.Medium)
                    }
                    Row(verticalAlignment = Alignment.Bottom) {
                        Text(f1(temp), color = t.text, fontSize = 46.sp, fontWeight = FontWeight.Light)
                        Text("°C", color = t.textSecondary, fontSize = 18.sp, modifier = Modifier.padding(bottom = 7.dp, start = 2.dp))
                    }
                    Text("→ ${f1(set, 1)} °C", color = t.accent, fontSize = 18.sp, fontWeight = FontWeight.Medium)
                }
                Column(
                    Modifier.width(78.dp).fillMaxHeight().padding(end = 4.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    Ic(61, 34.dp)
                    Text("${f1(power, 0)} %", color = t.text, fontSize = 18.sp)
                    Text("${f1(burn, 1)} kg/h", color = t.textSecondary, fontSize = 13.sp)
                }
            }

            val cells = ui.m.screens["kociol"]?.bar ?: emptyList()
            if (cells.isNotEmpty()) {
                Spacer(Modifier.height(1.dp).fillMaxWidth().background(t.border.copy(alpha = 0.65f)))
                Row(
                    Modifier.fillMaxWidth().height(58.dp),
                    horizontalArrangement = Arrangement.SpaceEvenly,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    val frame = LocalFrame.current
                    for (c in cells) {
                        val on = (ui.n(c.p)?.toInt() ?: 0) != 0
                        val icon = when {
                            c.k == "pump" -> if (on && ui.m.pumpFrames.isNotEmpty()) {
                                ui.m.pumpFrames[frame % ui.m.pumpFrames.size]
                            } else {
                                ui.m.pumpFrames.firstOrNull() ?: 138
                            }
                            c.k == "mixer" -> when (ui.n(c.p)?.toInt() ?: 0) {
                                1 -> 106
                                2 -> 107
                                else -> 107
                            }
                            c.fr.isNotEmpty() -> c.fr[(frame / 8) % c.fr.size]
                            else -> 34
                        }
                        Column(
                            Modifier.fillMaxHeight().weight(1f),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.Center
                        ) {
                            Box(Modifier.height(36.dp), contentAlignment = Alignment.Center) {
                                Ic(icon, 31.dp, Modifier.alpha(if (on) 1f else 0.27f))
                            }
                            Text(
                                when (c.k) {
                                    "pump" -> "Pompa"
                                    "mixer" -> "Mieszacz"
                                    "grate" -> "Ruszt"
                                    else -> c.k.replaceFirstChar { it.uppercase() }
                                },
                                color = if (on) t.textSecondary else t.textMuted,
                                fontSize = 9.sp,
                                maxLines = 1
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun GlassModuleTile(m: GlassModule, modifier: Modifier, click: () -> Unit) {
    val t = LocalTeklaGlassTheme.current
    GlassTileTemplate(
        modifier = modifier,
        active = m.active,
        activeColor = m.accent,
        click = click,
        icon = {
            if (m.id == "fuel") {
                val fuel = Ctl.source?.values?.value?.get("0x3601") ?: 0.0
                val cap = Ctl.source?.values?.value?.get("0x3600") ?: 0.0
                val res = Ctl.source?.values?.value?.get("0x3603") ?: 0.0
                val (dots, empty) = fuelDots(fuel, cap, res)
                HopperIcon(dots, empty, 40.dp, 48.dp)
            } else Ic(m.icon, 36.dp)
        },
        body = {
            Text(m.title, color = t.text, fontSize = 17.sp, fontWeight = FontWeight.Medium, maxLines = 1)
            m.valuePid?.let { pid ->
                val value = Ctl.source?.values?.value?.get(pid)
                val unit = if (m.id == "fuel") " kg" else " °C"
                Text("${f1(value)}$unit", color = t.text, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
            }
            m.secondPid?.let { pid ->
                val value = Ctl.source?.values?.value?.get(pid)
                Text("${m.secondLabel ?: ""} ${f1(value)}", color = t.textSecondary, fontSize = 13.sp)
            }
            m.setPid?.let { pid ->
                Text("→ ${f1(Ctl.source?.values?.value?.get(pid), 1)} °C", color = t.accent, fontSize = 13.sp)
            }
        },
        trailing = if (m.id == "fuel") null else {
            { Text("›", color = t.textSecondary, fontSize = 28.sp, fontWeight = FontWeight.Light) }
        }
    )
}

@Composable
private fun GlassTileTemplate(
    modifier: Modifier,
    active: Boolean,
    activeColor: Color,
    click: () -> Unit,
    icon: @Composable () -> Unit,
    body: @Composable ColumnScope.() -> Unit,
    trailing: (@Composable () -> Unit)?
) {
    GlassSurface(modifier.clickable(onClick = click), active = active, activeColor = activeColor) {
        Row(Modifier.fillMaxSize(), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.width(52.dp), contentAlignment = Alignment.Center) { icon() }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.Center, content = body)
            if (trailing != null) Box(Modifier.width(28.dp), contentAlignment = Alignment.Center) { trailing() }
        }
    }
}

@Composable
private fun GlassSurface(
    modifier: Modifier = Modifier,
    active: Boolean = false,
    activeColor: Color = Color.Transparent,
    content: @Composable ColumnScope.() -> Unit
) {
    val t = LocalTeklaGlassTheme.current
    Box(
        modifier.clip(RoundedCornerShape(20.dp))
            .background(
                Brush.linearGradient(
                    listOf(t.surfaceStrong, t.surface, if (active) activeColor.copy(alpha = 0.055f) else t.surface)
                )
            )
            .border(1.dp, t.border, RoundedCornerShape(20.dp))
            .padding(horizontal = 14.dp, vertical = 10.dp)
    ) {
        Column(content = content)
    }
}

private fun glassModules(ui: Ui): List<GlassModule> {
    val v = ui.v
    val out = mutableListOf<GlassModule>()
    val co = (v["0x2105"] ?: 0.0).toInt()
    if (co >= 1) out += GlassModule("co1", if (co >= 2) "CO1" else "CO", 62, "0x4001", "0x22F5", active = (v["0x2064"] ?: 0.0) > 0, accent = Color(0xFF72D94C))
    if (co >= 2) out += GlassModule("co2", "CO2", 63, "0x4002", "0x22F6", active = (v["0x2065"] ?: 0.0) > 0, accent = Color(0xFF72D94C))
    if ((v["0x2106"] ?: 0.0) != 0.0) out += GlassModule("cwu", "CWU", 66, "0x2110", "0x201A", active = (v["0x2014"] ?: 0.0) > 0, accent = Color(0xFF5AB4FF))
    out += GlassModule("fuel", "Paliwo", 69, "0x3601", null, secondPid = "0x3600", secondLabel = "pojemność", accent = Color(0xFFFFA52E))
    if ((v["0x2107"] ?: 0.0) != 0.0) out += GlassModule("bufor", "Bufor", 67, "0x2112", null, secondPid = "0x2113", secondLabel = "dół", accent = Color(0xFF5AB4FF))
    if ((v["0x2108"] ?: 0.0) != 0.0) out += GlassModule("solary", "Solary", 71, "0x2109", null, secondPid = "0x2101", secondLabel = "moc", accent = Color(0xFFFFB52E))
    if ((v["0x350C"] ?: 0.0) != 0.0) out += GlassModule("kaskada", "Kaskada", 70, null, null, accent = Color(0xFFB48CFF))
    if ((v["0x3525"] ?: 0.0) != 0.0) out += GlassModule("magazyn", "Magazyn paliwa", 69, null, null, accent = Color(0xFFFFA52E))
    return out
}

@Composable
fun GlassBottomBar(ui: Ui, screen: String) {
    val t = LocalTeklaGlassTheme.current
    val scope = rememberCoroutineScope()
    val v = ui.v
    val co = (v["0x2105"] ?: 0.0).toInt()
    val tabs = buildList {
        add(Triple("home", "Pulpit", 75))
        add(Triple("kociol", "Kocioł", 60))
        if (co >= 1) add(Triple("co1", "CO", 62))
        if ((v["0x2106"] ?: 0.0) != 0.0) add(Triple("cwu", "CWU", 66))
        add(Triple("power", "Power", 59))
        add(Triple("more", "Menu", 77))
    }.take(6)
    GlassSurface(Modifier.navigationBarsPadding().fillMaxWidth().height(70.dp)) {
        Row(Modifier.fillMaxSize(), horizontalArrangement = Arrangement.SpaceEvenly, verticalAlignment = Alignment.CenterVertically) {
            for ((id, title, icon) in tabs) {
                val selected = screen == id
                Column(
                    Modifier.weight(1f).fillMaxHeight().clickable {
                        if (id == "power") {
                            val p = ui.n("0x2005") ?: 0.0
                            if (!ui.full) ui.toast("Sterowanie wymaga autoryzacji.")
                            else {
                                ui.toast("Wysyłam zmianę z odczytem zwrotnym…")
                                scope.launch { ui.src.write("0x2005", if (p > 0) 0.0 else 1.0) }
                            }
                        } else ui.go(id)
                    },
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center
                ) {
                    if (icon == 59) {
                        Box(Modifier.size(25.dp), contentAlignment = Alignment.Center) {
                            Box(Modifier.size(20.dp).border(2.dp, if ((v["0x2005"] ?: 0.0) > 0) t.activeGreen else t.textSecondary, CircleShape))
                        }
                    } else Ic(icon, 24.dp)
                    Text(title, color = if (selected) t.accent else t.textSecondary, fontSize = 9.sp, maxLines = 1)
                }
            }
        }
    }
}
