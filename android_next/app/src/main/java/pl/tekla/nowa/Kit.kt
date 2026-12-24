package pl.tekla.nowa

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.Orientation
import androidx.compose.foundation.gestures.draggable
import androidx.compose.foundation.gestures.rememberDraggableState
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.abs
import kotlin.math.roundToInt

val PanelShape = RoundedCornerShape(26.dp)
val InnerShape = RoundedCornerShape(16.dp)

@Composable
fun Panel(modifier: Modifier = Modifier, pad: Dp = 18.dp, color: Color = pal.surface, onClick: (() -> Unit)? = null, content: @Composable ColumnScope.() -> Unit) =
    Column(modifier.fillMaxWidth().clip(PanelShape).background(color).then(if (onClick != null) Modifier.clickable(role = Role.Button) { onClick() } else Modifier).padding(pad), content = content)

@Composable
fun Ico(g: ImageVector, size: Dp = 22.dp, tint: Color = pal.ink, desc: String? = null, modifier: Modifier = Modifier) = Icon(g, desc, modifier.size(size), tint)

@Composable
fun Section(text: String, modifier: Modifier = Modifier) = Text(text, modifier.padding(start = 6.dp, top = 14.dp, bottom = 0.dp), color = pal.ink2, style = T.small.copy(fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold))

enum class Look { MAIN, SOFT, BAD, BARE }

@Composable
fun Btn(text: String, modifier: Modifier = Modifier, look: Look = Look.MAIN, icon: ImageVector? = null, enabled: Boolean = true, busy: Boolean = false, onClick: () -> Unit) {
    val p = pal
    val bg = when (look) { Look.MAIN -> p.ink; Look.SOFT -> p.raised; Look.BAD -> p.bad.copy(alpha = .16f); Look.BARE -> Color.Transparent }
    val fg = when (look) { Look.MAIN -> p.onInk; Look.BAD -> p.bad; else -> p.ink }
    Row(modifier.alpha(if (enabled) 1f else .45f).heightIn(min = 48.dp).clip(RoundedCornerShape(24.dp)).background(bg).clickable(enabled = enabled && !busy, role = Role.Button) { onClick() }.padding(horizontal = if (look == Look.BARE) 12.dp else 20.dp, vertical = 10.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally), verticalAlignment = Alignment.CenterVertically) {
        if (icon != null) Ico(icon, 19.dp, fg)
        Text(if (busy) "Chwila…" else text, color = fg, style = T.strong.copy(fontSize = 15.sp), maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
fun IconBtn(g: ImageVector, desc: String, modifier: Modifier = Modifier, filled: Boolean = false, enabled: Boolean = true, size: Dp = 48.dp, onClick: () -> Unit) =
    Box(modifier.size(size).alpha(if (enabled) 1f else .4f).clip(CircleShape).background(if (filled) pal.raised else Color.Transparent).clickable(enabled = enabled, role = Role.Button) { onClick() }.semantics { contentDescription = desc }, contentAlignment = Alignment.Center) { Ico(g, 22.dp) }

/** Wiersz listy: nazwa, objasnienie pod nia, wartosc po prawej. */
@Composable
fun Line(title: String, sub: String? = null, value: String? = null, icon: ImageVector? = null, valueColor: Color? = null, dim: Boolean = false, chevron: Boolean = false, end: (@Composable () -> Unit)? = null, onClick: (() -> Unit)? = null) =
    Row(Modifier.fillMaxWidth().then(if (onClick != null) Modifier.clickable(role = Role.Button) { onClick() } else Modifier).heightIn(min = 56.dp).padding(horizontal = 18.dp, vertical = 11.dp).alpha(if (dim) .62f else 1f), verticalAlignment = Alignment.CenterVertically) {
        if (icon != null) { Ico(icon, 22.dp, pal.ink2); Spacer(Modifier.width(14.dp)) }
        Column(Modifier.weight(1f)) {
            Text(title, color = pal.ink, style = T.body)
            if (!sub.isNullOrBlank()) Text(sub, color = pal.ink2, style = T.small)
        }
        if (value != null) { Spacer(Modifier.width(12.dp)); Text(value, color = valueColor ?: pal.ink, style = figure(19.sp).copy(textAlign = TextAlign.End), modifier = Modifier.widthIn(max = 170.dp)) }
        if (end != null) { Spacer(Modifier.width(10.dp)); end() }
        if (chevron) { Spacer(Modifier.width(6.dp)); Ico(Glyph.Next, 18.dp, pal.ink3) }
    }

/** Grupa wierszy w jednym panelu z cienka linia miedzy nimi. */
@Composable
fun Lines(vararg rows: (@Composable () -> Unit)?) = LineList(rows.filterNotNull())
@Composable
fun LineList(rows: List<@Composable () -> Unit>) { if (rows.isNotEmpty()) Panel(pad = 0.dp) { Spacer(Modifier.height(4.dp)); rows.forEachIndexed { i, r -> if (i > 0) Box(Modifier.fillMaxWidth().padding(horizontal = 18.dp).height(1.dp).background(pal.line.copy(alpha = .55f))); r() }; Spacer(Modifier.height(4.dp)) } }

@Composable
fun Toggle(on: Boolean, enabled: Boolean = true, onChange: (Boolean) -> Unit) = Switch(on, onChange, enabled = enabled, colors = SwitchDefaults.colors(checkedTrackColor = pal.ink, checkedThumbColor = pal.onInk, uncheckedTrackColor = pal.raised, uncheckedThumbColor = pal.ink3, uncheckedBorderColor = pal.ink3))

class Seg(val v: Int, val label: String, val icon: ImageVector? = null)

/** Przelacznik trybow: wszystkie mozliwosci widoczne, jedno dotkniecie zmienia. */
@Composable
fun Segments(items: List<Seg>, cur: Int?, busy: Boolean = false, enabled: Boolean = true, modifier: Modifier = Modifier, onPick: (Int) -> Unit) {
    val hap = LocalHapticFeedback.current
    Row(modifier.fillMaxWidth().clip(InnerShape).background(pal.raised.copy(alpha = if (pal.dark) .75f else 1f)).padding(4.dp), horizontalArrangement = Arrangement.spacedBy(2.dp)) {
        for (s in items) {
            val sel = s.v == cur
            val bg by animateColorAsState(if (sel) pal.ink else Color.Transparent, tween(180), label = "seg"); val fg by animateColorAsState(if (sel) pal.onInk else pal.ink2, tween(180), label = "segt")
            Column(Modifier.weight(1f).clip(RoundedCornerShape(12.dp)).background(bg.copy(alpha = bg.alpha * (if (busy) .6f else 1f))).clickable(enabled = enabled && !busy, role = Role.RadioButton) { if (!sel) { hap.performHapticFeedback(HapticFeedbackType.LongPress); onPick(s.v) } }
                .semantics { stateDescription = if (sel) "wybrane" else "" }.heightIn(min = 44.dp).padding(vertical = 6.dp, horizontal = 2.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                if (s.icon != null) { Ico(s.icon, 19.dp, fg); Spacer(Modifier.height(3.dp)) }
                Text(s.label, color = fg, style = if (s.icon != null) T.tiny else T.small.copy(fontWeight = androidx.compose.ui.text.font.FontWeight.Medium), maxLines = 1, softWrap = false, overflow = TextOverflow.Ellipsis)
            }
        }
    }
}

@Composable
fun Field(label: String, v: String, modifier: Modifier = Modifier, secret: Boolean = false, digits: Boolean = false, decimal: Boolean = false, hint: String? = null, enabled: Boolean = true, onDone: (() -> Unit)? = null, set: (String) -> Unit) = OutlinedTextField(v, set, modifier.fillMaxWidth(), enabled = enabled, singleLine = true,
    label = { Text(label) }, placeholder = hint?.let { { Text(it) } }, shape = InnerShape, visualTransformation = if (secret) PasswordVisualTransformation() else VisualTransformation.None,
    keyboardOptions = KeyboardOptions(keyboardType = if (secret && digits) KeyboardType.NumberPassword else if (secret) KeyboardType.Password else if (digits) KeyboardType.Number else if (decimal) KeyboardType.Decimal else KeyboardType.Text, imeAction = if (onDone != null) ImeAction.Done else ImeAction.Default),
    keyboardActions = KeyboardActions(onDone = { onDone?.invoke() }),
    colors = OutlinedTextFieldDefaults.colors(focusedBorderColor = pal.ink, unfocusedBorderColor = pal.line, focusedLabelColor = pal.ink2, unfocusedLabelColor = pal.ink2, cursorColor = pal.ink, focusedTextColor = pal.ink, unfocusedTextColor = pal.ink))

@Composable
fun Note(text: String, color: Color = pal.ink2, modifier: Modifier = Modifier) = Text(text, modifier, color = color, style = T.small)

@Composable
fun Notice(text: String, icon: ImageVector = Glyph.Info, tint: Color = pal.ink2, action: String? = null, onAction: () -> Unit = {}) =
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(tint.copy(alpha = .13f)).padding(start = 16.dp, end = if (action != null) 4.dp else 16.dp).padding(vertical = if (action != null) 4.dp else 12.dp), verticalAlignment = Alignment.CenterVertically) {
        Ico(icon, 20.dp, tint); Spacer(Modifier.width(12.dp)); Text(text, Modifier.weight(1f).padding(vertical = 6.dp), color = pal.ink, style = T.small)
        if (action != null) Btn(action, look = Look.BARE) { onAction() }
    }

/** Wybor liczby: podzialka przesuwana palcem pod stala kreska, przyciski −/+ i wpisanie z klawiatury po dotknieciu liczby. */
@Composable
fun Dial(value: Double, lo: Double, hi: Double, step: Double, unit: String, tint: Color = pal.ink, mark: Double? = null, onChange: (Double) -> Unit) {
    val dec = if (step < 1.0) 1 else 0; val hap = LocalHapticFeedback.current; val p = pal
    val n = ((hi - lo) / step).roundToInt().coerceAtLeast(1)
    fun idx(x: Double) = ((x - lo) / step).roundToInt().coerceIn(0, n)
    fun at(i: Int) = Math.round((lo + i.coerceIn(0, n) * step) * 10000) / 10000.0
    var typing by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.CenterHorizontally) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
            IconBtn(Glyph.Minus, "Mniej", filled = true, enabled = idx(value) > 0, size = 60.dp) { hap.performHapticFeedback(HapticFeedbackType.TextHandleMove); onChange(at(idx(value) - 1)) }
            if (typing) {
                var t by remember { mutableStateOf("") }; val fr = remember { FocusRequester() }; LaunchedEffect(Unit) { fr.requestFocus() }
                fun done() { t.replace(',', '.').toDoubleOrNull()?.let { onChange(at(idx(it.coerceIn(lo, hi)))) }; typing = false }
                BasicTextField(t, { x -> t = x.filter { it.isDigit() || it in ",.-" }.take(7) }, Modifier.width(150.dp).focusRequester(fr), textStyle = figure(64.sp).copy(color = p.ink, textAlign = TextAlign.Center), cursorBrush = SolidColor(p.ink), singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal, imeAction = ImeAction.Done), keyboardActions = KeyboardActions(onDone = { done() }))
            } else Text(buildUnit(num(value, dec), unit, 26.sp, p.ink2), Modifier.clip(InnerShape).clickable(onClickLabel = "Wpisz liczbę") { typing = true }.padding(horizontal = 8.dp), color = p.ink, style = figure(64.sp), maxLines = 1)
            IconBtn(Glyph.Plus, "Więcej", filled = true, enabled = idx(value) < n, size = 60.dp) { hap.performHapticFeedback(HapticFeedbackType.TextHandleMove); onChange(at(idx(value) + 1)) }
        }
        Spacer(Modifier.height(14.dp))
        val gap = with(LocalDensity.current) { 13.dp.toPx() }
        var pos by remember { mutableFloatStateOf(idx(value).toFloat()) }; var dragging by remember { mutableStateOf(false) }
        LaunchedEffect(value) { if (!dragging) pos = idx(value).toFloat() }
        val shown by animateFloatAsState(pos, tween(if (dragging) 0 else 140), label = "dial")
        val latest by rememberUpdatedState(onChange)
        val big = if (n >= 40) 10 else 5
        Canvas(Modifier.fillMaxWidth().height(58.dp).draggable(rememberDraggableState { d -> val old = pos.roundToInt(); pos = (pos - d / gap).coerceIn(0f, n.toFloat()); if (pos.roundToInt() != old) { hap.performHapticFeedback(HapticFeedbackType.TextHandleMove); latest(at(pos.roundToInt())) } },
            Orientation.Horizontal, onDragStarted = { dragging = true }, onDragStopped = { pos = pos.roundToInt().toFloat(); dragging = false })) {
            val cx = size.width / 2; val x0 = if (dragging) pos else shown; val span = (cx / gap).toInt() + 1
            for (i in (x0.toInt() - span).coerceAtLeast(0)..(x0.toInt() + span).coerceAtMost(n)) {
                val x = cx + (i - x0) * gap; val a = (1f - abs(x - cx) / cx).coerceIn(0f, 1f); val v10 = ((lo + i * step) / step).roundToInt(); val major = v10 % big == 0; val half = v10 % 5 == 0
                drawLine(p.ink.copy(alpha = a * (if (major) .8f else .4f)), Offset(x, 10.dp.toPx()), Offset(x, (if (major) 42 else if (half) 34 else 28).dp.toPx()), 2.dp.toPx(), StrokeCap.Round)
            }
            if (mark != null) { val x = cx + (idx(mark) - x0) * gap; if (x in 0f..size.width) drawCircle(p.ink3, 3.5.dp.toPx(), Offset(x, 52.dp.toPx())) }
            drawLine(tint, Offset(cx, 2.dp.toPx()), Offset(cx, 48.dp.toPx()), 4.dp.toPx(), StrokeCap.Round)
        }
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) { Note("od ${num(lo, dec)}"); Note("do ${num(hi, dec)}") }
    }
}

fun buildUnit(v: String, unit: String, size: androidx.compose.ui.unit.TextUnit, color: Color) = androidx.compose.ui.text.buildAnnotatedString {
    append(v); if (unit.isNotEmpty()) { val tight = unit[0] in "°%:"; if (unit == "°") append(unit) else { pushStyle(androidx.compose.ui.text.SpanStyle(fontSize = size, color = color)); append(if (tight) unit else " $unit"); pop() } } }

@Composable
fun Dot(color: Color, size: Dp = 9.dp) = Box(Modifier.size(size).clip(CircleShape).background(color))

/** Etykieta stanu wyjscia: wypelniona, gdy pracuje. */
@Composable
fun Lamp(text: String, on: Boolean, tint: Color = pal.ember) =
    Row(Modifier.clip(RoundedCornerShape(14.dp)).background(if (on) tint.copy(alpha = .18f) else pal.raised.copy(alpha = .6f)).padding(horizontal = 12.dp, vertical = 8.dp).semantics { stateDescription = if (on) "pracuje" else "stoi" }, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Dot(if (on) tint else pal.ink3.copy(alpha = .5f), 8.dp); Text(text, color = if (on) pal.ink else pal.ink2, style = T.small)
    }
