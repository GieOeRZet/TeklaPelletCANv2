package pl.tekla.pellet

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

// Wiersze-wykresy list NASTAW (RE; jak karty HA): Kociol idx 3 "Wentylator wspomagajacy [%]" (exh. fan char. 1..5) i Palnik idx 5 "Moc dmuchawy modulacja [%]" (blower char. 1..5 = krzywa modulacji dmuchawy,
// HARD: raw-BIN trace MULTIPASS-15 A2: wykres 0x48520, punkty 0x4A..0x4E -> palnik.blower_char_1..5; w emulatorze panelu okno sie nie otwiera, wlaczone decyzja wlasciciela 2026-12-09).
// 5 punktow przy mocy kotla 20/40/60/80/100 %; wartosc 0..100, zapis zmienionych PID-ow dopiero po OK (token z zapisem).
class ChartDef(val label: String, val level: Int, val pids: List<String>)
val CHART_ROWS: Map<String, Map<Int, ChartDef>> = mapOf(
    "0x00|KOCIOL|inst1" to mapOf(3 to ChartDef("Wentylator wspomagający [%]", 1, listOf("palnik.exh_fan_char_1", "palnik.exh_fan_char_2", "palnik.exh_fan_char_3", "palnik.exh_fan_char_4", "palnik.exh_fan_char_5"))),
    "0x0A|PALNIK|inst1" to mapOf(5 to ChartDef("Moc dmuchawy modulacja [%]", 1, listOf("palnik.blower_char_1", "palnik.blower_char_2", "palnik.blower_char_3", "palnik.blower_char_4", "palnik.blower_char_5"))),
)

@Composable
fun ChartDialog(ui: Ui, d: Dlg.Chart, close: () -> Unit) {
    val scope = rememberCoroutineScope()
    var v by remember { mutableStateOf<List<Double?>>(List(d.pids.size) { null }) }; var v0 by remember { mutableStateOf<List<Double?>>(List(d.pids.size) { null }) }; var sel by remember { mutableIntStateOf(0) }
    LaunchedEffect(Unit) { var tries = 0; while (v.any { it == null } && tries < 4) { val r = try { ui.src.read(d.pids) } catch (e: Exception) { emptyMap() }; val nv = d.pids.map { r[it] }; if (nv.all { it != null }) { v = nv; v0 = nv; break }; kotlinx.coroutines.delay(1500); tries++ } }
    val acc = Acc; val txt = Txt; val mut = Mut; val ln = Line
    AlertDialog(onDismissRequest = close, title = { Text(d.label) }, text = {
        Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.fillMaxWidth()) {
            Canvas(Modifier.fillMaxWidth().height(170.dp).pointerInput(Unit) { detectTapGestures { o -> val step = size.width / d.pids.size; sel = (o.x / step).toInt().coerceIn(0, d.pids.size - 1) } }) {
                val n = d.pids.size; val stepX = size.width / n; val top = 24f; val bot = size.height - 28f; val X = { i: Int -> stepX * (i + 0.5f) }; val Y = { x: Double -> bot - (bot - top) * (x.toFloat() / 100f) }
                drawLine(ln, Offset(0f, bot), Offset(size.width, bot), 1.5f)
                val p = android.graphics.Paint().apply { isAntiAlias = true; textAlign = android.graphics.Paint.Align.CENTER; textSize = 12.sp.toPx() }
                for (i in 0 until n) { p.color = mut.toArgb(); drawContext.canvas.nativeCanvas.drawText("${20 * (i + 1)} %", X(i), size.height - 6f, p) }
                if (v.all { it != null }) {
                    for (i in 0 until n - 1) drawLine(acc, Offset(X(i), Y(v[i]!!)), Offset(X(i + 1), Y(v[i + 1]!!)), 5f)
                    for (i in 0 until n) { val c = Offset(X(i), Y(v[i]!!)); drawCircle(if (i == sel) acc else Color.Transparent, if (i == sel) 14f else 11f, c); drawCircle(acc, if (i == sel) 14f else 11f, c, style = Stroke(4f))
                        p.color = txt.toArgb(); p.isFakeBoldText = i == sel; drawContext.canvas.nativeCanvas.drawText(Math.round(v[i]!!).toString(), c.x, c.y - 22f, p) }
                }
            }
            if (v.any { it == null }) Text("Odczyt z kotła…", color = mut, fontSize = 12.sp)
            Row(Modifier.fillMaxWidth().padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                for ((lbl, dv) in listOf("−" to -1.0, "+" to 1.0)) OutlinedButton({ val x = v.getOrNull(sel) ?: return@OutlinedButton; v = v.toMutableList().also { it[sel] = (Math.round(x) + dv).coerceIn(0.0, 100.0) } }, Modifier.weight(1f)) { Text(lbl, fontSize = 20.sp) }
            }
        }
    }, confirmButton = { TextButton({
        if (!ui.full) { ui.toast("Zapis wymaga tokenu z uprawnieniem zapisu"); close() }
        else scope.launch { var fail: String? = null; for (i in d.pids.indices) { val x = v[i]; if (x == null || x == v0[i]) continue; fail = ui.src.write(d.pids[i], x); if (fail != null) break }
            if (fail == null) { ui.toast("Zapisano"); close() } else ui.toast(fail) } }) { Text("OK") } }, dismissButton = { TextButton(close) { Text("Anuluj") } })
}
