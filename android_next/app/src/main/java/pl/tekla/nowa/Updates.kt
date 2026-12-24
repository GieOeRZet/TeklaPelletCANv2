package pl.tekla.nowa

import android.content.Intent
import android.net.Uri
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject
import java.util.concurrent.TimeUnit

/** Sprawdzanie nowych wydan (GitHub Releases): aplikacja Android i firmware modulu. Wydanie = tag vX.Y.Z; zalaczniki: TeklaPellet.apk, tekla_pellet.bin, latest.json. */
object Updates {
    const val REPO = "GieOeRZet/TeklaPelletDROIDv2"   // wydania aplikacji; ta aplikacja ma wlasne przedwydania z tagiem nowa-X.Y.Z (stara je pomija)
    const val FW_REPO = "GieOeRZet/TeklaPelletCANv2_flash"   // wydania firmware modulu (tekla_pellet.bin)
    const val RELEASES_PAGE = "https://github.com/$REPO/releases"
    data class Release(val version: String, val apkUrl: String?, val page: String, val notes: String = "")
    private val http = OkHttpClient.Builder().connectTimeout(8, TimeUnit.SECONDS).readTimeout(10, TimeUnit.SECONDS).build()
    private val dl = OkHttpClient.Builder().connectTimeout(10, TimeUnit.SECONDS).readTimeout(60, TimeUnit.SECONDS).build()

    /** Kanal BETA firmware: przedwydanie 'beta' w repo flash (workflow "Kanal BETA (reczne)"); wersja z tytulu "BETA <wersja>". null = brak przedwydania albo brak sieci. */
    const val BETA_URL = "https://github.com/$FW_REPO/releases/download/beta/tekla_pellet_beta.bin"
    suspend fun betaFirmware(): Release? = withContext(Dispatchers.IO) {
        runCatching {
            http.newCall(Request.Builder().url("https://api.github.com/repos/$FW_REPO/releases?per_page=30").header("Accept", "application/vnd.github+json").build()).execute().use { resp ->
                if (!resp.isSuccessful) null else {
                    val arr = org.json.JSONArray(resp.body?.string() ?: "[]"); var out: Release? = null
                    for (k in 0 until arr.length()) {
                        val j = arr.getJSONObject(k)
                        if (j.optString("tag_name") == "beta" && j.optBoolean("prerelease") && !j.optBoolean("draft")) {
                            val ver = j.optString("name").removePrefix("BETA ").trim()
                            if (ver.isNotEmpty()) out = Release(ver, null, j.optString("html_url", RELEASES_PAGE), j.optString("body").replace("**", "").replace("`", "").trim()); break
                        }
                    }
                    out
                }
            }
        }.getOrNull()
    }

    /** Adres pliku firmware modulu w wydaniu GitHub (wersja bez przedrostka v). */
    fun firmwareUrl(version: String) = "https://github.com/$FW_REPO/releases/download/v${version.removePrefix("v")}/tekla_pellet.bin"

    /** Pobranie firmware na telefon (do wgrania do modulu). Zwraca (bajty, null) albo (null, komunikat bledu). Sprawdza rozmiar i naglowek obrazu ESP (0xE9). */
    suspend fun downloadFirmware(version: String, url: String = firmwareUrl(version), onProgress: (Int) -> Unit): Pair<ByteArray?, String?> = withContext(Dispatchers.IO) {
        try {
            dl.newCall(Request.Builder().url(url).build()).execute().use { r ->
                if (!r.isSuccessful) return@use Pair<ByteArray?, String?>(null, "Nie znaleziono pliku firmware $version (HTTP ${r.code})")
                val body = r.body ?: return@use Pair<ByteArray?, String?>(null, "Pusta odpowiedź serwera")
                val total = body.contentLength()
                val out = java.io.ByteArrayOutputStream(if (total in 1..4_000_000) total.toInt() else 1_500_000)
                body.byteStream().use { s ->
                    val buf = ByteArray(16384); var got = 0L
                    while (true) { val n = s.read(buf); if (n <= 0) break; out.write(buf, 0, n); got += n; if (total > 0) onProgress((got * 100 / total).toInt()) }
                }
                val b = out.toByteArray()
                if (b.size < 1_000_000 || b.size > 1_900_000 || (b[0].toInt() and 0xFF) != 0xE9) Pair<ByteArray?, String?>(null, "Pobrany plik nie wygląda na firmware modułu")
                else Pair<ByteArray?, String?>(b, null)
            }
        } catch (e: Exception) { Pair<ByteArray?, String?>(null, "Brak połączenia z internetem (telefon nie pobrał pliku)") }
    }

    private var listCache: Pair<Long, List<Release>>? = null
    private var fwCache: Pair<Long, List<Release>>? = null

    /** Wydania stabilne (tag vX.Y.Z; bez wersji roboczych/probnych), od najnowszego. Lista (a nie /releases/latest), bo inne wydania repozytorium (np. instalator USB) potrafia byc oznaczone jako "latest". Cache 1 h. */
    suspend fun releases(force: Boolean = false): List<Release> = releasesOf(REPO, force, false)

    /** Wydania firmware modulu (repo flash, wlasne wersjonowanie niezalezne od aplikacji). */
    suspend fun firmwareReleases(force: Boolean = false): List<Release> = releasesOf(FW_REPO, force, true)

    private suspend fun releasesOf(repo: String, force: Boolean, fw: Boolean): List<Release> = withContext(Dispatchers.IO) {
        val c = if (fw) fwCache else listCache; if (!force && c != null && System.currentTimeMillis() - c.first < 3600_000L) return@withContext c.second
        val r = runCatching {
            http.newCall(Request.Builder().url("https://api.github.com/repos/$repo/releases?per_page=30").header("Accept", "application/vnd.github+json").build()).execute().use { resp ->
                if (!resp.isSuccessful) null else {
                    val arr = org.json.JSONArray(resp.body?.string() ?: "[]"); val out = ArrayList<Release>()
                    for (k in 0 until arr.length()) {
                        val j = arr.getJSONObject(k); val tag = j.optString("tag_name")
                        if (j.optBoolean("draft") || (fw && j.optBoolean("prerelease")) || !Regex((if (fw) "v" else "nowa-") + "\\d+\\.\\d+\\.\\d+").matches(tag)) continue
                        val a = j.optJSONArray("assets"); var apk: String? = null
                        if (a != null) for (i in 0 until a.length()) { val o = a.getJSONObject(i); if (o.optString("name").endsWith(".apk")) apk = o.optString("browser_download_url") }
                        // opis wydania = sekcja tej wersji z CHANGELOG (starsze wydania zawieraja caly plik - bierzemy pierwsza sekcje); bez znacznikow markdown
                        val first = ("\n" + j.optString("body")).split(Regex("\\n## ")).filter { it.isNotBlank() }.firstOrNull()?.lineSequence()?.drop(1)?.joinToString("\n") { it.trim() }?.trim() ?: ""
                        out.add(Release(tag.removePrefix("nowa-").removePrefix("v"), apk, j.optString("html_url", RELEASES_PAGE), first.replace("**", "").replace("`", "")))
                    }
                    out.sortedWith { x, y -> if (newer(x.version, y.version)) -1 else if (newer(y.version, x.version)) 1 else 0 }
                }
            }
        }.getOrNull()
        if (r != null) { if (fw) fwCache = System.currentTimeMillis() to r else listCache = System.currentTimeMillis() to r }
        r ?: emptyList()
    }

    /** Ostatnie wydanie stabilne (null = brak sieci/wydan). */
    suspend fun latest(force: Boolean = false): Release? = releases(force).firstOrNull()

    /** true, gdy latest > current (X.Y.Z; przyrostek po '-' ignorowany). */
    fun newer(latest: String, current: String): Boolean {
        fun p(v: String) = v.removePrefix("v").substringBefore("-").split(".").map { it.toIntOrNull() ?: 0 } + listOf(0, 0, 0)
        val a = p(latest); val b = p(current); for (i in 0 until 3) if (a[i] != b[i]) return a[i] > b[i]; return false
    }
    fun appUpdate(r: Release?): Boolean = r != null && newer(r.version, BuildConfig.VERSION_NAME)

    /** Pobranie APK: otwiera adres w przegladarce/menedzerze pobierania (instalacje potwierdza uzytkownik w systemie). */
    fun openDownload(r: Release) {
        val i = Intent(Intent.ACTION_VIEW, Uri.parse(r.apkUrl ?: r.page)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        runCatching { Ctl.ctx.startActivity(i) }
    }
}
