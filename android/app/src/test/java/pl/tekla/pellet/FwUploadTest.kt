package pl.tekla.pellet

import kotlinx.coroutines.runBlocking
import org.junit.After
import org.junit.Assert.*
import org.junit.Test
import java.io.InputStream
import java.net.ServerSocket
import java.net.Socket
import kotlin.concurrent.thread

/** Udawany modul na prawdziwym gniezdzie: jednowatkowy, czyta plik i odpowiada jak esp/main/ota.cpp. */
class FwUploadTest {
    private val bin = ByteArray(1_490_000) { it.toByte() }.also { it[0] = 0xE9.toByte() }
    private val srv = ServerSocket(0); private var fw = "0.5.56"; private var boot = System.currentTimeMillis() - 1000_000L
    private var posts = 0; private val seen = ArrayList<FwProgress>()
    @After fun stop() = srv.close()

    /** [onPost] dostaje numer proby i gniazdo po naglowkach; zwraca odpowiedz albo null (zerwanie). */
    private fun serve(onPost: (Int, InputStream) -> String?) = thread(isDaemon = true) {
        try { while (true) srv.accept().use { s: Socket ->
            val i = s.getInputStream(); val h = StringBuilder(); while (!h.endsWith("\r\n\r\n")) { val c = i.read(); if (c < 0) break; h.append(c.toChar()) }
            onPost(++posts, i)?.let { b -> val st = if (b.contains("true")) "200 OK" else "400 Bad Request"; s.getOutputStream().write("HTTP/1.1 $st\r\nContent-Length: ${b.length}\r\nConnection: close\r\n\r\n$b".toByteArray()) }
        } } catch (_: java.io.IOException) {}
    }
    private fun InputStream.take(n: Int): Boolean { val b = ByteArray(16384); var got = 0; while (got < n) { val k = read(b, 0, minOf(b.size, n - got)); if (k < 0) return false; got += k }; return true }
    private fun accept(i: InputStream, v: String): String { assertTrue(i.take(bin.size)); fw = v; boot = System.currentTimeMillis(); return "{\"ok\":true,\"reboot\":true}" }
    private fun run(expected: String?) = runBlocking {
        FwUpload.install(expected, { FwInfo(fw, (System.currentTimeMillis() - boot) / 1000) }, { null }, { p -> FwUpload.post("http://127.0.0.1:${srv.localPort}/api/ota/fw", "t", bin, 5, p) }, { synchronized(seen) { seen.add(it) } }, stepMs = 20, waitMs = 1500)
    }

    @Test fun sukcesZProcentami() { serve { _, i -> accept(i, "0.5.57") }; assertNull(run("0.5.57")); assertEquals(1, posts); val p = seen.mapNotNull { it.pct }; assertTrue(p.size > 50); assertEquals(p.sorted(), p) }
    @Test fun zerwanieJestPowtarzane() { serve { n, i -> if (n == 1) { i.take(300_000); null } else accept(i, "0.5.57") }; assertNull(run("0.5.57")); assertEquals(2, posts); assertTrue(seen.any { it.text.contains("próba 2 z 3") }) }
    @Test fun trzyZerwaniaDajaKomunikat() { serve { _, i -> i.take(100_000); null }; assertTrue(run("0.5.57")!!.contains("przerwało wgrywanie 3 razy")); assertEquals(3, posts) }
    @Test fun zgubionaOdpowiedzToNieBlad() { serve { _, i -> accept(i, "0.5.57"); null }; assertNull(run("0.5.57")); assertEquals(1, posts) }
    @Test fun zlyPlikBezPonawiania() { serve { _, i -> i.take(bin.size); "{\"ok\":false,\"code\":\"bad_pack\"}" }; assertTrue(run("0.5.57")!!.contains("odrzucił plik")); assertEquals(1, posts) }
    @Test fun powrotDoStarejWersji() { serve { _, i -> accept(i, "0.5.56") }; assertTrue(run("0.5.57")!!.contains("0.5.56 zamiast 0.5.57")) }
    @Test fun taSamaWersjaWymagaRestartu() { serve { _, i -> i.take(100_000); null }; assertNotNull(run("0.5.56")); assertEquals(3, posts) }
}
