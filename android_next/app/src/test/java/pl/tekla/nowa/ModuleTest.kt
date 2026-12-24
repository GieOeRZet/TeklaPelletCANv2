package pl.tekla.nowa

import androidx.test.core.app.ApplicationProvider
import kotlinx.coroutines.*
import org.junit.Assert.*
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/** Parowanie, odczyt i zapis przez prawdziwe HTTP na serwerze-atrapie (tools/mock, MOCK_URL=127.0.0.1:8099). Bez atrapy test jest pomijany. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class ModuleTest {
    private val host = System.getProperty("mock").orEmpty()
    @Test fun pairReadWrite() {
        assumeTrue(host.isNotEmpty()); val c = ApplicationProvider.getApplicationContext<android.app.Application>(); Ctl.ctx = c; Ctl.model = AppModel(c); val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
        runBlocking {
            assertNull(pairDevice(host, "zle-haslo", "test").first)
            val (p, e) = pairDevice(host, "demo", "test"); assertNull(e); assertNotNull(p)
            val s = RemoteSource(host, scope, p!!.token, p.id); s.start()
            withTimeout(10_000) { while (s.values.value["0x2001"] == null) delay(100) }; assertTrue(s.connected.value)
            assertNull(s.write("0x2064", 1.0)); assertEquals(1.0, s.read(listOf("0x2064"))["0x2064"]!!, 1e-9); assertNull(s.write("0x2064", 3.0))
            assertNotNull(s.alarms()); assertTrue(s.diag().isNotEmpty())
            assertNotNull(s.serviceUnlock("zle")); assertNull(s.serviceUnlock("demo")); assertTrue(s.clients().isNotEmpty()); s.close()
        }
        scope.cancel()
    }
}
