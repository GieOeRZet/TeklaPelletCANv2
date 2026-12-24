package pl.tekla.nowa

import org.junit.Assert.*
import org.junit.Test
import java.io.File
import java.util.Calendar

class StoryTest {
    private val model by lazy { val r = File("../.."); AppModel(File(r, "ui/gen/app.json").readText(), File(r, "ui/gen/model.min.json").readText(), File(r, "data/presety_modeli.json").readText()) }
    private fun g(vararg v: Pair<String, Double>): Get = v.toMap().let { m -> { p: String -> m[p] } }

    @Test fun curveInterpolatesAndExtrapolates() {
        val p = listOf(-20 to 60.0, -10 to 55.0, 0 to 45.0, 10 to 30.0)
        assertEquals(50.0, Curve.at(-5.0, p), 1e-9); assertEquals(45.0, Curve.at(0.0, p), 1e-9); assertEquals(62.5, Curve.at(-25.0, p), 1e-9); assertEquals(22.5, Curve.at(15.0, p), 1e-9)
        assertEquals(52.5, Curve.at(-10.0, listOf(-20 to 60.0, 0 to 45.0)), 1e-9)   // starszy sterownik bez punktu -10
    }
    @Test fun curveShiftStaysInLimits() = assertEquals(listOf(80.0, 20.0), Curve.shift(listOf(-20 to 79.0, 10 to 20.0), 3).map { it.second }.let { listOf(it[0], Curve.shift(listOf(10 to 21.0), -3)[0].second) })
    @Test fun whatControlsHeat() {
        assertEquals(HeatBy.ROOM, heatBy(1, g("0x22A1" to 1.0, "0x2142" to 0.0))); assertEquals(HeatBy.MANUAL, heatBy(1, g("0x22A1" to 0.0, "0x2142" to 0.0)))
        assertEquals(HeatBy.CURVE, heatBy(1, g("0x22A1" to 4.0, "0x2142" to 1.0))); assertEquals(HeatBy.ROOM, heatBy(2, g("0x22A1" to 0.0, "0x22A2" to 2.0)))
    }
    @Test fun planRangesAndUntil() {
        val m = (6 until 22).sumOf { 1 shl it }; val week = List(7) { m }
        assertEquals("Komfort 6:00–22:00", Plan.text(m)); assertEquals("Eko cały dzień", Plan.text(0)); assertEquals("Komfort cały dzień", Plan.text(0xFFFFFF))
        assertEquals("do 22:00", Plan.untilText(week, 0, 12)); assertEquals("do jutra 6:00", Plan.untilText(week, 6, 23)); assertNull(Plan.untilText(List(7) { 0 }, 3, 3))
        assertEquals("do środy 6:00", Plan.untilText(listOf(0, 0, m, 0, 0, 0, 0), 0, 5))
    }
    @Test fun fuelForecast() {
        val h = 3600_000L; assertNull(Fuel.perDay(listOf(0L to 0.0, 6 * h to 5.0))); assertEquals(20.0, Fuel.perDay(listOf(0L to 100.0, 24 * h to 120.0))!!, 1e-9)
        assertEquals(5.0, Fuel.daysLeft(110.0, 10.0, 20.0)!!, 1e-9); assertEquals(1, Fuel.keep(listOf(0L to 100.0), h, 50.0).size); assertEquals(1, Fuel.keep(listOf(0L to 100.0), 60_000L, 101.0).size)
    }
    @Test fun storySaysOnlyWhatIsRead() {
        assertEquals("Brak połączenia", story(g(), false).title); assertEquals("Czytam dane z kotła", story(g(), true).title)
        assertEquals("Grzeje dom i wodę", story(g("0x2007" to 5.0, "0x2001" to 58.0, "0x2299" to 1.0, "0x2106" to 1.0, "0x2278" to 1.0, "0x2005" to 1.0), true).title)
        assertEquals("Kocioł wyłączony", story(g("0x2007" to 0.0, "0x2001" to 30.0, "0x2005" to 0.0), true).title); assertEquals(Tone.BAD, story(g("0x2007" to 10.0, "0x2001" to 30.0), true).tone)
    }
    @Test fun unitsAndSearch() {
        assertEquals("Histereza" to "°C", splitUnit("Histereza [C]")); assertEquals("5 kg", unitText("5", "kg")); assertEquals("5%", unitText("5", "%")); assertEquals("−4,5", num(-4.5, 1)); assertEquals("–", num(null))
        assertTrue(matches("dozowanie zar", "Dozowanie żaru")); assertFalse(matches("", "x"))
    }
    @Test fun boilerClockText() {
        val now = Calendar.getInstance().apply { set(2026, Calendar.DECEMBER, 24, 12, 0) }; fun ts(d: Int, h: Int) = Calendar.getInstance(java.util.TimeZone.getTimeZone("UTC")).run { clear(); set(2026, Calendar.DECEMBER, d, h, 5); timeInMillis / 1000 }
        assertEquals("dziś 6:05", boilerTime(ts(24, 6), now)); assertEquals("wczoraj 6:05", boilerTime(ts(23, 6), now)); assertEquals("2.12, 6:05", boilerTime(ts(2, 6), now)); assertNull(boilerTime(0, now))
    }
    @Test fun modelLoadsAndEveryDescribedRowExists() {
        assertTrue(model.lists.size > 10); val pids = model.lists.values.flatten().mapNotNull { it.pid }.toSet() + model.config.map { it.pid }
        val lost = HELP.keys.filter { it !in pids }; assertTrue("opisy bez nastawy: $lost", lost.isEmpty())
    }
    @Test fun factoryValuesInsideLimits() {
        for (r in model.lists.values.flatten()) for (code in listOf(null, 180)) { val sc = model.scale(r.pid ?: continue); val f = model.factory(r, code)?.first ?: continue; if (r.max > r.min) assertTrue("${r.label} $f ${r.min}..${r.max} kod $code", f in r.min * sc..r.max * sc) }
    }
    @Test fun feedTables() {
        val d = parseTables(File("../../data/tabele_nastaw.json").readText()); val m = d.groups[0].second[0]
        assertEquals(m.time.first(), feedTime(m, m.kgh.first()).first, 1e-9); assertTrue(feedTime(m, m.kgh.last() + 5).second); val mid = (m.kgh[0] + m.kgh[1]) / 2; assertEquals((m.time[0] + m.time[1]) / 2, feedTime(m, mid).first, 1e-6)
        for ((_, p) in d.codes) if (p.second != null) assertTrue(p.second!!, d.groups.any { g -> g.second.any { it.name == p.second } })
    }
}
