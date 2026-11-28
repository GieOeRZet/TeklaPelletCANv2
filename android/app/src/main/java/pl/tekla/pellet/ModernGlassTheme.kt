package pl.tekla.pellet

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.graphics.Color

@Immutable
data class TeklaGlassTheme(
    val background: Color = Color(0xFF0A1118),
    val surface: Color = Color(0x8A222D38),
    val surfaceStrong: Color = Color(0xA62A3541),
    val border: Color = Color(0x557F8C99),
    val text: Color = Color(0xFFF4F6F8),
    val textSecondary: Color = Color(0xFFB6BEC7),
    val textMuted: Color = Color(0xFF7F8A95),
    val accent: Color = Color(0xFFFF9A1F),
    val activeGreen: Color = Color(0xFF73E52B),
    val alarm: Color = Color(0xFFFF3B3B),
    val idleLed: Color = Color(0xFF39434D),
    val glassHighlight: Color = Color(0x337F8C99),
    val glassShadow: Color = Color(0x88000000)
)

val LocalTeklaGlassTheme = compositionLocalOf { TeklaGlassTheme() }
