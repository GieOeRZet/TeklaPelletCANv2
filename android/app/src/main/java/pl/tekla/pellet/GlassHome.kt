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
import androidx.compose.ui.draw.blur
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.res.painterResource
import dev.chrisbanes.haze.HazeState
import dev.chrisbanes.haze.HazeStyle
import dev.chrisbanes.haze.HazeTint
import dev.chrisbanes.haze.hazeEffect
import dev.chrisbanes.haze.hazeSource
import androidx.compose.ui.layout.ContentScale
import androidx.compose.foundation.Image
import kotlin.math.max
import kotlinx.coroutines.launch


internal val LocalHazeState = compositionLocalOf<HazeState> { error("Haze state is not provided") }

private data class HomeMetrics(
    val boilerH: Dp,
    val boilerTopH: Dp,
    val boilerOutH: Dp,
    val gridH: Dp,
    val tileH: Dp
) {
    companion object {
        fun from(available: Dp, rows: Int): HomeMetrics {
            val boilerH = available * 0.34f
            val boilerOutH = (boilerH * 0.20f).coerceIn(34.dp, 52.dp)
            val boilerTopH = boilerH - boilerOutH - 1.dp
            val gridH = available * if (rows >= 3) 0.60f else 0.30f
            val tileH = if (rows > 0) (gridH - 8.dp * (rows - 1)) / rows else 0.dp
            return HomeMetrics(boilerH, boilerTopH, boilerOutH, gridH, tileH)
        }
    }
}

private enum class GlassGlyph { Heating, Water, Fuel, Buffer, Solar, Cascade, Warehouse }

private data class GlassModule(
    val id: String,
    val title: String,
    val glyph: GlassGlyph,
    val valuePid: String? = null,
    val setPid: String? = null,
    val secondPid: String? = null,
    val secondLabel: String? = null,
    val active: Boolean = false,
    val accent: Color
)

@Composable
private fun GlassGlyphIcon(kind: GlassGlyph, size: Dp, tint: Color, modifier: Modifier = Modifier) {
    Canvas(modifier.size(size)) {
        val s = size.toPx()
        val w = s * .075f
        val p = androidx.compose.ui.graphics.Paint().apply {
            color = tint
            style = androidx.compose.ui.graphics.PaintingStyle.Stroke
            strokeWidth = w
            strokeCap = androidx.compose.ui.graphics.StrokeCap.Round
            strokeJoin = androidx.compose.ui.graphics.StrokeJoin.Round
        }
        fun line(x1: Float,y1: Float,x2: Float,y2: Float) = drawLine(tint, Offset(x1,y1), Offset(x2,y2), w, StrokeCap.Round)
        when (kind) {
            GlassGlyph.Heating -> {
                val left=s*.14f; val top=s*.24f; val right=s*.86f; val bottom=s*.76f
                drawRoundRect(tint.copy(alpha=.12f), Offset(left,top), Size(right-left,bottom-top), cornerRadius=CornerRadius(s*.08f))
                for(i in 0..5){ val x=left+s*.10f+i*s*.12f; line(x,top+s*.08f,x,bottom-s*.08f) }
                line(left,bottom+s*.05f,right,bottom+s*.05f)
            }
            GlassGlyph.Water -> {
                val path = androidx.compose.ui.graphics.Path().apply {
                    moveTo(s*.50f, s*.12f)
                    cubicTo(s*.42f, s*.28f, s*.25f, s*.47f, s*.25f, s*.62f)
                    cubicTo(s*.25f, s*.80f, s*.36f, s*.90f, s*.50f, s*.90f)
                    cubicTo(s*.64f, s*.90f, s*.75f, s*.80f, s*.75f, s*.62f)
                    cubicTo(s*.75f, s*.47f, s*.58f, s*.28f, s*.50f, s*.12f)
                    close()
                }
                drawPath(path, tint, style=androidx.compose.ui.graphics.drawscope.Stroke(width=w))
            }
            GlassGlyph.Fuel -> {
                drawRoundRect(tint.copy(alpha=.08f), Offset(s*.22f,s*.12f), Size(s*.56f,s*.72f), cornerRadius=CornerRadius(s*.08f))
                line(s*.30f,s*.73f,s*.70f,s*.73f)
                drawCircle(tint, s*.055f, Offset(s*.40f,s*.73f))
                drawCircle(tint, s*.055f, Offset(s*.60f,s*.73f))
            }
            GlassGlyph.Buffer -> {
                drawOval(tint.copy(alpha=.08f), Offset(s*.22f,s*.10f), Size(s*.56f,s*.18f))
                drawRoundRect(tint.copy(alpha=.05f), Offset(s*.22f,s*.19f), Size(s*.56f,s*.62f), cornerRadius=CornerRadius(s*.04f))
                drawOval(tint, Offset(s*.22f,s*.72f), Size(s*.56f,s*.18f), style=androidx.compose.ui.graphics.drawscope.Stroke(width=w))
                line(s*.22f,s*.19f,s*.22f,s*.81f); line(s*.78f,s*.19f,s*.78f,s*.81f)
            }
            GlassGlyph.Solar -> {
                drawCircle(tint.copy(alpha=.08f), s*.22f, Offset(s*.50f,s*.50f))
                drawCircle(tint, s*.22f, Offset(s*.50f,s*.50f), style=androidx.compose.ui.graphics.drawscope.Stroke(width=w))
                line(s*.50f,s*.06f,s*.50f,s*.20f); line(s*.50f,s*.80f,s*.50f,s*.94f)
                line(s*.06f,s*.50f,s*.20f,s*.50f); line(s*.80f,s*.50f,s*.94f,s*.50f)
                line(s*.18f,s*.18f,s*.28f,s*.28f); line(s*.72f,s*.72f,s*.82f,s*.82f)
                line(s*.82f,s*.18f,s*.72f,s*.28f); line(s*.28f,s*.72f,s*.18f,s*.82f)
            }
            GlassGlyph.Cascade -> {
                line(s*.20f,s*.30f,s*.80f,s*.30f); line(s*.30f,s*.50f,s*.70f,s*.50f); line(s*.40f,s*.70f,s*.60f,s*.70f)
            }
            GlassGlyph.Warehouse -> {
                line(s*.18f,s*.30f,s*.50f,s*.12f); line(s*.50f,s*.12f,s*.82f,s*.30f)
                drawRoundRect(tint.copy(alpha=.08f), Offset(s*.23f,s*.30f), Size(s*.54f,s*.55f), cornerRadius=CornerRadius(s*.04f))
                line(s*.50f,s*.58f,s*.50f,s*.85f)
            }
        }
    }
}

@Composable
private fun GlassOutputGlyph(kind: String, size: Dp, tint: Color, frame: Int = 0, direction: Int = 0, modifier: Modifier = Modifier) {
    Canvas(modifier.size(size)) {
        val s=size.toPx(); val w=s*.075f
        fun line(x1:Float,y1:Float,x2:Float,y2:Float)=drawLine(tint,Offset(x1,y1),Offset(x2,y2),w,StrokeCap.Round)
        when(kind){
            "pump" -> rotate((frame % 8) * 45f, Offset(s/2f,s/2f)) {
                for(i in 0..2) rotate(i*120f, Offset(s/2f,s/2f)) {
                    line(s*.50f,s*.50f,s*.78f,s*.30f)
                    line(s*.78f,s*.30f,s*.70f,s*.48f)
                }
            }
            "mixer" -> {
                line(s*.30f,s*.70f,s*.70f,s*.30f)
                if(direction == 1) { line(s*.62f,s*.30f,s*.70f,s*.30f); line(s*.70f,s*.30f,s*.70f,s*.38f) }
                else { line(s*.30f,s*.70f,s*.38f,s*.70f); line(s*.30f,s*.70f,s*.30f,s*.62f) }
            }
            else -> {
                line(s*.22f,s*.30f,s*.78f,s*.30f)
                line(s*.28f,s*.50f,s*.72f,s*.50f)
                line(s*.34f,s*.70f,s*.66f,s*.70f)
            }
        }
    }
}

@Composable
private fun SimpleHomeGlyph(kind: String, size: Dp, tint: Color, modifier: Modifier = Modifier) {
    Canvas(modifier.size(size)) {
        val s=size.toPx(); val w=s*.09f
        fun line(x1:Float,y1:Float,x2:Float,y2:Float)=drawLine(tint,Offset(x1,y1),Offset(x2,y2),w,StrokeCap.Round)
        when(kind){
            "home"->{line(s*.18f,s*.48f,s*.50f,s*.20f);line(s*.50f,s*.20f,s*.82f,s*.48f);line(s*.27f,s*.43f,s*.27f,s*.78f);line(s*.73f,s*.43f,s*.73f,s*.78f);line(s*.27f,s*.78f,s*.73f,s*.78f)}
            "boiler"->{drawRoundRect(tint.copy(alpha=.08f),Offset(s*.24f,s*.32f),Size(s*.52f,s*.48f),cornerRadius=CornerRadius(s*.05f));line(s*.34f,s*.32f,s*.34f,s*.20f);line(s*.66f,s*.32f,s*.66f,s*.20f);line(s*.40f,s*.20f,s*.60f,s*.20f)}
            "power"->{drawCircle(tint, s*.31f, Offset(s*.50f,s*.55f), style=androidx.compose.ui.graphics.drawscope.Stroke(width=w));line(s*.50f,s*.16f,s*.50f,s*.52f)}
            "menu"->{line(s*.20f,s*.28f,s*.80f,s*.28f);line(s*.20f,s*.50f,s*.80f,s*.50f);line(s*.20f,s*.72f,s*.80f,s*.72f)}
            "alarm"->{val path=androidx.compose.ui.graphics.Path().apply{moveTo(s*.24f,s*.66f);lineTo(s*.28f,s*.60f);lineTo(s*.30f,s*.38f);cubicTo(s*.32f,s*.18f,s*.42f,s*.10f,s*.50f,s*.10f);cubicTo(s*.58f,s*.10f,s*.68f,s*.18f,s*.70f,s*.38f);lineTo(s*.72f,s*.60f);lineTo(s*.76f,s*.66f);close()};drawPath(path,tint,style=androidx.compose.ui.graphics.drawscope.Stroke(width=w));line(s*.18f,s*.66f,s*.82f,s*.66f);drawCircle(tint,s*.05f,Offset(s*.50f,s*.80f))}
            "flame"->{val path=androidx.compose.ui.graphics.Path().apply{moveTo(s*.50f,s*.88f);cubicTo(s*.18f,s*.68f,s*.28f,s*.43f,s*.53f,s*.14f);cubicTo(s*.55f,s*.36f,s*.79f,s*.47f,s*.70f,s*.70f);cubicTo(s*.66f,s*.81f,s*.57f,s*.88f,s*.50f,s*.88f);close()};drawPath(path,tint)}
        }
    }
}

@Composable
fun GlassHomeHeader(ui: Ui, connected: Boolean) {
    val t = LocalTeklaGlassTheme.current
    Row(
        Modifier.fillMaxWidth().statusBarsPadding().height(54.dp).padding(horizontal = 8.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(Modifier.width(42.dp))
        Row(
            Modifier.weight(1f),
            horizontalArrangement = Arrangement.Center,
            verticalAlignment = Alignment.CenterVertically
        ) {
            SimpleHomeGlyph("flame", 34.dp, t.accent)
            Spacer(Modifier.width(9.dp))
            Column(horizontalAlignment = Alignment.Start) {
                Text("TeklaPellet", color = t.text, fontSize = 25.sp, fontWeight = FontWeight.SemiBold)
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Box(Modifier.size(10.dp).clip(CircleShape).background(if (connected) t.activeGreen else t.alarm))
                    Text(if (connected) "Połączono" else "Brak połączenia", color = t.textSecondary, fontSize = 12.sp)
                }
            }
        }
        Box(
            Modifier.width(42.dp).height(54.dp).clickable { ui.go("alarms") },
            contentAlignment = Alignment.Center
        ) {
            SimpleHomeGlyph("alarm", 30.dp, t.textSecondary)
            if (ui.alarmActive) {
                Box(
                    Modifier.align(Alignment.TopEnd).size(12.dp)
                        .clip(CircleShape).background(t.alarm)
                        .border(1.dp, t.background, CircleShape)
                )
            }
        }
    }
}

@Composable
fun GlassHome(ui: Ui, connected: Boolean) {
    val t = LocalTeklaGlassTheme.current
    val modules = glassModules(ui)
    val pages = modules.chunked(6).ifEmpty { listOf(emptyList()) }
    val pager = rememberPagerState(pageCount = { pages.size })
    val hasMultiplePages = pages.size > 1

    // Keep the established dashboard geometry: the content stays in its own
    // vertical field and the navigation bar is anchored to the bottom. The
    // background/Haze source is owned by App.kt and is intentionally not part
    // of this layout.
    Box(Modifier.fillMaxSize()) {
        Column(
            Modifier
                .fillMaxSize()
                .padding(bottom = 150.dp)
        ) {
            GlassBoilerCard(
                ui = ui,
                modifier = Modifier.fillMaxWidth().weight(0.34f)
            )

            Spacer(Modifier.height(8.dp))

            if (hasMultiplePages) {
                HorizontalPager(
                    state = pager,
                    modifier = Modifier.fillMaxWidth().weight(0.53f),
                    pageSpacing = 8.dp
                ) { page ->
                    GlassHomeModuleGrid(pages[page], ui)
                }

                Spacer(Modifier.weight(0.02f))

                Row(
                    Modifier.fillMaxWidth().height(28.dp),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    repeat(pages.size) { i ->
                        Box(
                            Modifier
                                .padding(horizontal = 3.dp)
                                .size(if (i == pager.currentPage) 8.dp else 7.dp)
                                .clip(CircleShape)
                                .background(if (i == pager.currentPage) t.accent else t.idleLed)
                        )
                    }
                }
            } else {
                GlassHomeModuleGrid(
                    pages.first(),
                    ui,
                    Modifier.weight(0.53f)
                )
            }
        }

        Box(
            Modifier
                .align(Alignment.BottomCenter)
                .fillMaxWidth()
        ) {
            GlassBottomBar(ui, "home")
        }
    }
}


@Composable
private fun GlassHomeModuleGrid(
    modules: List<GlassModule>,
    ui: Ui,
    modifier: Modifier = Modifier
) {
    val rows = modules.chunked(2)
    Column(
        modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        for (row in rows) {
            Row(
                Modifier.fillMaxWidth().weight(1f),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                val left = row.getOrNull(0)
                val right = row.getOrNull(1)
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


@Composable
private fun GlassBoilerCard(ui: Ui, modifier: Modifier = Modifier) {
    val t = LocalTeklaGlassTheme.current
    val temp = ui.n("0x2001")
    val set = ui.n("0x2004")
    val state = ui.n("0x2007")?.toInt() ?: 0
    val running = state in 1..8
    val power = ui.n("0x4005") ?: 0.0
    val burn = ui.n("0x3710") ?: 0.0
    val image = ui.m.boilerImages[ui.n("0x370A")?.toInt() ?: 2] ?: 12

    GlassSurface(modifier.clickable { ui.go("kociol") }) {
        Column(Modifier.fillMaxSize()) {
            Row(
                Modifier.fillMaxWidth().weight(1f).padding(horizontal = 10.dp, vertical = 7.dp).offset(y = 10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(Modifier.width(150.dp).fillMaxHeight(), contentAlignment = Alignment.Center) {
                    Ic(image, 136.dp)
                }
                Column(Modifier.weight(1f).fillMaxHeight(), verticalArrangement = Arrangement.Center) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("Kocioł", color = t.text, fontSize = 25.sp, fontWeight = FontWeight.SemiBold)
                        Spacer(Modifier.weight(1f))
                        Text("›", color = t.text, fontSize = 42.sp, fontWeight = FontWeight.Light)
                    }
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                        Box(Modifier.size(11.dp).clip(CircleShape).background(if (running) t.activeGreen else t.idleLed))
                        Text(if (running) "Praca" else "Postój", color = if (running) t.activeGreen else t.textSecondary, fontSize = 18.sp, fontWeight = FontWeight.Medium)
                    }
                    Row(verticalAlignment = Alignment.Bottom) {
                        Text(f1(temp), color = t.text, fontSize = 48.sp, fontWeight = FontWeight.Light)
                        Text("°C", color = t.textSecondary, fontSize = 17.sp, modifier = Modifier.padding(bottom = 7.dp, start = 2.dp))
                    }
                    Text("→ ${f1(set, 1)} °C", color = t.accent, fontSize = 18.sp, fontWeight = FontWeight.Medium)
                }
                Column(Modifier.width(88.dp).fillMaxHeight(), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                    SimpleHomeGlyph("flame", 34.dp, t.accent)
                    Text("${f1(power, 0)} %", color = t.text, fontSize = 19.sp)
                    Text("${f1(burn, 1)} kg/h", color = t.textSecondary, fontSize = 14.sp)
                }
            }

            val cells = ui.m.screens["kociol"]?.bar ?: emptyList()
            if (cells.isNotEmpty()) {
                Row(
                    Modifier.fillMaxWidth().height(46.dp).padding(horizontal = 8.dp),
                    horizontalArrangement = Arrangement.SpaceEvenly,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    val frame = LocalFrame.current
                    for (cell in cells) {
                        val raw = ui.n(cell.p)?.toInt() ?: 0
                        val on = raw != 0
                        val activeTint = when (cell.k) {
                            "pump" -> t.activeGreen
                            "mixer" -> t.accent
                            else -> t.accent
                        }
                        val led = if (on) activeTint.copy(alpha = .92f) else Color.White.copy(alpha = .18f)
                        Column(
                            Modifier.weight(1f).fillMaxHeight(),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.Center
                        ) {
                            // OFF = test "zaparowane lustro": neutralny, miękki ślad ikony,
                            // bez koloru i bez kropki. ON zachowuje prawdziwy akcent funkcji.
                            if (on) {
                                GlassOutputGlyph(cell.k, 29.dp, led, frame, raw)
                            } else {
                                // OFF = ślad na zaparowanym lustrze:
                                // szeroki, miękki odcisk + lekko przesunięty ślad palca.
                                // Całość jest neutralna — bez koloru i bez neonowego LED-a.
                                Box(Modifier.size(29.dp), contentAlignment = Alignment.Center) {
                                    GlassOutputGlyph(
                                        cell.k, 29.dp,
                                        Color.White.copy(alpha = .055f),
                                        frame, raw,
                                        Modifier.offset(1.dp, 1.dp).blur(4.5.dp)
                                    )
                                    GlassOutputGlyph(
                                        cell.k, 29.dp,
                                        Color.White.copy(alpha = .105f),
                                        frame, raw,
                                        Modifier.offset((-0.5).dp, 0.5.dp).blur(1.6.dp)
                                    )
                                    GlassOutputGlyph(
                                        cell.k, 29.dp,
                                        Color.White.copy(alpha = .17f),
                                        frame, raw,
                                        Modifier.offset(0.5.dp, 0.dp)
                                    )
                                }
                            }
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
            val iconTint = when (m.id) {
                "co1", "co2", "co3", "co4" -> t.accent.copy(alpha = .82f)
                "cwu" -> Color(0xFF63B8E8).copy(alpha = .82f)
                "fuel" -> Color(0xFFD8A15C).copy(alpha = .82f)
                "bufor" -> Color(0xFF70AFCB).copy(alpha = .82f)
                "solary" -> Color(0xFFE0A64E).copy(alpha = .82f)
                else -> t.textSecondary
            }
            if (m.id == "fuel") {
                val fuel = Ctl.source?.values?.value?.get("0x3601") ?: 0.0
                val cap = Ctl.source?.values?.value?.get("0x3600") ?: 0.0
                val res = Ctl.source?.values?.value?.get("0x3603") ?: 0.0
                val level = if (cap > 0.0) (fuel / cap).toFloat().coerceIn(0f, 1f) else 0f
                val empty = res > 0.0 && fuel <= res
                HopperIcon(level, empty, 38.dp, 44.dp)
            } else GlassGlyphIcon(m.glyph, 38.dp, iconTint)
        },
        body = {
            Text(m.title, color = t.text, fontSize = 16.sp, fontWeight = FontWeight.Medium, maxLines = 1)
            m.valuePid?.let { pid ->
                val value = Ctl.source?.values?.value?.get(pid)
                val unit = if (m.id == "fuel") " kg" else " °C"
                Text("${f1(value)}$unit", color = t.text, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
            }
            m.secondPid?.let { pid ->
                val value = Ctl.source?.values?.value?.get(pid)
                val secondary = when (m.id) {
                    "fuel" -> "≈ ${f1(value)} kg"
                    "bufor" -> "${f1(value)} °C"
                    "solary" -> "${f1((value ?: 0.0) / 1000.0)} kW"
                    else -> "${m.secondLabel ?: ""} ${f1(value)}"
                }
                Text(secondary, color = t.textSecondary, fontSize = 12.sp)
            }
            m.setPid?.let { pid ->
                Text("→ ${f1(Ctl.source?.values?.value?.get(pid), 1)} °C", color = t.accent, fontSize = 13.sp, fontWeight = FontWeight.Medium)
            }
        },
        trailing = {
            Box(
                Modifier.size(28.dp)
                    .clip(CircleShape)
                    .background(
                        if (m.active) m.accent.copy(alpha = .07f) else Color.Transparent
                    )
                    .border(
                        1.dp,
                        if (m.active) m.accent.copy(alpha = .42f) else t.border.copy(alpha = .72f),
                        CircleShape
                    ),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    "›",
                    color = if (m.active) m.accent.copy(alpha = .88f) else t.textSecondary,
                    fontSize = 19.sp,
                    fontWeight = FontWeight.Light
                )
            }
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
    val t = LocalTeklaGlassTheme.current
    GlassSurface(
        modifier = modifier.clickable(onClick = click),
        active = active,
        activeColor = activeColor
    ) {
        Box(Modifier.fillMaxSize()) {
            Row(
                Modifier
                    .fillMaxSize()
                    .padding(horizontal = 1.dp, vertical = 2.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(
                    Modifier
                        .width(55.dp)
                        .fillMaxHeight()
                        .background(
                            Brush.radialGradient(
                                colors = listOf(
                                    if (active) activeColor.copy(alpha = .050f) else Color.White.copy(alpha = .020f),
                                    Color.Transparent
                                ),
                                radius = 42f
                            )
                        ),
                    contentAlignment = Alignment.Center
                ) {
                    // Ikona pozostaje czysta; „pazur” daje światło materiału, nie neonowa obwódka.
                    icon()
                }

                Spacer(Modifier.width(8.dp))

                Column(
                    Modifier
                        .weight(1f)
                        .padding(vertical = 1.dp),
                    verticalArrangement = Arrangement.Center,
                    content = body
                )

                if (trailing != null) {
                    Box(
                        Modifier
                            .padding(start = 5.dp, end = 1.dp)
                            .width(30.dp),
                        contentAlignment = Alignment.Center
                    ) { trailing() }
                }
            }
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
    val hazeState = LocalHazeState.current
    val shape = RoundedCornerShape(22.dp)
    val glassStyle = remember {
        HazeStyle(
            backgroundColor = Color.Transparent,
            tints = listOf(
                // Darker glass: keep the colored background as atmosphere, not as the card color.
                HazeTint(Color(0xFF111923).copy(alpha = .042f)),
                HazeTint(Color.White.copy(alpha = .010f))
            ),
            blurRadius = 30.dp,
            noiseFactor = .018f
        )
    }

    Box(
        modifier
            // A restrained outer shadow gives the tile the slight physical separation
            // visible in the reference: it should feel convex, never like a flat panel.
            .shadow(7.dp, shape, clip = false, ambientColor = Color.Black.copy(alpha = .42f), spotColor = Color.Black.copy(alpha = .52f))
            .clip(shape)
            .hazeEffect(
                state = hazeState,
                style = glassStyle
            )
    ) {
        // Frosted-glass material layer. The backdrop is still supplied by Haze;
        // this layer only gives the surface depth and a very soft glass body.
        Box(
            Modifier
                .matchParentSize()
                .background(
                    Brush.verticalGradient(
                        listOf(
                            Color.White.copy(alpha = .030f),
                            Color.White.copy(alpha = .010f),
                            Color(0xFF071018).copy(alpha = .028f)
                        )
                    )
                )
                .drawBehind {
                    // Frosted "depth": one soft reflection plane and one soft
                    // lower shadow. It must read as glass, not as a painted grey card.
                    drawCircle(
                        Color.White.copy(alpha = .022f),
                        radius = size.minDimension * .86f,
                        center = Offset(size.width * .10f, size.height * .02f)
                    )
                    drawRoundRect(
                        brush = Brush.linearGradient(
                            colors = listOf(
                                Color.White.copy(alpha = .014f),
                                Color.Transparent,
                                Color(0xFF071018).copy(alpha = .018f)
                            ),
                            start = Offset(0f, 0f),
                            end = Offset(size.width, size.height)
                        ),
                        topLeft = Offset(size.width * .02f, size.height * .02f),
                        size = Size(size.width * .96f, size.height * .96f),
                        cornerRadius = CornerRadius(21.dp.toPx())
                    )
                    if (active) {
                        // "Frosted mirror" active state: the light lives UNDER the glass.
                        // It is local to the tile, asymmetric and mostly visible at the side;
                        // there is deliberately no glowing border.
                        drawRect(
                            brush = Brush.horizontalGradient(
                                colors = listOf(
                                    Color.Transparent,
                                    activeColor.copy(alpha = .004f),
                                    activeColor.copy(alpha = .020f),
                                    activeColor.copy(alpha = .006f),
                                    Color.Transparent
                                ),
                                startX = -size.width * .12f,
                                endX = size.width * 1.05f
                            ),
                            topLeft = Offset(size.width * .48f, size.height * .08f),
                            size = Size(size.width * .44f, size.height * .84f)
                        )
                        drawRect(
                            brush = Brush.radialGradient(
                                colors = listOf(
                                    activeColor.copy(alpha = .022f),
                                    activeColor.copy(alpha = .008f),
                                    Color.Transparent
                                ),
                                center = Offset(size.width * .82f, size.height * .58f),
                                radius = size.maxDimension * .46f
                            )
                        )
                        drawRoundRect(
                            brush = Brush.verticalGradient(
                                colors = listOf(
                                    Color.Transparent,
                                    activeColor.copy(alpha = .010f),
                                    Color.Transparent
                                )
                            ),
                            topLeft = Offset(size.width * .06f, size.height * .84f),
                            size = Size(size.width * .88f, size.height * .08f),
                            cornerRadius = CornerRadius(size.height * .04f)
                        )
                    }
                    // Convex glass: hairline highlight above, soft dark roll-off below.
                    drawRoundRect(
                        brush = Brush.verticalGradient(
                            colors = listOf(
                                Color.White.copy(alpha = .055f),
                                Color.Transparent,
                                Color.Black.copy(alpha = .030f)
                            )
                        ),
                        topLeft = Offset(1.dp.toPx(), 1.dp.toPx()),
                        size = Size(size.width - 2.dp.toPx(), size.height - 2.dp.toPx()),
                        cornerRadius = CornerRadius(21.dp.toPx())
                    )
                    drawRoundRect(
                        color = t.border.copy(alpha = .30f),
                        style = androidx.compose.ui.graphics.drawscope.Stroke(width = 1.dp.toPx()),
                        cornerRadius = CornerRadius(22.dp.toPx())
                    )
                }
        )

        Box(
            Modifier
                .fillMaxSize()
                .padding(horizontal = 10.dp, vertical = 4.dp)
        ) {
            Column(content = content)
        }
    }
}

private fun glassModules(ui: Ui): List<GlassModule> {
    val v = ui.v
    val demo = ui.src.isDemo
    // Demo configuration is the authoritative module visibility source; live values remain the value source.
    fun cfg(pid: String): Double? = if (demo) ui.m.demoConfig[pid] else v[pid]
    val out = mutableListOf<GlassModule>()
    val co = (cfg("0x2105") ?: 0.0).toInt()
    val coSpecs = listOf(
        Triple("co1", "CO1", arrayOf("0x4001", "0x22F5", "0x2064")),
        Triple("co2", "CO2", arrayOf("0x4002", "0x22F6", "0x2065")),
        Triple("co3", "CO3", arrayOf("0x4003", "0x22F7", "0x2066")),
        Triple("co4", "CO4", arrayOf("0x4004", "0x22F8", "0x2067"))
    )
    for (i in 0 until co.coerceIn(0, 4)) {
        val spec = coSpecs[i]
        out += GlassModule(
            spec.first,
            if (i == 0 && co == 1) "CO" else spec.second,
            GlassGlyph.Heating,
            spec.third[0],
            spec.third[1],
            active = (v[spec.third[2]] ?: 0.0) > 0,
            accent = Color(0xFF72D94C)
        )
    }
    if ((cfg("0x2106") ?: 0.0) != 0.0) out += GlassModule("cwu", "CWU", GlassGlyph.Water, "0x2110", "0x201A", active = (v["0x2014"] ?: 0.0) > 0, accent = Color(0xFF5AB4FF))
    out += GlassModule("fuel", "Paliwo", GlassGlyph.Fuel, "0x3601", null, secondPid = "0x3600", secondLabel = "pojemność", accent = Color(0xFFFFA52E))
    if (demo || (cfg("0x2107") ?: 0.0) != 0.0) out += GlassModule("bufor", "Bufor", GlassGlyph.Buffer, "0x2112", null, secondPid = "0x2113", secondLabel = "dół", accent = Color(0xFF5AB4FF))
    if (demo || (cfg("0x2108") ?: 0.0) != 0.0) out += GlassModule("solary", "Solary", GlassGlyph.Solar, "0x2109", null, secondPid = "0x2101", secondLabel = "moc", accent = Color(0xFFFFB52E))
    if ((cfg("0x350C") ?: 0.0) != 0.0) out += GlassModule("kaskada", "Kaskada", GlassGlyph.Cascade, null, null, accent = Color(0xFFB48CFF))
    if ((cfg("0x3525") ?: 0.0) != 0.0) out += GlassModule("magazyn", "Magazyn paliwa", GlassGlyph.Warehouse, null, null, accent = Color(0xFFFFA52E))
    return out
}

@Composable
fun GlassBottomBar(ui: Ui, screen: String) {
    val t = LocalTeklaGlassTheme.current
    val scope = rememberCoroutineScope()
    val v = ui.v
    val co = (v["0x2105"] ?: 0.0).toInt()
    val tabs = buildList {
        add(Triple("home", "Pulpit", 0))
        add(Triple("kociol", "Kocioł", 1))
        if (co >= 1) add(Triple("co1", "CO", 2))
        if ((v["0x2106"] ?: 0.0) != 0.0) add(Triple("cwu", "CWU", 3))
        add(Triple("power", "Power", 4))
        add(Triple("more", "Menu", 5))
    }.take(6)
    GlassSurface(Modifier.navigationBarsPadding().fillMaxWidth().height(74.dp)) {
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
                    when (icon) {
                        0 -> SimpleHomeGlyph("home", 25.dp, if (selected) t.accent else t.textSecondary)
                        1 -> SimpleHomeGlyph("boiler", 25.dp, if (selected) t.accent else t.textSecondary)
                        2 -> GlassGlyphIcon(GlassGlyph.Heating, 25.dp, if (selected) t.accent else t.textSecondary)
                        3 -> GlassGlyphIcon(GlassGlyph.Water, 25.dp, if (selected) t.accent else t.textSecondary)
                        4 -> SimpleHomeGlyph("power", 25.dp, if ((v["0x2005"] ?: 0.0) > 0) t.activeGreen else if (selected) t.accent else t.textSecondary)
                        5 -> SimpleHomeGlyph("menu", 25.dp, if (selected) t.accent else t.textSecondary)
                    }
                    Text(title, color = if (selected) t.accent else t.textSecondary, fontSize = 10.sp, maxLines = 1)
                }
            }
        }
    }
}
