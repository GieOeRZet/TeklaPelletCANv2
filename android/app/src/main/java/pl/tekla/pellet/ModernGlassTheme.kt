package pl.tekla.pellet

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.graphics.Color

@Immutable
data class TeklaGlassTheme(
    val background: Color = Color(0xFF09141D),
    val backgroundEnd: Color = Color(0xFF111A23),
    val surface: Color = Color(0x4737424D),
    val surfaceStrong: Color = Color(0x523A4651),
    val border: Color = Color(0x389AA6B0),
    val text: Color = Color(0xFFF0F1F2),
    val textSecondary: Color = Color(0xFFB0B6BB),
    val textMuted: Color = Color(0xFF858D93),
    val accent: Color = Color(0xFF8AB4F8),
    val activeGreen: Color = Color(0xFF8BC34A),
    val alarm: Color = Color(0xFFE85C5C),
    val idleLed: Color = Color(0xFF4A535B),
    val glassHighlight: Color = Color(0x368F9DA8),
    val glassShadow: Color = Color(0x55000000)
)

val LocalTeklaGlassTheme = compositionLocalOf { TeklaGlassTheme() }

/** Jasny wariant motywu (tryb jasny): jasne tlo, biale mleczne szklo, ciemny tekst. */
val TeklaGlassLight = TeklaGlassTheme(
    background = Color(0xFFE6EEF4),
    backgroundEnd = Color(0xFFCCDBE6),
    surface = Color(0x73FFFFFF),
    surfaceStrong = Color(0x99FFFFFF),
    border = Color(0x4D5C7488),
    text = Color(0xFF13202B),
    textSecondary = Color(0xFF3F4E5A),
    textMuted = Color(0xFF66737D),
    accent = Color(0xFF1F7AA0),
    activeGreen = Color(0xFF3F7F16),
    alarm = Color(0xFFC23A3A),
    idleLed = Color(0xFFB4C0C9),
    glassHighlight = Color(0x66FFFFFF),
    glassShadow = Color(0x22000000)
)
