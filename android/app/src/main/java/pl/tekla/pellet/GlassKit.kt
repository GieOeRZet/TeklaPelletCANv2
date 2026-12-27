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
import androidx.compose.ui.draw.drawWithCache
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
    .drawWithCache {   // cien zewnetrzny (tylko poza kafelkiem, bez przeswitywania przez przezroczysta tafle); sciezki i pedzle liczone raz na rozmiar i motyw
        val rp = radius.toPx()
        val path = androidx.compose.ui.graphics.Path().apply { addRoundRect(androidx.compose.ui.geometry.RoundRect(0f, 0f, size.width, size.height, rp, rp)) }
        val sh = buildList {
            add(outerShadow(0f, 2.dp.toPx(), Color.Black.copy(alpha = if (Pal.dark) .18f else .10f)))   // 0 0 2px 0 czarny (ostatni element ha-card-glass-inset-shadow)
            if (depth) {
                if (strong) add(outerShadow(6.dp.toPx(), 20.dp.toPx(), Color.Black.copy(alpha = .25f)))
                else if (Pal.dark) { add(outerShadow(14.dp.toPx(), 38.dp.toPx(), Color.Black.copy(alpha = .34f))); add(outerShadow(2.dp.toPx(), 10.dp.toPx(), Color.Black.copy(alpha = .24f))) }
                else { add(outerShadow(10.dp.toPx(), 32.dp.toPx(), Color(0xFF15192D).copy(alpha = .12f))); add(outerShadow(2.dp.toPx(), 8.dp.toPx(), Color(0xFF15192D).copy(alpha = .08f))) }
            }
        }
        onDrawBehind {
            clipPath(path, androidx.compose.ui.graphics.ClipOp.Difference) {
                drawIntoCanvas { c -> for ((dy, p) in sh) c.nativeCanvas.drawRoundRect(0f, dy, size.width, size.height + dy, rp, rp, p) }
            }
        }
    }
    .clip(shape)
    .then(if (hazeState != null) Modifier.hazeEffect(state = hazeState, style = HazeStyle(backgroundColor = Color.Transparent, tints = emptyList(), blurRadius = if (strong) 18.dp else if (Pal.dark) 10.dp else 8.dp, noiseFactor = 0f)) else Modifier)
    .then(if (strong) Modifier.background(Brush.verticalGradient(listOf(Color.White.copy(alpha = .16f), Color.White.copy(alpha = .05f)))) else Modifier)
    .drawWithCache {
        // Cienie wewnetrzne dokladnie jak CSS "box-shadow: ... inset": wypelnienie = ksztalt kafelka minus "dziura" (zwezona o spread, przesunieta o dx,dy), rozmyte o blur.
        val dk = Pal.dark
        val rp = radius.toPx()
        fun ins(dx: Float, dy: Float, blur: Float, spread: Float, a: Float, c: Color = Color.White) = insetShadow(rp, dx.dp.toPx(), dy.dp.toPx(), blur.dp.toPx(), spread.dp.toPx(), c.copy(alpha = a))
        val sh = buildList {
            // ha-card-glass-inset-shadow: ciemny 3 3 .5 -3.5 .30 | -2 -2 .5 -2 .20 | 0 0 8 1 .06 ; jasny 3 3 .5 -3.5 .30 | -2 -2 .5 -2 .30 | 0 0 8 1 .10
            add(ins(3f, 3f, .5f, -3.5f, .30f))
            add(ins(-2f, -2f, .5f, -2f, if (dk) .20f else .30f))
            add(ins(0f, 0f, 8f, 1f, if (dk) .06f else .10f))
            if (strong) {   // szablon dom_room, stan on: inset 0 1px 0 biel .35, inset 0 0 0 1px biel .16
                add(ins(0f, 1f, 0f, 0f, .35f))
                add(ins(0f, 0f, 0f, 1f, .16f))
            }
        }
        onDrawBehind { drawIntoCanvas { c -> for ((path, p) in sh) c.nativeCanvas.drawPath(path, p) } }
    }
    .border(.5.dp, if (Pal.dark) Color(0xFFEAEBEE).copy(alpha = .22f) else Color.White.copy(alpha = .30f), shape)

/** Cien zewnetrzny jak CSS box-shadow (rozmycie gaussowskie): przesuniecie w dol i gotowy pedzel; rysowany z wycieta wewnetrzna czescia kafelka. */
private fun outerShadow(dy: Float, blurPx: Float, color: Color): Pair<Float, android.graphics.Paint> =
    dy to android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply { this.color = color.toArgb(); maskFilter = android.graphics.BlurMaskFilter(blurPx / 2f, android.graphics.BlurMaskFilter.Blur.NORMAL) }

/** Stan rozmycia tla (Haze) dostepny bezpiecznie takze poza Pulpitem; null = bez rozmycia. */
val LocalHazeOpt = androidx.compose.runtime.staticCompositionLocalOf<dev.chrisbanes.haze.HazeState?> { null }

/** Przycisk nieaktywny/drugorzedny w stylu szkla (zamiast OutlinedButton). */
@Composable
fun GlassButton(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, content: @Composable RowScope.() -> Unit) {
    val shape = RoundedCornerShape(16.dp)   // HA: mush-chip-border-radius 16px
    Row(
        modifier.defaultMinSize(minHeight = 40.dp).alpha(if (enabled) 1f else .45f).glassFace(shape, radius = 16.dp).clickable(enabled = enabled, onClick = onClick).padding(horizontal = 18.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = androidx.compose.foundation.layout.Arrangement.Center, content = content
    )
}

/** CSS inset box-shadow: kolor wypelnia ksztalt kafelka poza "dziura" (kafelek zwezony o spread, przesuniety o dx/dy), rozmycie gaussowskie blur/2. */
private fun androidx.compose.ui.draw.CacheDrawScope.insetShadow(r: Float, dx: Float, dy: Float, blur: Float, spread: Float, color: Color): Pair<android.graphics.Path, android.graphics.Paint> {
    val box = android.graphics.Path().apply { addRoundRect(android.graphics.RectF(0f, 0f, size.width, size.height), r, r, android.graphics.Path.Direction.CW) }
    val rr = (r - spread).coerceAtLeast(0f)
    val hole = android.graphics.Path().apply { addRoundRect(android.graphics.RectF(spread + dx, spread + dy, size.width - spread + dx, size.height - spread + dy), rr, rr, android.graphics.Path.Direction.CW) }
    box.op(hole, android.graphics.Path.Op.DIFFERENCE)
    return box to android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG).apply { this.color = color.toArgb(); if (blur > 0f) maskFilter = android.graphics.BlurMaskFilter(blur / 2f, android.graphics.BlurMaskFilter.Blur.NORMAL) }
}
