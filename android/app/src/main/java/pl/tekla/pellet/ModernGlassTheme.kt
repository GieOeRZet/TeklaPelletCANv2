package pl.tekla.pellet

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.graphics.Color

@Immutable
data class TeklaGlassTheme(
    val background: Color = Color(0xFF080D12),
    val surface: Color = Color(0x5537424D),
    val surfaceStrong: Color = Color(0x633A4651),
    val border: Color = Color(0x4A9AA6B0),
    val text: Color = Color(0xFFF0F1F2),
    val textSecondary: Color = Color(0xFFB0B6BB),
    val textMuted: Color = Color(0xFF858D93),
    val accent: Color = Color(0xFFE99A2F),
    val activeGreen: Color = Color(0xFF8BC34A),
    val alarm: Color = Color(0xFFE85C5C),
    val idleLed: Color = Color(0xFF4A535B),
    val glassHighlight: Color = Color(0x368F9DA8),
    val glassShadow: Color = Color(0x55000000)
)

val LocalTeklaGlassTheme = compositionLocalOf { TeklaGlassTheme() }
