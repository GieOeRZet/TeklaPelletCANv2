package pl.tekla.pellet

import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.background
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.drawscope.drawIntoCanvas
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.graphics.nativeCanvas
import dev.chrisbanes.haze.HazeStyle
import dev.chrisbanes.haze.hazeEffect
import androidx.compose.ui.unit.dp

/** Szklana powierzchnia 1:1 wg motywu "Frosted Glass" (HA, themes/Frosted Glass/Frosted Glass.yaml, tryb ciemny i jasny) + stan "on" z szablonu button-card dom_room (dashboard dom-test).
 *  Warstwa motywu (kazda karta): tlo przezroczyste, backdrop-filter blur(10px), brzeg 0.5px rgba(234,235,238,.22) [jasny: rgba(255,255,255,.30)], promien 18px,
 *  odbicia: 3px 3px .5px -3.5px biel .30 inset (luk w lewym-gornym rogu), -2px -2px .5px -2px biel .20 [jasny .30] inset (luk w prawym-dolnym), 0 0 8px 1px biel .06 [jasny .10] inset,
 *  cien glebi: 0 14px 38px czarny .34 + 0 2px 10px czarny .24 [jasny: rgba(21,25,45,.12) i .08, 10/32 i 2/8].
 *  Stan "on" (strong): linear-gradient(180deg, biel .16 -> .05), blur(18px), box-shadow: inset 0 1px 0 biel .35, inset 0 0 0 1px biel .16, 0 6px 20px czarny .25 (zastepuje cien glebi).
 *  Rozmycie tla (backdrop) wlacza podanie hazeState (Pulpit); saturate(1.25/1.5) nie jest odwzorowane (Haze go nie ma). */
fun Modifier.glassFace(shape: Shape, strong: Boolean = false, radius: androidx.compose.ui.unit.Dp = 18.dp, depth: Boolean = false, hazeState: dev.chrisbanes.haze.HazeState? = null): Modifier = this
    .drawBehind {   // cien zewnetrzny (tylko poza kafelkiem, bez przeswitywania przez przezroczysta tafle)
        if (depth) {
            val rp = radius.toPx()
            if (strong) outerShadow(rp, 6.dp.toPx(), 20.dp.toPx(), Color.Black.copy(alpha = .25f))
            else if (Pal.dark) { outerShadow(rp, 14.dp.toPx(), 38.dp.toPx(), Color.Black.copy(alpha = .34f)); outerShadow(rp, 2.dp.toPx(), 10.dp.toPx(), Color.Black.copy(alpha = .24f)) }
            else { outerShadow(rp, 10.dp.toPx(), 32.dp.toPx(), Color(0xFF15192D).copy(alpha = .12f)); outerShadow(rp, 2.dp.toPx(), 8.dp.toPx(), Color(0xFF15192D).copy(alpha = .08f)) }
        }
    }
    .clip(shape)
    .then(if (hazeState != null) Modifier.hazeEffect(state = hazeState, style = HazeStyle(backgroundColor = Color.Transparent, tints = emptyList(), blurRadius = if (strong) 18.dp else 10.dp, noiseFactor = 0f)) else Modifier)
    .then(if (strong) Modifier.background(Brush.verticalGradient(listOf(Color.White.copy(alpha = .16f), Color.White.copy(alpha = .05f)))) else Modifier)
    .drawBehind {
        val dk = Pal.dark
        val rp = radius.toPx(); val w = size.width; val h = size.height
        val st = { wd: Float -> androidx.compose.ui.graphics.drawscope.Stroke(width = wd) }
        // wewnetrzna poswiata 0 0 8px 1px (trzy warstwy ~ miekki zanik do srodka)
        val glowA = (if (dk) .06f else .10f) / 3f
        for (wd in listOf(2.5f, 5.5f, 8f)) drawRoundRect(Color.White.copy(alpha = glowA), cornerRadius = androidx.compose.ui.geometry.CornerRadius(rp), style = st(wd.dp.toPx()))
        // luki odbic w rogach: lewy-gorny (.30) i prawy-dolny (.20 / jasny .30)
        val sw = 1.3.dp.toPx(); val d = 2 * rp - sw
        drawArc(Color.White.copy(alpha = .30f), 180f, 90f, false, Offset(sw / 2, sw / 2), androidx.compose.ui.geometry.Size(d, d), style = st(sw))
        drawArc(Color.White.copy(alpha = if (dk) .20f else .30f), 0f, 90f, false, Offset(w - 2 * rp + sw / 2, h - 2 * rp + sw / 2), androidx.compose.ui.geometry.Size(d, d), style = st(sw))
        if (strong) {
            // inset 0 0 0 1px biel .16 oraz inset 0 1px 0 biel .35 (jasna gorna krawedz)
            drawRoundRect(Color.White.copy(alpha = .16f), topLeft = Offset(.5.dp.toPx(), .5.dp.toPx()), size = androidx.compose.ui.geometry.Size(w - 1.dp.toPx(), h - 1.dp.toPx()), cornerRadius = androidx.compose.ui.geometry.CornerRadius(rp - .5.dp.toPx()), style = st(1.dp.toPx()))
            drawRoundRect(Brush.verticalGradient(0f to Color.White.copy(alpha = .35f), (3.dp.toPx() / h).coerceAtMost(.5f) to Color.Transparent, 1f to Color.Transparent), topLeft = Offset(.5.dp.toPx(), .5.dp.toPx()), size = androidx.compose.ui.geometry.Size(w - 1.dp.toPx(), h - 1.dp.toPx()), cornerRadius = androidx.compose.ui.geometry.CornerRadius(rp - .5.dp.toPx()), style = st(1.dp.toPx()))
        }
    }
    .border(.5.dp, if (Pal.dark) Color(0xFFEAEBEE).copy(alpha = .22f) else Color.White.copy(alpha = .30f), shape)

/** Cien zewnetrzny jak CSS box-shadow (rozmycie gaussowskie, przesuniecie w dol), wycieta wewnetrzna czesc kafelka. */
private fun androidx.compose.ui.graphics.drawscope.DrawScope.outerShadow(radiusPx: Float, dy: Float, blurPx: Float, color: Color) {
    val path = androidx.compose.ui.graphics.Path().apply { addRoundRect(androidx.compose.ui.geometry.RoundRect(0f, 0f, size.width, size.height, radiusPx, radiusPx)) }
    clipPath(path, androidx.compose.ui.graphics.ClipOp.Difference) {
        drawIntoCanvas { c ->
            val p = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply { this.color = color.toArgb(); maskFilter = android.graphics.BlurMaskFilter(blurPx / 2f, android.graphics.BlurMaskFilter.Blur.NORMAL) }
            c.nativeCanvas.drawRoundRect(0f, dy, size.width, size.height + dy, radiusPx, radiusPx, p)
        }
    }
}

/** Przycisk nieaktywny/drugorzedny w stylu szkla (zamiast OutlinedButton). */
@Composable
fun GlassButton(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, content: @Composable RowScope.() -> Unit) {
    val shape = RoundedCornerShape(16.dp)   // HA: mush-chip-border-radius 16px
    Row(
        modifier.defaultMinSize(minHeight = 40.dp).alpha(if (enabled) 1f else .45f).glassFace(shape, radius = 16.dp).clickable(enabled = enabled, onClick = onClick).padding(horizontal = 18.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = androidx.compose.foundation.layout.Arrangement.Center, content = content
    )
}
