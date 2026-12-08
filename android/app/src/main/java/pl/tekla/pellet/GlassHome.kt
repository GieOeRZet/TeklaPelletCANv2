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
import androidx.compose.ui.text.withStyle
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
private fun ErgieLogo(modifier: Modifier = Modifier) {
    // Logo marki (res/drawable-nodpi/ergie_logo.png): przezroczyste tło, ciemne tony rozjaśnione pod ciemne tło aplikacji.
    androidx.compose.foundation.Image(
        painter = androidx.compose.ui.res.painterResource(R.drawable.ergie_logo),
        contentDescription = "ERGIE",
        modifier = modifier,
        contentScale = androidx.compose.ui.layout.ContentScale.Fit
    )
}

@Composable
fun GlassHomeHeader(ui: Ui, connected: Boolean) {
    val t = LocalTeklaGlassTheme.current
    // Jeden rzad (44 dp, jak naglowek ekranow podrzednych): logo z lewej, z prawej stan polaczenia (kropka + napis) i ikona powiadomien
    Row(
        Modifier.fillMaxWidth().statusBarsPadding().height(44.dp).padding(start = 14.dp, end = 8.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(Modifier.weight(1f), contentAlignment = Alignment.CenterStart) { ErgieLogo(Modifier.height(28.dp).aspectRatio(600f / 118f)) }
        // Wskazniki Pulpitu wg RE (home_indicators.json, uzupelnienia_edytory_progi.json; MEASURED + STRONG), stylem aplikacji (bitmapy panelu 156/153-155 jako male ikony):
        // "reset wymagany" bm156 gdy 0x3728 != 0; WiFi kotla wg 0x373D (0 ukryta, 1 laczenie, 2 gotowa) i sygnalu 0x373C (<33 -> bm155, 33..65 -> bm154, >=66 -> bm153).
        // Wiersz czujnika radiowego (0x3505 == 2, 0x3725/0x3724/0x3726) nie ma w aplikacji odpowiednika na Pulpicie (brak elementu "temperatura zewn."), nie dodawany.
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (!ui.gone("0x3728") && (ui.n("0x3728") ?: 0.0) != 0.0) Ic(156, 20.dp)
            val wifiState = if (ui.gone("0x373D")) 0 else (ui.n("0x373D") ?: 0.0).toInt()
            if (wifiState != 0) Ic(wifiIconRe(wifiState, (ui.n("0x373C") ?: 0.0).toInt()), 22.dp, Modifier.alpha(if (wifiState == 1) .55f else 1f))
            Box(Modifier.size(9.dp).clip(CircleShape).background(if (connected) t.activeGreen else t.alarm))
            Text(if (connected) "Połączono" else "Brak połączenia", color = t.textSecondary, fontSize = 12.sp, maxLines = 1, softWrap = false)
        }
        Box(Modifier.size(42.dp).clickable { ui.go("alarms") }, contentAlignment = Alignment.Center) {
            SimpleHomeGlyph("alarm", 28.dp, t.textSecondary)
            if (ui.alarmActive) {
                Box(Modifier.align(Alignment.TopEnd).size(12.dp).clip(CircleShape).background(t.alarm).border(1.dp, t.background, CircleShape))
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
                modifier = Modifier.fillMaxWidth().weight(0.30f)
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

                // Reserve exactly the same 28.dp slot as before so the module
                // geometry does not move. The visible page indicator is placed
                // independently, immediately above the lowered bottom bar.
                Spacer(Modifier.fillMaxWidth().height(28.dp))
            } else {
                GlassHomeModuleGrid(
                    pages.first(),
                    ui,
                    Modifier.weight(0.53f)
                )
            }
        }

        if (hasMultiplePages) {
            Row(
                Modifier
                    .align(Alignment.BottomCenter)
                    .fillMaxWidth()
                    .navigationBarsPadding()
                    .padding(bottom = 66.dp)
                    .height(20.dp),
                horizontalArrangement = Arrangement.Center,
                verticalAlignment = Alignment.CenterVertically
            ) {
                repeat(pages.size) { i ->
                    Box(
                        Modifier
                            .padding(horizontal = 3.dp)
                            .size(if (i == pager.settledPage) 8.dp else 6.dp)
                            .clip(CircleShape)
                            .background(if (i == pager.settledPage) t.accent else t.idleLed)
                    )
                }
            }
        }

        Box(
            Modifier
                .align(Alignment.BottomCenter)
                .fillMaxWidth()
        ) {
            // Lower the app navigation so its bottom breathing room matches
            // the 8.dp rhythm used between tiles.
            GlassBottomBar(ui, "home", Modifier.offset(y = 40.dp))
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
    BoxWithConstraints(modifier.fillMaxWidth()) {
    // wysokosc wiersza jak przy pelnej stronie (3 wiersze), a nie rozciagana na cale wolne miejsce, gdy kafli jest mniej
    val gap = 8.dp; val nRows = rows.size.coerceAtLeast(1)
    val rowH = ((maxHeight - gap * (nRows - 1)) / nRows).coerceAtMost(112.dp)
    Column(
        Modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(gap)
    ) {
        for (row in rows) {
            Row(
                Modifier.fillMaxWidth().height(rowH),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                val left = row.getOrNull(0)
                val right = row.getOrNull(1)
                if (left != null) {
                    GlassModuleTile(left, Modifier.weight(1f)) { if (left.id == "fuel") ui.open(Dlg.Fuel) else ui.go(left.id) }
                } else {
                    Spacer(Modifier.weight(1f))
                }
                if (right != null) {
                    GlassModuleTile(right, Modifier.weight(1f)) { if (right.id == "fuel") ui.open(Dlg.Fuel) else ui.go(right.id) }
                } else {
                    Spacer(Modifier.weight(1f))
                }
            }
        }
    }
    }
}


@Composable
private fun GlassBoilerCard(ui: Ui, modifier: Modifier = Modifier) {
    val t = LocalTeklaGlassTheme.current
    val temp = ui.n("0x2001")
    val set = boilerSet(ui.v, "0x2004")
    val state = ui.n("0x2007")?.toInt() ?: 0
    val running = state in 1..8
    val kw = ui.n("0x3706") ?: 0.0   // moc palnika [kW] (panel: moc[kW] = 0x3706); wczesniej blednie 0x4005 w %
    val burn = ui.n("0x3710") ?: 0.0
    val image = ui.m.boilerImages[ui.n("0x370A")?.toInt() ?: 2] ?: 12

    GlassSurface(modifier.clickable { ui.go("kociol") }) {
        Column(Modifier.fillMaxSize()) {
            // uklad jak ekran Home panelu Estyma: kociol po lewej, duza temperatura, pod nia nazwa stanu palnika, w prawym gornym rogu kafelek zadanej z AUTO/MAN; bez nastaw
            val stCol = if (state == 10) Color(0xFFE5534B) else if (running) t.activeGreen else t.textSecondary
            Box(Modifier.fillMaxWidth().weight(1f).padding(horizontal = 10.dp, vertical = 7.dp)) {
                Row(Modifier.fillMaxSize(), verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.width(130.dp).fillMaxHeight(), contentAlignment = Alignment.Center) { Ic(image, 124.dp) }
                    Column(Modifier.weight(1f).fillMaxHeight().padding(top = 18.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                        Row(verticalAlignment = Alignment.Bottom) {
                            Text(f1(temp), color = t.text, fontSize = 60.sp, fontWeight = FontWeight.Light, maxLines = 1, softWrap = false)
                            Text("°C", color = t.textSecondary, fontSize = 18.sp, modifier = Modifier.padding(bottom = 10.dp, start = 2.dp))
                        }
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Box(Modifier.size(10.dp).clip(CircleShape).background(if (state == 10) stCol else if (running) t.activeGreen else t.idleLed))
                            Text(ui.m.statusTables["burner"]?.getOrNull(state)?.takeIf { it.isNotBlank() } ?: "Wyłączony", color = stCol, fontSize = 20.sp, fontWeight = FontWeight.Medium, maxLines = 1, softWrap = false)   // nazwa stanu palnika wg tabeli panelu
                        }
                        Text("${f1(kw, 1)} kW · ${f1(burn, 1)} kg/h", color = t.textSecondary, fontSize = 13.sp, maxLines = 1, softWrap = false, modifier = Modifier.padding(top = 2.dp))   // moc palnika 0x3706, zuzycie 0x3710
                    }
                }
                if (set != null) Box(Modifier.align(Alignment.TopEnd)) { SetBadge(set, ui.n("0x2002")?.toInt()) }
            }

            val cells = (ui.m.screens["palnik"]?.bar ?: emptyList()).filter { IndicatorMemory.visible(ui, it) }   // pod kaflem Kociol: stany PALNIKA (dmuchawa, podajniki, zapalarka, ruszt), nie pompa/mieszacz kotla
            if (cells.isNotEmpty()) {
                Row(
                    Modifier.fillMaxWidth().height(38.dp).padding(horizontal = 8.dp),
                    horizontalArrangement = Arrangement.SpaceEvenly,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    val frame = LocalFrame.current
                    for (cell in cells) {
                        val raw = ui.n(cell.p)?.toInt() ?: 0
                        val on = raw != 0
                        val ind = indicatorIcon(ui.m, cell, raw, frame)
                        Column(
                            Modifier.weight(1f).fillMaxHeight(),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.Center
                        ) {
                            // Oryginalne bitmapy panelu Estyma: aktywny = animacja klatek panelu, nieaktywny = statyczny blady slad (bez animacji)
                            IndicatorImage(ind, on, ind.dp - 6)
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
            // One shared module template: no per-module colours.
            // OFF and ON keep the same neutral glyph; ON is shown by the
            // common orange light trapped under the glass.
            val iconTint = t.textSecondary
            if (m.id == "fuel") {
                val fuel = Ctl.source?.values?.value?.get("0x3601") ?: 0.0
                val cap = Ctl.source?.values?.value?.get("0x3600") ?: 0.0
                val empty = FuelRe.reserve(Ctl.source?.values?.value?.get("0x3602"), fuel, Ctl.source?.values?.value?.get("0x3603"))   // RE: rezerwa = 0x3602 != 0 (FuelRe)
                val level = FuelRe.level(fuel, cap, empty)   // RE: px = floor(29*floor(100*kg/cap)/100)
                HopperIcon(level, empty, 38.dp, 44.dp)
            } else GlassGlyphIcon(m.glyph, 38.dp, iconTint)
        },
        body = {
            Text(m.title, color = t.text, fontSize = 16.sp, fontWeight = FontWeight.Medium, maxLines = 1)
            m.valuePid?.let { pid ->
                val value = Ctl.source?.values?.value?.get(pid)
                val unit = if (m.id == "fuel") " kg" else " °C"
                Text(androidx.compose.ui.text.buildAnnotatedString { append(f1(value)); withStyle(androidx.compose.ui.text.SpanStyle(fontSize = 13.sp, fontWeight = FontWeight.Normal)) { append(unit) } }, color = t.text, fontSize = 20.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, softWrap = false)   // jednostka mniejsza => "13.0 kg" miesci sie w jednej linii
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
                Modifier
                    .size(28.dp)
                    .clip(CircleShape)
                    .border(1.dp, t.border.copy(alpha = .72f), CircleShape),
                contentAlignment = Alignment.Center
            ) {
                Canvas(Modifier.size(12.dp)) {
                    val w = 1.8.dp.toPx()
                    drawLine(
                        color = t.textSecondary,
                        start = Offset(3.dp.toPx(), 2.dp.toPx()),
                        end = Offset(8.dp.toPx(), 6.dp.toPx()),
                        strokeWidth = w,
                        cap = StrokeCap.Round
                    )
                    drawLine(
                        color = t.textSecondary,
                        start = Offset(8.dp.toPx(), 6.dp.toPx()),
                        end = Offset(3.dp.toPx(), 10.dp.toPx()),
                        strokeWidth = w,
                        cap = StrokeCap.Round
                    )
                }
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
                        .fillMaxHeight(),
                    contentAlignment = Alignment.Center
                ) {
                    // Ikona jest czysta. Żadnego prostokątnego podświetlenia za ikoną.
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
    // Styl jak szklane przyciski w calej aplikacji (GlassKit.glassFace): lekka, przezroczysta tafla z cienkim jasnym brzegiem, bez rozmycia i ciezkich efektow.
    // Aktywny modul = ta sama tafla + subtelny niebieski brzeg i delikatna poswiata przy dolnej krawedzi.
    val shape = RoundedCornerShape(18.dp)   // promien jak ha-card-border-radius w motywie HA
    Box(modifier.glassFace(shape, strong = active, radius = 18.dp, depth = true, hazeState = LocalHazeState.current)) {
        Box(Modifier.fillMaxSize().padding(horizontal = 10.dp, vertical = 4.dp)) {
            Column(content = content)
        }
    }
}

private fun glassModules(ui: Ui): List<GlassModule> {
    val v = ui.v
    val demo = ui.src.isDemo
    // Demo configuration is the authoritative module visibility source; live values remain the value source.
    fun cfg(pid: String): Double? = if (demo && !Ctl.injected.containsKey(pid)) ui.m.demoConfig[pid] else v[pid]   // wstrzykniete (CI) wartosci maja pierwszenstwo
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
            coLabel(i + 1, v),
            GlassGlyph.Heating,
            spec.third[0],
            spec.third[1],
            active = (v[spec.third[2]] ?: 0.0) > 0,
            accent = (if (Pal.dark) Color(0xFF8AB4F8) else Color(0xFF1F7AA0))
        )
    }
    if ((cfg("0x2106") ?: 0.0) != 0.0) out += GlassModule("cwu", "CWU", GlassGlyph.Water, "0x2110", "0x201A", active = (v["0x2014"] ?: 0.0) > 0, accent = (if (Pal.dark) Color(0xFF8AB4F8) else Color(0xFF1F7AA0)))
    out += GlassModule("fuel", "Paliwo", GlassGlyph.Fuel, "0x3601", null, secondPid = "0x3600", secondLabel = "pojemność", accent = (if (Pal.dark) Color(0xFF8AB4F8) else Color(0xFF1F7AA0)))
    if ((demo && !Ctl.injected.containsKey("0x2107")) || (cfg("0x2107") ?: 0.0) != 0.0) out += GlassModule("bufor", "Bufor", GlassGlyph.Buffer, "0x2112", null, secondPid = "0x2113", secondLabel = "dół", accent = (if (Pal.dark) Color(0xFF8AB4F8) else Color(0xFF1F7AA0)))
    if ((demo && !Ctl.injected.containsKey("0x2108")) || (cfg("0x2108") ?: 0.0) != 0.0) out += GlassModule("solary", "Solary", GlassGlyph.Solar, "0x2109", null, secondPid = "0x2101", secondLabel = "moc", accent = (if (Pal.dark) Color(0xFF8AB4F8) else Color(0xFF1F7AA0)))
    if ((cfg("0x350C") ?: 0.0) != 0.0) out += GlassModule("kaskada", "Kaskada", GlassGlyph.Cascade, null, null, accent = (if (Pal.dark) Color(0xFF8AB4F8) else Color(0xFF1F7AA0)))
    if ((cfg("0x3525") ?: 0.0) != 0.0) out += GlassModule("magazyn", "Magazyn paliwa", GlassGlyph.Warehouse, null, null, accent = (if (Pal.dark) Color(0xFF8AB4F8) else Color(0xFF1F7AA0)))
    return out
}

@Composable
fun GlassBottomBar(ui: Ui, screen: String, modifier: Modifier = Modifier) {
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
    GlassSurface(modifier.navigationBarsPadding().fillMaxWidth().height(74.dp)) {
        Row(Modifier.fillMaxSize(), horizontalArrangement = Arrangement.SpaceEvenly, verticalAlignment = Alignment.CenterVertically) {
            for ((id, title, icon) in tabs) {
                val selected = screen == id
                Column(
                    Modifier.weight(1f).fillMaxHeight().clickable {
                        if (id == "power") {
                            ui.open(Dlg.Power)   // okno Zasilanie (kociol wl./wyl. z potwierdzeniem + tryby obwodow) zamiast przelaczania kotla jednym stuknieciem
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
                        4 -> SimpleHomeGlyph("power", 25.dp, if ((v["0x2005"] ?: 0.0) > 0) t.activeGreen else t.alarm)
                        5 -> SimpleHomeGlyph("menu", 25.dp, if (selected) t.accent else t.textSecondary)
                    }
                    Text(title, color = if (selected) t.accent else t.textSecondary, fontSize = 10.sp, maxLines = 1)
                }
            }
        }
    }
}
