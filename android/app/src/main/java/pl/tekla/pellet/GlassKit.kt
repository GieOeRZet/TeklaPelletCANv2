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
import androidx.compose.ui.unit.dp

/** Szklana powierzchnia wg motywu "Frosted Glass" z dashboardu HA (dom-test, button-card dom_room), bez rozmycia (lekkie dla emulatora i telefonow):
 *  nieaktywny = przezroczysta, lekko przyciemniona tafla; cienki brzeg rgba(234,235,238,.22) 0.5px; wewnetrzne swiatlo od gory-lewej (.30) i dolu-prawej (.20) + miekkie wewnetrzne .06;
 *  aktywny (strong) = jasniejsza tafla linear(180deg, biel .16 -> .05), wewnetrzny pierscien 1px (.16) i gorna krawedz (.35). Promien zaokraglenia podaje shape (HA: 18px). */
fun Modifier.glassFace(shape: Shape, strong: Boolean = false): Modifier = this
    .clip(shape)
    .background(Brush.verticalGradient(
        if (Pal.dark) (if (strong) listOf(Color.White.copy(alpha = .16f), Color.White.copy(alpha = .05f)) else listOf(Color.Black.copy(alpha = .20f), Color.Black.copy(alpha = .12f)))
        else (if (strong) listOf(Color.White.copy(alpha = .66f), Color.White.copy(alpha = .38f)) else listOf(Color(0xFF16202B).copy(alpha = .07f), Color(0xFF16202B).copy(alpha = .03f)))
    ))
    .drawBehind {
        val dk = Pal.dark
        val light = if (dk) Color.White else Color.White
        val ink = if (dk) Color.White else Color(0xFF16202B)
        val r = androidx.compose.ui.geometry.CornerRadius(16.dp.toPx())
        // miekkie wewnetrzne swiatlo (inset 0 0 8px 1px biel .06)
        drawRoundRect(color = ink.copy(alpha = if (dk) .06f else .05f), cornerRadius = r, style = androidx.compose.ui.graphics.drawscope.Stroke(width = 7.dp.toPx()))
        // wewnetrzne krawedzie: gora-lewa .30 i dol-prawa .20
        drawRoundRect(
            brush = Brush.linearGradient(listOf(light.copy(alpha = if (dk) .30f else .90f), Color.Transparent, Color.Transparent, ink.copy(alpha = if (dk) .20f else .16f)), start = Offset(0f, 0f), end = Offset(size.width, size.height)),
            cornerRadius = r, style = androidx.compose.ui.graphics.drawscope.Stroke(width = 1.6.dp.toPx())
        )
        if (strong) {
            // aktywny: wewnetrzny pierscien 1px (.16) i jasna gorna krawedz (.35)
            drawRoundRect(color = ink.copy(alpha = if (dk) .16f else .30f), cornerRadius = r, style = androidx.compose.ui.graphics.drawscope.Stroke(width = 1.dp.toPx()))
            drawLine(Brush.horizontalGradient(listOf(Color.Transparent, light.copy(alpha = if (dk) .35f else .95f), Color.Transparent)), Offset(size.width * .06f, .5.dp.toPx()), Offset(size.width * .94f, .5.dp.toPx()), 1.dp.toPx())
        }
    }
    .border(.6.dp, if (Pal.dark) Color(0xFFEAEBEE).copy(alpha = .22f) else Color(0xFF16202B).copy(alpha = .22f), shape)

/** Przycisk nieaktywny/drugorzedny w stylu szkla (zamiast OutlinedButton). */
@Composable
fun GlassButton(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, content: @Composable RowScope.() -> Unit) {
    val shape = RoundedCornerShape(16.dp)   // HA: mush-chip-border-radius 16px
    Row(
        modifier.defaultMinSize(minHeight = 40.dp).alpha(if (enabled) 1f else .45f).glassFace(shape).clickable(enabled = enabled, onClick = onClick).padding(horizontal = 18.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = androidx.compose.foundation.layout.Arrangement.Center, content = content
    )
}
