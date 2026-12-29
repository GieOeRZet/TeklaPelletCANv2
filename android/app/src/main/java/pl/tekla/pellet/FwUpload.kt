package pl.tekla.pellet

import kotlinx.coroutines.delay
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody
import okio.BufferedSink
import java.net.InetAddress
import java.net.Socket
import java.util.concurrent.TimeUnit
import javax.net.SocketFactory

/** Wgranie firmware do modulu (POST /api/ota/fw) z postepem i ponawianiem. Bez zaleznosci od Androida: testy w src/test. */
class FwInfo(val fw: String, val uptime: Long)
sealed class UpResult {
    object Ok : UpResult()
    /** Modul swiadomie odmowil: ponawianie nic nie da. */
    class Rejected(val msg: String) : UpResult()
    /** Polaczenie zerwane w trakcie: nie wiadomo, czy modul dostal calosc (rozstrzyga jego czas pracy). */
    object Broken : UpResult()
}
class FwProgress(val text: String, val pct: Int?)

object FwUpload {
    const val ATTEMPTS = 3

    /** Maly bufor gniazda: bez niego system przyjmuje duza czesc pliku od razu i procent wyprzedza to, co modul naprawde odebral. */
    private object SmallBuffer : SocketFactory() {
        private fun Socket.small() = apply { sendBufferSize = 32 * 1024 }
        override fun createSocket(): Socket = Socket().small()
        override fun createSocket(h: String, p: Int): Socket = Socket(h, p).small()
        override fun createSocket(h: String, p: Int, l: InetAddress, lp: Int): Socket = Socket(h, p, l, lp).small()
        override fun createSocket(h: InetAddress, p: Int): Socket = Socket(h, p).small()
        override fun createSocket(h: InetAddress, p: Int, l: InetAddress, lp: Int): Socket = Socket(h, p, l, lp).small()
    }

    /** Jedna proba wyslania pliku (blokujaca). Bez cichego ponawiania przez OkHttp: o powtorce decyduje install(). */
    fun post(url: String, token: String?, bin: ByteArray, timeoutS: Long = 40, onPct: (Int) -> Unit): UpResult {
        val http = OkHttpClient.Builder().socketFactory(SmallBuffer).retryOnConnectionFailure(false)
            .connectTimeout(8, TimeUnit.SECONDS).writeTimeout(timeoutS, TimeUnit.SECONDS).readTimeout(timeoutS, TimeUnit.SECONDS).build()
        val body = object : RequestBody() {
            override fun contentType() = "application/octet-stream".toMediaType()
            override fun contentLength() = bin.size.toLong()
            override fun writeTo(sink: BufferedSink) {
                var off = 0; var last = -1
                while (off < bin.size) {
                    val n = minOf(8192, bin.size - off); sink.write(bin, off, n); sink.flush(); off += n
                    val p = (off * 100L / bin.size).toInt(); if (p != last) { last = p; onPct(p) }
                }
            }
        }
        val req = Request.Builder().url(url).post(body).apply { token?.let { header("Authorization", "Bearer $it") } }.build()
        return try {
            http.newCall(req).execute().use { r ->
                val t = r.body?.string() ?: ""
                if (r.isSuccessful && t.contains("\"ok\":true")) UpResult.Ok
                else when (val code = Regex("\"code\"\\s*:\\s*\"([^\"]*)\"").find(t)?.groupValues?.get(1) ?: "") {
                    "bad_stream" -> UpResult.Broken   // modul nie doczekal sie dalszej czesci pliku
                    "bad_pack" -> UpResult.Rejected("Moduł odrzucił plik (to nie jest firmware tego modułu albo plik uszkodzony)")
                    "service_locked" -> UpResult.Rejected("Moduł nie przyjął odblokowania. Podaj hasło urządzenia jeszcze raz.")
                    "unauthorized" -> UpResult.Rejected("Moduł nie rozpoznaje tego telefonu. Sparuj go ponownie.")
                    "ota_begin" -> UpResult.Rejected("Moduł nie jest gotowy na aktualizację. Jeśli przed chwilą startował, odczekaj 2 minuty i spróbuj ponownie.")
                    else -> UpResult.Rejected("Moduł odrzucił plik (" + code.ifEmpty { "http ${r.code}" } + ")")
                }
            }
        } catch (e: java.io.IOException) { UpResult.Broken } finally { http.connectionPool.evictAll(); http.dispatcher.executorService.shutdown() }
    }

    /**
     * Calosc: wyslanie, restart, kontrola wersji; zerwane wysylanie powtarza do [ATTEMPTS] razy. null = sukces, inaczej komunikat.
     * O tym, czy modul sie zrestartowal, decyduje jego czas pracy (uptime), a nie sama wersja: serwer modulu jest jednowatkowy i po przyjeciu pliku
     * restartuje sie, zanim obsluzy kolejne zapytanie, wiec odpowiedz bez wyzerowanego czasu pracy = plik nie zostal przyjety i wolno powtorzyc.
     */
    suspend fun install(expected: String?, info: suspend () -> FwInfo?, unlock: suspend () -> String?, send: suspend (onPct: (Int) -> Unit) -> UpResult,
                        report: (FwProgress) -> Unit, stepMs: Long = 2000, waitMs: Long = 120_000, now: () -> Long = System::currentTimeMillis): String? {
        for (attempt in 1..ATTEMPTS) {
            val tag = if (attempt == 1) "" else " (próba $attempt z $ATTEMPTS)"
            report(FwProgress("Łączę się z modułem$tag…", null))
            var before: FwInfo? = null
            for (k in 0 until 10) { before = info(); if (before != null) break; delay(stepMs) }
            val b = before ?: return "Moduł nie odpowiada w sieci Wi-Fi. Sprawdź, czy telefon jest w tej samej sieci, i spróbuj ponownie."
            val at = now()
            unlock()?.let { return it }
            report(FwProgress("Wgrywam do modułu$tag", 0))
            val up = send { p -> report(if (p < 100) FwProgress("Wgrywam do modułu$tag", p) else FwProgress("Plik wysłany, moduł sprawdza obraz…", null)) }
            if (up is UpResult.Rejected) return up.msg
            report(FwProgress(if (up is UpResult.Ok) "Moduł przyjął plik i się restartuje…" else "Połączenie przerwane, sprawdzam moduł…", null))
            val end = now() + waitMs; var again = false
            while (now() < end) {
                delay(stepMs); val i = info() ?: continue
                val restarted = i.uptime + 5 < b.uptime + (now() - at) / 1000
                if (!restarted) { if (up is UpResult.Broken) { again = true; break }; continue }
                return if (expected == null || i.fw.removePrefix("v") == expected.removePrefix("v")) null
                else "Moduł działa na wersji ${i.fw} zamiast $expected (wrócił do poprzedniej po nieudanym starcie)"
            }
            if (!again) return "Moduł nie odezwał się w ciągu 2 minut po wgraniu. Sprawdź jego wersję za chwilę przyciskiem „Sprawdź aktualizacje”."
        }
        return "Wi-Fi modułu przerwało wgrywanie $ATTEMPTS razy. Moduł działa dalej na starej wersji. Spróbuj bliżej routera albo później."
    }
}
