package pl.tekla.nowa

import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Canvas
import android.view.inspector.WindowInspector
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createEmptyComposeRule
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.File

/** Kazdy ekran na danych przykladowych: otwiera sie bez bledu; z SHOTS_DIR zapisuje obraz PNG. Pelne kliki najwazniejszych czynnosci. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w412dp-h915dp-notlong-notround-any-420dpi")
class ScreensTest {
    @get:Rule val ui = createEmptyComposeRule()
    private val out = System.getProperty("shots").orEmpty()
    @Before fun clean() { Nav.reset(); Extra.reset(); Ctl.injected = emptyMap(); Ctl.injectedAbsent = emptySet(); Ctl.injectedAlarm = null; Ctl.freeze = true; Ctl.still = true }

    private fun app(theme: Int = 2, block: (ActivityScenario<MainActivity>) -> Unit) {
        ActivityScenario.launch<MainActivity>(Intent(ApplicationProvider.getApplicationContext(), MainActivity::class.java)).use { s ->
            s.onActivity { Ctl.theme = theme; Ctl.useDemo() }; settle(); block(s)
        }
    }
    private fun settle(ms: Long = 1500) { ui.mainClock.advanceTimeBy(ms); org.robolectric.shadows.ShadowLooper.idleMainLooper(ms, java.util.concurrent.TimeUnit.MILLISECONDS); ui.waitForIdle() }
    private fun shot(name: String) {
        if (out.isEmpty()) return; File(out).mkdirs()
        val views = WindowInspector.getGlobalWindowViews().filter { it.width > 0 }; val b = Bitmap.createBitmap(views.maxOf { it.width }, views.maxOf { it.height }, Bitmap.Config.ARGB_8888); val c = Canvas(b)
        ui.runOnUiThread { for (v in views) v.draw(c) }; File(out, "$name.png").outputStream().use { b.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }
    private val b get() = Ctl.source!!
    private fun v(p: String) = b.values.value[p]

    @Test fun everyScreenOpensDark() = app { for (t in Tab.entries) { ui.runOnUiThread { Nav.pick(t) }; settle(); shot("d_" + t.name.lowercase()) }; routes("d_") }
    @Test fun everyScreenOpensLight() = app(1) { for (t in Tab.entries) { ui.runOnUiThread { Nav.pick(t) }; settle(); shot("l_" + t.name.lowercase()) }; for (r in listOf("co1", "cwu", "settings")) { ui.runOnUiThread { Nav.stack.clear(); Nav.go(r) }; settle(); shot("l_$r") } }
    private fun routes(pre: String) {
        ui.runOnUiThread { BoilerAccess.unlock("7153") }
        for (r in listOf("co1", "cwu", "bufor", "solary", "magazyn", "kaskada", "settings", "config", "alarms", "stats", "info", "tables", "outputs", "module", "connect", "bluetooth", "updates", "network", "log", "internet", "app")) { ui.runOnUiThread { Nav.stack.clear(); Nav.go(r) }; settle(); shot(pre + r) }
    }
    @Test fun everySettingsListOpens() = app { for ((i, k) in Ctl.model.lists.keys.withIndex()) { ui.runOnUiThread { Nav.stack.clear(); Nav.go("set:$k") }; settle(600); if (i < 4) shot("set_$i") } }
    @Test fun sheets() = app { lateinit var bo: Boiler; ui.runOnUiThread { bo = Boiler(b, b.values.value, true, 0, emptySet(), emptyList()) }
        for ((n, f) in listOf<Pair<String, () -> Any?>>("power" to { powerSheet(bo) }, "warm" to { warmSheet(bo, 1) }, "water" to { waterSheet(bo) }, "fuel" to { fuelSheet(bo) }, "pin" to { pinSheet(1) }, "pair" to { pairSheet("192.168.1.50", "PelletCAN") })) { ui.runOnUiThread { Nav.sheet = null; f() }; settle(); shot("s_$n") } }
    @Test fun oldBoilerWithoutNewRegisters() { Ctl.injectedAbsent = setOf("0x400C", "0x372A", "0x3747", "0x372F", "0x3502", "0x3749", "0x374B", "0x374C"); app { shot("old_home"); ui.runOnUiThread { Nav.go("co1") }; settle(); shot("old_co1"); ui.runOnUiThread { Nav.stack.clear(); Nav.go("cwu") }; settle(); shot("old_cwu") } }
    @Test fun alarmOnHome() { Ctl.injectedAlarm = 139; Ctl.injected = mapOf("0x2007" to 10.0); app { settle(7000); shot("alarm_home"); ui.runOnUiThread { Nav.go("alarms") }; settle(); shot("alarm_list") } }
    @Test fun noConnectionShowsNoInventedValues() { Ctl.injectedAbsent = emptySet(); app { ui.runOnUiThread { Ctl.source = RemoteSource("127.0.0.1:9", Ctl.scope, "x", "t") }; settle(9000); settle(); ui.onNodeWithText("Brak połączenia").assertExists(); shot("offline_home"); assertNull(b.values.value["0x2001"]) } }
    @Test @Config(sdk = [34], qualifiers = "w360dp-h640dp-notlong-notround-any-320dpi", fontScale = 1.3f) fun smallPhoneBigFont() = app { for (t in Tab.entries) { ui.runOnUiThread { Nav.pick(t) }; settle(); shot("small_" + t.name.lowercase()) } }
    @Test @Config(sdk = [34], qualifiers = "w915dp-h412dp-notlong-notround-land-320dpi") fun landscape() = app { shot("land_home") }

    /** Prawdziwa sciezka HTTP w interfejsie: parowanie na atrapie, odczyt na Domu, zmiana trybu i cofniecie widoczne w module. */
    @Test fun screensOnMockModule() { val host = System.getProperty("mock").orEmpty(); org.junit.Assume.assumeTrue(host.isNotEmpty()); app {
        val p = kotlinx.coroutines.runBlocking { pairDevice(host, "demo", "ekrany").first!! }; val s = RemoteSource(host, Ctl.scope, p.token, p.id); ui.runOnUiThread { Ctl.source = s; s.start() }
        fun real(what: String, ok: () -> Boolean) { repeat(150) { if (ok()) return; Thread.sleep(100); settle(200) }; fail(what) }
        real("brak odczytu") { v("0x2001") != null }; settle(); shot("mock_home")
        val before = v("0x2064"); ui.onAllNodesWithText(if (before == 3.0) "Eko" else "Komfort")[0].performClick(); real("brak zapisu") { v("0x2064") != before }; real("brak Cofnij") { ui.onAllNodesWithText("Cofnij").fetchSemanticsNodes().isNotEmpty() }
        ui.onNodeWithText("Cofnij").performClick(); real("nie cofnieto") { v("0x2064") == before }
        for (r in listOf("co1", "cwu", "module", "alarms", "stats", "info", "set:" + Ctl.model.lists.keys.first())) { ui.runOnUiThread { Nav.stack.clear(); Nav.go(r) }; repeat(15) { Thread.sleep(100); settle(200) }; shot("mock_" + r.take(6).replace(":", "")) }; s.close()
    } }

    /** 0x404E to rozkaz kasowania alarmow: wiersz z wlasciwa nazwa, bez przelacznika, zapis dopiero po potwierdzeniu i bez "Cofnij". */
    @Test fun clearAlarmsAsksFirst() = app {
        val key = "KONFIGURACJA"; val row = cfgRow(Ctl.model.config.first { it.pid == CLEAR_ALARMS }); assertEquals("Wyczyść alarmy", rowName(row.pid, row.label, key).first)
        val before = v(CLEAR_ALARMS); ui.runOnUiThread { BoilerAccess.unlock("7153"); editSheet(row, key) }; settle(); ui.onNodeWithText("Wyczyścić alarmy?").assertExists(); assertEquals(before, v(CLEAR_ALARMS)); shot("s_clear_alarms")
        ui.onNodeWithText("Anuluj").performClick(); settle(); assertEquals(before, v(CLEAR_ALARMS)); assertNull(Nav.sheet)
        ui.runOnUiThread { editSheet(row, key) }; settle(); ui.onNodeWithText("Wyczyść").performClick(); settle(); assertEquals(1.0, v(CLEAR_ALARMS)!!, 1e-9); ui.onNodeWithText("Cofnij").assertDoesNotExist()
    }

    @Test fun tabsAndBackWork() = app { ui.onNodeWithText("Więcej").performClick(); settle(); ui.onNodeWithText("Nastawy kotła").performClick(); settle(); assertEquals("settings", Nav.stack.last()); ui.onNodeWithContentDescription("Wstecz").performClick(); settle(); assertTrue(Nav.stack.isEmpty()) }
    @Test fun modeChangeWritesAndUndoRestores() = app {
        val before = v("0x2064"); val label = if (before == 3.0) "Eko" else "Komfort"
        ui.onAllNodesWithText(label)[0].performClick(); settle(); val now = v("0x2064"); assertNotEquals(before, now)
        ui.onNodeWithText("Cofnij").performClick(); settle(); assertEquals(before, v("0x2064"))
    }
}
