package pl.tekla.nowa

import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.PI
import kotlin.math.sin

/** Przekroj domu z zywym stanem instalacji. Rury plyna tylko wtedy, gdy pracuje dana pompa, plomien i dym - tylko gdy pracuje palnik. */
@Composable
fun House(height: Dp, modifier: Modifier = Modifier) {
    val b = boiler; val p = pal
    val n = b.circuits; val water = b.hasWater; val buffer = b.on("0x2107"); val solar = b.on("0x2108")
    val st = b.i("0x2007") ?: 0; val fire = st in 1..5 || st == 8
    val tBoiler = b.n("0x2001"); val tWater = b.n("0x2110"); val pw = ((b.n("0x4005") ?: 0.0) / 100).toFloat().coerceIn(0f, 1f)
    val coOn = (1..n).map { b.on(co("0x2299", it)) }; val waterOn = water && b.on("0x2278"); val circOn = water && b.on("0x3749"); val solarOn = solar && b.on("0x311C"); val feeding = b.on("0x2251")
    val cap = (b.n("0x3600") ?: 0.0).let { if (it > 0) it else 135.0 }; val fuel = b.n("0x3601"); val reserve = fuel != null && FuelRe.reserve(b.n("0x3602"), fuel, b.n("0x3603"))
    val moving = fire || st in 6..7 || coOn.any { it } || waterOn || circOn || solarOn
    val t = if (moving && !Ctl.still) { val tr = rememberInfiniteTransition(label = "dom"); tr.animateFloat(0f, 1f, infiniteRepeatable(tween(4000, easing = LinearEasing), RepeatMode.Restart), label = "faza") } else remember { mutableFloatStateOf(.3f) }

    BoxWithConstraints(modifier.fillMaxWidth().height(height)) {
        val W = maxWidth; val H = maxHeight
        // uklad we wspolrzednych wzglednych (0..1)
        val ground = .575f; val eave = .275f; val wallL = .06f; val wallR = .94f; val floor = .955f; val main = ground + .035f
        val xs = Slots(buffer, water)
        val roomW = (if (water) .70f else wallR - wallL - .02f) / maxOf(n, 1)
        fun rx(i: Int) = wallL + .02f + roomW * i
        Canvas(Modifier.fillMaxSize()) {
            val w = size.width; val h = size.height; fun pt(x: Float, y: Float) = Offset(x * w, y * h); val dp = 1.dp.toPx(); val f = t.value
            // ziemia
            drawRoundRect(p.earth, pt(0f, ground), Size(w, h * (1 - ground)), CornerRadius(26 * dp))
            drawRect(p.earth, pt(0f, ground), Size(w, 30 * dp))
            // komin i dym
            val chX = .235f
            drawRect(p.line, pt(chX, .06f), Size(.055f * w, .2f * h))
            if (fire || st in 6..7) for (k in 0..2) { val q = (f + k / 3f) % 1f; drawCircle(p.ink3.copy(alpha = .28f * (1 - q)), (4 + 9 * q) * dp, Offset((chX + .0275f) * w + sin(q * 5 + k).toFloat() * 5 * dp + q * 16 * dp, .05f * h - q * 24 * dp + 10 * dp)) }
            // bryla domu: poddasze i parter
            val body = Path().apply { moveTo(wallL * w, eave * h); lineTo(.5f * w, .03f * h); lineTo(wallR * w, eave * h); lineTo(wallR * w, ground * h); lineTo(wallL * w, ground * h); close() }
            drawPath(body, p.room)
            val anyHeat = coOn.any { it }
            if (anyHeat) clipPath(body) { drawRect(Brush.verticalGradient(listOf(Color.Transparent, p.ember.copy(alpha = if (p.dark) .16f else .12f)), .1f * h, ground * h)) }
            // piwnica
            drawRoundRect(p.cellar, pt(wallL, ground), Size((wallR - wallL) * w, (floor - ground) * h), CornerRadius(12 * dp))
            drawRect(p.cellar, pt(wallL, ground), Size((wallR - wallL) * w, 20 * dp))
            // dach i strop
            val roof = Path().apply { moveTo((wallL - .045f) * w, (eave + .024f) * h); lineTo(.5f * w, .022f * h); lineTo((wallR + .045f) * w, (eave + .024f) * h) }
            drawPath(roof, p.ink3, style = Stroke(5 * dp, cap = StrokeCap.Round, join = StrokeJoin.Round))
            drawLine(p.ink3.copy(alpha = .8f), pt(0f, ground), pt(1f, ground), 3 * dp)
            if (solar) { val a = pt(.60f, .075f); val z = pt(.80f, .185f); drawLine(p.water, a, z, 9 * dp); for (k in 1..3) { val q = k / 4f; drawLine(p.bg, Offset(a.x + (z.x - a.x) * q, a.y + (z.y - a.y) * q - 5 * dp), Offset(a.x + (z.x - a.x) * q, a.y + (z.y - a.y) * q + 5 * dp), 1.5f * dp) } }

            // rury
            val bx = xs.boiler; val hot = p.heat(tBoiler); val cold = p.line
            fun pipe(pts: List<Offset>, on: Boolean, c: Color) {
                val path = Path().apply { moveTo(pts[0].x, pts[0].y); for (q in pts.drop(1)) lineTo(q.x, q.y) }
                val s = Stroke(6 * dp, cap = StrokeCap.Round, join = StrokeJoin.Round, pathEffect = PathEffect.cornerPathEffect(9 * dp))
                drawPath(path, if (on) c else cold, style = s)
                if (on) drawPath(path, p.room.copy(alpha = .75f), style = Stroke(2.2f * dp, cap = StrokeCap.Round, pathEffect = PathEffect.chainPathEffect(PathEffect.dashPathEffect(floatArrayOf(5 * dp, 15 * dp), -f * 80 * dp), PathEffect.cornerPathEffect(9 * dp))))
            }
            val top = pt(bx, .69f); val mainY = main * h
            for (i in n - 1 downTo 0) { val x = (rx(i) + .075f) * w; pipe(listOf(top, Offset(bx * w, mainY), Offset(x, mainY), Offset(x, (ground - .035f) * h)), coOn[i], hot) }
            if (water) {
                val tx = xs.tank * w; pipe(listOf(top, Offset(bx * w, mainY + 9 * dp), Offset(tx, mainY + 9 * dp), Offset(tx, .70f * h)), waterOn, hot)
                val kx = (xs.tank + .065f) * w; val ky = (ground - .15f) * h
                pipe(listOf(Offset(kx, .72f * h), Offset(kx, ky), Offset(kx - 16 * dp, ky), Offset(kx - 16 * dp, ky + 9 * dp)), circOn, p.water)
                drawCircle(p.water.copy(alpha = .9f), 2.6f * dp, Offset(kx - 16 * dp, ky + 19 * dp))
            }
            if (solar && water) pipe(listOf(pt(.80f, .19f), pt(.905f, .245f), pt(.905f, .73f)), solarOn, p.ember)
            // grzejniki
            for (i in 0 until n) radiator(Offset((rx(i) + .02f) * w, (ground - .15f) * h), Size(.115f * w, .115f * h), if (coOn[i]) p.heat(b.n(co("0x4001", i + 1)) ?: tBoiler) else p.ink3.copy(alpha = .55f), dp)
            // zasobnik peletu z prawdziwym poziomem
            hopper(Rect(xs.hopper * w, .665f * h, (xs.hopper + .135f) * w, .925f * h), if (fuel == null) 0f else (fuel / cap).toFloat().coerceIn(0f, 1f), if (reserve) p.bad else Color(0xFFC9A06A), p, dp)
            val a0 = Offset((xs.hopper + .0675f) * w, .925f * h); val a1 = Offset((bx - .085f) * w, .875f * h)
            drawLine(p.line, a0, a1, 7 * dp, StrokeCap.Round)
            if (feeding) for (k in 0..3) { val q = (f * 2 + k / 4f) % 1f; drawCircle(Color(0xFFE0BC85), 2.3f * dp, Offset(a0.x + (a1.x - a0.x) * q, a0.y + (a1.y - a0.y) * q)) }
            // kociol
            val br = Rect((bx - .1f) * w, .68f * h, (bx + .1f) * w, .945f * h)
            drawRoundRect(p.raised, br.topLeft, br.size, CornerRadius(12 * dp)); drawRoundRect(hot, br.topLeft, br.size, CornerRadius(12 * dp), style = Stroke(2.5f * dp))
            val win = Rect(br.left + .035f * w, br.top + br.height * .47f, br.right - .035f * w, br.bottom - 7 * dp)
            drawRoundRect(p.bg, win.topLeft, win.size, CornerRadius(8 * dp))
            if (fire) flame(win, if (st in 3..5) .55f + .45f * pw else .4f, f, p, dp) else if (st == 6) drawRoundRect(p.ember.copy(alpha = .55f), Offset(win.left + 6 * dp, win.bottom - 6 * dp), Size(win.width - 12 * dp, 3.5f * dp), CornerRadius(3 * dp))
            if (buffer) tank(Rect((xs.buffer - .062f) * w, .69f * h, (xs.buffer + .062f) * w, .945f * h), p.heat(b.n("0x2112")), p.heat(b.n("0x2113")), 1f, p, dp)
            if (water) tank(Rect((xs.tank - .095f) * w, .70f * h, (xs.tank + .095f) * w, .945f * h), p.water, p.water.copy(alpha = .55f), 1f, p, dp)
        }

        // podpisy i pola dotyku
        @Composable fun spot(x: Float, y: Float, w: Float, h: Float, desc: String, go: () -> Unit, align: Alignment = Alignment.Center, content: @Composable BoxScope.() -> Unit) =
            Box(Modifier.offset(W * x, H * y).size(W * w, H * h).clip(RoundedCornerShape(14.dp)).clickable(role = Role.Button) { go() }.semantics { contentDescription = desc }, contentAlignment = align, content = content)
        val outT = b.n("0x215F")
        if (outT != null && !(b.n("0x3505") == 0.0)) Column(Modifier.offset(0.dp, 2.dp).widthIn(max = W * .3f)) { Text("${num(outT, 1)}°", color = pal.ink, style = figure(23.sp)); Text(if (b.on("0x3729")) "na dworze, lato" else "na dworze", color = pal.ink2, style = T.tiny) }
        for (i in 0 until n) {
            val temp = b.n(co("0x4001", i + 1)); val room = if (hasRoomSensor(i + 1, b.get)) b.n(co("0x2016", i + 1)) else null
            spot(rx(i), eave + .02f, roomW, ground - eave - .02f, "${b.circuitName(i + 1)}, ${if (room != null) "w pokoju ${num(room, 1)}" else "woda ${num(temp)}"} stopni", { Nav.go("co${i + 1}") }, Alignment.CenterStart) {
                Column(Modifier.padding(start = W * (if (n <= 2) .155f else .02f)).offset(y = if (n <= 2) 0.dp else (-14).dp)) {
                    Text(if (room != null) "${num(room, 1)}°" else "${num(temp)}°", color = pal.ink, style = figure(if (n <= 2) 30.sp else 21.sp), maxLines = 1)
                    if (n <= 2) Text(if (room != null) "w pokoju, woda ${num(temp)}°" else if (n == 1) "woda w grzejnikach" else b.circuitName(i + 1), color = pal.ink2, style = T.tiny, maxLines = 2)
                }
            }
        }
        spot(xs.hopper - .02f, .60f, .17f, .37f, "Zasobnik peletu, ${num(fuel)} kilogramów", { fuelSheet(b) }) { Text(if (fuel == null) "–" else num(fuel), Modifier.offset(y = 2.dp), color = if (pal.dark) Color(0xFF1B1206) else Color(0xFF2A1C08), style = figure(18.sp, androidx.compose.ui.text.font.FontWeight.SemiBold)) }
        spot(xs.boiler - .1f, .66f, .2f, .3f, "Kocioł ${num(tBoiler)} stopni", { Nav.pick(Tab.BOILER) }, Alignment.TopCenter) { Text("${num(tBoiler)}°", Modifier.padding(top = H * .035f), color = pal.ink, style = figure(25.sp, androidx.compose.ui.text.font.FontWeight.SemiBold)) }
        if (buffer) spot(xs.buffer - .07f, .66f, .14f, .3f, "Bufor", { Nav.go("bufor") }) { Column(horizontalAlignment = Alignment.CenterHorizontally) { val c = if (pal.dark) Color(0xFF0D191D) else Color.White; Text("${num(b.n("0x2112"))}°", color = c, style = figure(16.sp)); Spacer(Modifier.height(H * .06f)); Text("${num(b.n("0x2113"))}°", color = c, style = figure(16.sp)) } }
        if (water) spot(xs.tank - .1f, .66f, .2f, .3f, "Ciepła woda ${num(tWater)} stopni", { Nav.go("cwu") }) { Text("${num(tWater)}°", Modifier.padding(top = H * .02f), color = if (pal.dark) Color(0xFF06222E) else Color.White, style = figure(25.sp, androidx.compose.ui.text.font.FontWeight.SemiBold), textAlign = TextAlign.Center) }
        if (solar) Box(Modifier.offset(W * .80f, 0.dp).width(W * .2f).clip(RoundedCornerShape(12.dp)).clickable { Nav.go("solary") }.padding(4.dp), contentAlignment = Alignment.TopEnd) { Column(horizontalAlignment = Alignment.End) { Text("${num(b.n("0x2109"))}°", color = pal.ink, style = figure(20.sp)); Text("kolektor", color = pal.ink2, style = T.tiny) } }
    }
}

private class Slots(buffer: Boolean, water: Boolean) { val hopper = .095f; val boiler = if (buffer) .40f else if (water) .45f else .55f; val buffer = .60f; val tank = .81f }

private fun DrawScope.radiator(o: Offset, s: Size, c: Color, dp: Float) {
    val n = 5; val gap = 2.5f * dp; val fw = (s.width - gap * (n - 1)) / n
    drawLine(c.copy(alpha = c.alpha * .7f), Offset(o.x, o.y + 7 * dp), Offset(o.x + s.width, o.y + 7 * dp), 2.5f * dp); drawLine(c.copy(alpha = c.alpha * .7f), Offset(o.x, o.y + s.height - 7 * dp), Offset(o.x + s.width, o.y + s.height - 7 * dp), 2.5f * dp)
    for (i in 0 until n) drawRoundRect(c, Offset(o.x + i * (fw + gap), o.y), Size(fw, s.height), CornerRadius(fw / 2))
}
private fun DrawScope.hopper(r: Rect, level: Float, pellet: Color, p: Palette, dp: Float) {
    val neck = r.width * .3f; val shoulder = r.top + r.height * .62f
    val path = Path().apply { moveTo(r.left, r.top + 5 * dp); quadraticTo(r.left, r.top, r.left + 5 * dp, r.top); lineTo(r.right - 5 * dp, r.top); quadraticTo(r.right, r.top, r.right, r.top + 5 * dp); lineTo(r.right, shoulder); lineTo(r.center.x + neck / 2, r.bottom); lineTo(r.center.x - neck / 2, r.bottom); lineTo(r.left, shoulder); close() }
    drawPath(path, p.raised)
    clipPath(path) { val y = r.bottom - r.height * level; drawRect(pellet, Offset(r.left, y), Size(r.width, r.bottom - y))
        val s = 7 * dp; var row = 0; var yy = y + 5 * dp; while (yy < r.bottom) { var x = r.left + (if (row % 2 == 0) 3 * dp else 6.5f * dp); while (x < r.right) { drawLine(Color.Black.copy(alpha = .16f), Offset(x, yy), Offset(x + 3 * dp, yy + (if (row % 3 == 0) 1.2f else -1f) * dp), 1.6f * dp, StrokeCap.Round); x += s }; yy += 5 * dp; row++ } }
    drawPath(path, if (level < .02f) p.line else pellet, style = Stroke(2 * dp, join = StrokeJoin.Round))
}
private fun DrawScope.tank(r: Rect, top: Color, bottom: Color, fill: Float, p: Palette, dp: Float) {
    val rr = RoundRect(r, CornerRadius(r.width * .34f)); val path = Path().apply { addRoundRect(rr) }
    drawPath(path, p.raised); clipPath(path) { drawRect(Brush.verticalGradient(listOf(top, bottom), r.top, r.bottom), Offset(r.left, r.bottom - r.height * fill), Size(r.width, r.height * fill)) }
    drawPath(path, top, style = Stroke(2 * dp))
}
fun DrawScope.flame(box: Rect, power: Float, f: Float, p: Palette, dp: Float) {
    fun tongue(cx: Float, hgt: Float, wid: Float, sway: Float, c: Color) {
        val b = box.bottom - 2 * dp; val tip = Offset(cx + sway, b - hgt)
        drawPath(Path().apply { moveTo(cx - wid / 2, b); cubicTo(cx - wid * .75f, b - hgt * .45f, cx - wid * .1f, b - hgt * .55f, tip.x, tip.y); cubicTo(cx + wid * .15f, b - hgt * .6f, cx + wid * .8f, b - hgt * .4f, cx + wid / 2, b); close() }, c)
    }
    val s = (sin(f * 2 * PI * 6) * 1.6).toFloat() * dp; val s2 = (sin(f * 2 * PI * 9 + 1) * 1.3).toFloat() * dp; val H = box.height * .95f * power; val c = box.center.x; val w = box.width
    clipPath(Path().apply { addRoundRect(RoundRect(box, CornerRadius(8 * dp))) }) {
        tongue(c - w * .2f, H * .72f, w * .3f, s2, p.ember.copy(alpha = .75f)); tongue(c + w * .21f, H * .66f, w * .3f, -s, p.ember.copy(alpha = .75f)); tongue(c, H, w * .42f, s, p.ember); tongue(c, H * .52f, w * .22f, s2, Color(0xFFFFD27A))
    }
}
