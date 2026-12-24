package pl.tekla.nowa

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp

/** Kolor znaczy tylko fizyke: zar = cieplo i ogien, woda = ciepla woda. Sterowanie jest neutralne (odwrocony atrament). */
@Immutable
class Palette(
    val dark: Boolean, val bg: Color, val surface: Color, val raised: Color, val line: Color, val ink: Color, val ink2: Color, val ink3: Color, val onInk: Color,
    val ember: Color, val water: Color, val ok: Color, val bad: Color, val warn: Color, val earth: Color, val room: Color, val cellar: Color,
)
val Night = Palette(true, Color(0xFF0D191D), Color(0xFF15262B), Color(0xFF213740), Color(0xFF2C454E), Color(0xFFEDF3F2), Color(0xFFA6BBBE), Color(0xFF7C9498), Color(0xFF0D191D),
    Color(0xFFFF8748), Color(0xFF5BC0E8), Color(0xFF8FD0A0), Color(0xFFFF7A70), Color(0xFFF3C355), Color(0xFF122125), Color(0xFF22363B), Color(0xFF192B30))
val Day = Palette(false, Color(0xFFEAF0EF), Color(0xFFFFFFFF), Color(0xFFDFE8E7), Color(0xFFC6D3D2), Color(0xFF10252B), Color(0xFF456067), Color(0xFF64797F), Color(0xFFFFFFFF),
    Color(0xFFD94F16), Color(0xFF137AA6), Color(0xFF2B7A47), Color(0xFFC2322B), Color(0xFF8A6100), Color(0xFFD5DFDC), Color(0xFFFFFFFF), Color(0xFFF1F5F3))
val LocalPal = staticCompositionLocalOf { Night }
val pal: Palette @Composable @ReadOnlyComposable get() = LocalPal.current

/** Barwa temperatury wody w instalacji: chlodna -> letnia -> goraca. */
fun Palette.heat(t: Double?): Color {
    if (t == null) return ink3
    val cold = if (dark) Color(0xFF5E9FBF) else Color(0xFF4C8AA8); val mild = if (dark) Color(0xFFE2B46A) else Color(0xFFC98A24); val hot = ember
    return when { t <= 20 -> cold; t < 40 -> lerp(cold, mild, ((t - 20) / 20).toFloat()); t < 62 -> lerp(mild, hot, ((t - 40) / 22).toFloat()); else -> hot }
}

@OptIn(ExperimentalTextApi::class)
private fun face(w: FontWeight, width: Float) = Font(R.font.instrument_sans, w, variationSettings = FontVariation.Settings(FontVariation.weight(w.weight), FontVariation.width(width)))
private val WEIGHTS = listOf(FontWeight.Normal, FontWeight.Medium, FontWeight.SemiBold, FontWeight.Bold)
val Sans = FontFamily(WEIGHTS.map { face(it, 100f) })
/** Zwezona odmiana tej samej rodziny: liczby i duze naglowki. */
val Narrow = FontFamily(WEIGHTS.map { face(it, 80f) })

fun figure(size: TextUnit, weight: FontWeight = FontWeight.Medium) = TextStyle(fontFamily = Narrow, fontSize = size, fontWeight = weight, fontFeatureSettings = "tnum", letterSpacing = (-0.02).em, lineHeight = size * 1.05f)
object T {
    val head = TextStyle(fontFamily = Narrow, fontSize = 32.sp, lineHeight = 34.sp, fontWeight = FontWeight.SemiBold, letterSpacing = (-0.015).em)
    val title = TextStyle(fontFamily = Sans, fontSize = 18.sp, lineHeight = 23.sp, fontWeight = FontWeight.SemiBold)
    val body = TextStyle(fontFamily = Sans, fontSize = 16.sp, lineHeight = 22.sp)
    val strong = body.copy(fontWeight = FontWeight.SemiBold)
    val small = TextStyle(fontFamily = Sans, fontSize = 14.sp, lineHeight = 19.sp)
    val tiny = TextStyle(fontFamily = Sans, fontSize = 12.sp, lineHeight = 16.sp, fontWeight = FontWeight.Medium)
}

@Composable
fun AppTheme(mode: Int, content: @Composable () -> Unit) {
    val dark = when (mode) { 1 -> false; 2 -> true; else -> isSystemInDarkTheme() }
    val p = if (dark) Night else Day
    val scheme = (if (dark) darkColorScheme() else lightColorScheme()).copy(
        primary = p.ink, onPrimary = p.onInk, secondary = p.ink, onSecondary = p.onInk, secondaryContainer = p.raised, onSecondaryContainer = p.ink, background = p.bg, onBackground = p.ink, surface = p.bg, onSurface = p.ink,
        surfaceVariant = p.raised, onSurfaceVariant = p.ink2, surfaceContainer = p.surface, surfaceContainerLow = p.surface, surfaceContainerHigh = p.surface, surfaceContainerHighest = p.raised, outline = p.line, outlineVariant = p.line, error = p.bad)
    val ty = Typography(bodyLarge = T.body, bodyMedium = T.small, bodySmall = T.tiny, titleLarge = T.title, titleMedium = T.strong, labelLarge = T.strong, labelMedium = T.small, labelSmall = T.tiny)
    CompositionLocalProvider(LocalPal provides p) { MaterialTheme(scheme, typography = ty, content = content) }
}
