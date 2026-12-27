package pl.tekla.pellet

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.IntState
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.runtime.remember
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/** Tryb wygladu: 0 = systemowy, 1 = jasny, 2 = ciemny (ustawienia aplikacji). Kolory ponizej sa getterami, wiec zmiana trybu odswieza caly interfejs. */
object Pal {
    var mode by mutableIntStateOf(0)
    var systemDark by mutableStateOf(true)
    val dark: Boolean get() = mode == 2 || (mode == 0 && systemDark)
}
// ciemny = paleta Modern Glass z Pulpitu; jasny = jasne tlo, ciemny tekst, ten sam niebieski akcent (przyciemniony dla kontrastu)
val Bg: Color get() = if (Pal.dark) Color(0xFF09141D) else Color(0xFFEAF0F5)
val Panel: Color get() = if (Pal.dark) Color(0xFF16222D) else Color(0xFFFFFFFF)
val Panel2: Color get() = if (Pal.dark) Color(0xFF1D2A36) else Color(0xFFE1E8EF)
val Line: Color get() = if (Pal.dark) Color(0xFF2E3B46) else Color(0xFFC9D4DE)
val Txt: Color get() = if (Pal.dark) Color(0xFFF0F1F2) else Color(0xFF13202B)
val Mut: Color get() = if (Pal.dark) Color(0xFF9AA3AA) else Color(0xFF55636E)
val Acc: Color get() = if (Pal.dark) Color(0xFF8AB4F8) else Color(0xFF1F7AA0)   // ciemny: akcent aktywnych elementow z dashboardu HA (--dom-akcent rgb(138,180,248))
val Acc2: Color get() = if (Pal.dark) Color(0xFFB4CEFA) else Color(0xFF3B93B8)
val Okc: Color get() = if (Pal.dark) Color(0xFF8BC34A) else Color(0xFF3F7F16)
val Warn: Color get() = if (Pal.dark) Color(0xFFFFC233) else Color(0xFFB5760A)
val Bad: Color get() = if (Pal.dark) Color(0xFFE85C5C) else Color(0xFFC23A3A)
val OnAcc: Color get() = if (Pal.dark) Color.Black else Color.White   // tekst na tle akcentu

/** Licznik klatek animacji (co 130 ms) jako stan: przebudowuje sie tylko to miejsce, ktore czyta `intValue`. */
val LocalFrame = staticCompositionLocalOf<IntState> { mutableIntStateOf(0) }

@Composable
fun TeklaTheme(theme: TeklaGlassTheme = if (Pal.dark) TeklaGlassTheme() else TeklaGlassLight, content: @Composable () -> Unit) {
    androidx.compose.runtime.CompositionLocalProvider(LocalTeklaGlassTheme provides theme) {
        val cs = if (Pal.dark) darkColorScheme(primary = Acc, onPrimary = OnAcc, background = Bg, surface = Panel, onSurface = Txt, onBackground = Txt, surfaceVariant = Panel2, outline = Line)
        else lightColorScheme(primary = Acc, onPrimary = OnAcc, background = Bg, surface = Panel, onSurface = Txt, onBackground = Txt, surfaceVariant = Panel2, outline = Line)
        MaterialTheme(colorScheme = cs, content = content)
    }
}

/** Grafika panelu z assets/ic/N.png (wbudowana w aplikacje). */
@Composable
fun Ic(n: Int, size: Dp, modifier: Modifier = Modifier, tint: Color? = null) {
    val bmp = Ctl.icon(n) ?: return
    Image(bmp, null, modifier.size(size), contentScale = ContentScale.Fit, filterQuality = FilterQuality.Medium, colorFilter = tint?.let { c -> if (remember(bmp) { (bmp.asAndroidBitmap().getPixel(0, 0) ushr 24) == 255 }) monoFilter(c) else androidx.compose.ui.graphics.ColorFilter.tint(c) })   // ikona z nieprzezroczystym tlem: jasnosc->alfa; z przezroczystym: zwykly tint
}

/** Wskaznik stanu z oryginalnych bitmap panelu Estyma (pompa, podajnik/wyjscie, mieszacz, ruszt). Aktywny = animacja klatek panelu;
 *  nieaktywny = statyczny, blady slad pierwszej klatki (jak "wypalenie" na wyswietlaczu), bez animacji. Zwraca (numer bitmapy, rozmiar dp, biala-ikona?). */
data class IndicatorIcon(val icon: Int, val dp: Int, val mono: Boolean, val overlay: Int? = null)
fun indicatorIcon(m: AppModel, c: Cell, state: Int, frame: Int): IndicatorIcon {
    val on = state != 0
    return when (c.k) {
        "pump" -> IndicatorIcon(m.pumpFrames[if (on) frame % m.pumpFrames.size else 0], 22, true)
        "mixer" -> IndicatorIcon(105, 22, true, if (on) (if (state == 2) 107 else 106) else null)   // mieszacz = symbol 105 + strzalka kierunku 106/107 (dwie bitmapy panelu)
        "grate" -> IndicatorIcon(59, 28, true)
        else -> IndicatorIcon(c.fr[if (on) frame % c.fr.size else 0], 30, true)
    }
}

/** Ikony panelu to biale ksztalty na ciemnym (nieprzezroczystym) tle: jasnosc -> przezroczystosc, kolor = tint (tryb jasny: ciemny ksztalt, bez ciemnego kwadratu). */
fun monoFilter(c: Color): androidx.compose.ui.graphics.ColorFilter = androidx.compose.ui.graphics.ColorFilter.colorMatrix(androidx.compose.ui.graphics.ColorMatrix(floatArrayOf(
    0f, 0f, 0f, 0f, c.red * 255f,
    0f, 0f, 0f, 0f, c.green * 255f,
    0f, 0f, 0f, 0f, c.blue * 255f,
    0.42f, 0.83f, 0.15f, 0f, -55f
)))

/** Wskaznik wyjscia z bitmap panelu: aktywny = pelna jasnosc (+ strzalka kierunku dla mieszacza), nieaktywny = blady statyczny slad. */
@Composable
fun IndicatorImage(ind: IndicatorIcon, on: Boolean, sizeDp: Int = ind.dp) {
    // Jak dioda LED: aktywny = kolor akcentu motywu (bez poswiaty); nieaktywny = ciemny, przygaszony ("wypalony") slad ikony
    val ink = if (on) Acc else if (Pal.dark) Color(0xFF6B7885) else Color(0xFF7D8A96)
    androidx.compose.foundation.layout.Box(
        Modifier.size(sizeDp.dp + 4.dp).alpha(if (on) 1f else .28f),
        contentAlignment = androidx.compose.ui.Alignment.Center
    ) {
        Ic(ind.icon, sizeDp.dp, tint = if (ind.mono) ink else null)
        if (ind.overlay != null) Ic(ind.overlay, (sizeDp * .6f).dp, Modifier.align(androidx.compose.ui.Alignment.TopCenter))
    }
}

/** Wskaznik z animacja klatek: licznik klatek czyta tylko aktywna pompa / wyjscie (mieszacz, ruszt i nieaktywne sa statyczne). */
@Composable
fun LiveIndicator(m: AppModel, c: Cell, state: Int, sizeDp: (IndicatorIcon) -> Int) {
    val on = state != 0
    val frame = if (on && c.k != "mixer" && c.k != "grate") LocalFrame.current.intValue else 0
    val ind = indicatorIcon(m, c, state, frame)
    IndicatorImage(ind, on, sizeDp(ind))
}

/** Wskazniki wyjsc zalezne od konfiguracji kotla: pokazujemy tylko te, ktore kiedykolwiek byly aktywne (zapamietane per modul) - brak "duchow" nieistniejacych wyjsc
 *  (np. rusztu, mieszacza, drugiej pompy w kotle bez nich). Tryb demo pokazuje wszystkie. */
object IndicatorMemory {
    private fun prefs() = Ctl.ctx.getSharedPreferences("tp", android.content.Context.MODE_PRIVATE)
    private fun key(pid: String) = (Ctl.activeId ?: "demo") + ":" + pid
    fun has(pid: String): Boolean = prefs().getStringSet("seen_ind", emptySet())?.contains(key(pid)) == true
    fun mark(pid: String) { val k = key(pid); val cur = prefs().getStringSet("seen_ind", emptySet()) ?: emptySet(); if (k !in cur) prefs().edit().putStringSet("seen_ind", cur + k).apply() }
    /** Czy komorke wskaznika pokazac (aktywna teraz albo kiedys widziana jako aktywna; w demo zawsze). */
    fun visible(ui: Ui, c: Cell): Boolean { val on = (ui.n(c.p) ?: 0.0) != 0.0; if (on) mark(c.p); return ui.src.isDemo || on || has(c.p) }
}
