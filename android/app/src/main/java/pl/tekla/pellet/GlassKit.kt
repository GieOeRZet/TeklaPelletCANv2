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

/** Wspolna "szklana" powierzchnia nieaktywnych przyciskow/kafli poza Pulpitem: szklo na wierzchu (jasniejsze od tla), gloss od gory-lewej,
 *  cien u dolu-prawej i cienki brzeg - ta sama receptura co nieaktywny kafel Pulpitu, bez rozmycia (lekkie dla emulatora i slabszych telefonow). */
fun Modifier.glassFace(shape: Shape, strong: Boolean = false): Modifier = this
    .clip(shape)
    .background(Brush.verticalGradient(if (Pal.dark) listOf(Color.White.copy(alpha = if (strong) .14f else .10f), Color.White.copy(alpha = .05f)) else listOf(Color.White.copy(alpha = .78f), Color.White.copy(alpha = .50f))))
    .drawBehind {
        drawRect(Brush.radialGradient(listOf(Color.White.copy(alpha = if (Pal.dark) .10f else .40f), Color.Transparent), center = Offset(size.width * .30f, size.height * .20f), radius = size.width * .75f))
        drawRect(Brush.linearGradient(listOf(Color.Transparent, Color.Black.copy(alpha = if (Pal.dark) .10f else .05f)), start = Offset(size.width * .45f, size.height * .45f), end = Offset(size.width, size.height)))
    }
    .border(1.dp, Brush.linearGradient(if (Pal.dark) listOf(Color.White.copy(alpha = .26f), Color.White.copy(alpha = .08f)) else listOf(Color(0xFF5C7488).copy(alpha = .42f), Color(0xFF5C7488).copy(alpha = .16f))), shape)

/** Przycisk nieaktywny/drugorzedny w stylu szkla (zamiast OutlinedButton). */
@Composable
fun GlassButton(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, content: @Composable RowScope.() -> Unit) {
    val shape = RoundedCornerShape(20.dp)
    Row(
        modifier.defaultMinSize(minHeight = 40.dp).alpha(if (enabled) 1f else .45f).glassFace(shape).clickable(enabled = enabled, onClick = onClick).padding(horizontal = 18.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = androidx.compose.foundation.layout.Arrangement.Center, content = content
    )
}
