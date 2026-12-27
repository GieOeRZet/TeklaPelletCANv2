package pl.tekla.pellet

import android.content.Context
import android.util.Base64
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.security.MessageDigest
import java.security.SecureRandom
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

/** Lokalna blokada aplikacji. Nie ma żadnego związku z hasłem/tokenem ESP. */
object AppLock {
    private const val ITER = 120_000
    private fun p() = Ctl.ctx.getSharedPreferences("lock", Context.MODE_PRIVATE)
    private fun hash(pin: String, salt: ByteArray): ByteArray =
        SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
            .generateSecret(PBEKeySpec(pin.toCharArray(), salt, ITER, 256)).encoded

    fun isSet(): Boolean = p().contains("h")
    fun set(pin: String) {
        val s = ByteArray(16).also { SecureRandom().nextBytes(it) }
        p().edit().putString("s", Base64.encodeToString(s, Base64.NO_WRAP))
            .putString("h", Base64.encodeToString(hash(pin, s), Base64.NO_WRAP)).apply()
    }
    fun clear() { p().edit().clear().apply() }
    fun biometricEnabled(): Boolean = isSet() && p().getBoolean("biometric", false)
    fun setBiometric(enabled: Boolean) { if (isSet()) p().edit().putBoolean("biometric", enabled).apply() }

    private var fails = 0
    private var until = 0L
    fun check(pin: String): String? {
        val now = System.currentTimeMillis()
        if (now < until) return "Zablokowane - spróbuj za " + ((until - now) / 1000 + 1) + " s"
        val s0 = p().getString("s", "") ?: ""
        val h0 = p().getString("h", "") ?: ""
        if (s0.isEmpty() || h0.isEmpty()) return "Blokada aplikacji jest nieskonfigurowana"
        val s = Base64.decode(s0, Base64.DEFAULT)
        val h = Base64.decode(h0, Base64.DEFAULT)
        if (MessageDigest.isEqual(hash(pin, s), h)) { fails = 0; return null }
        if (++fails >= 5) { until = now + 60000; fails = 0 }
        return "Błędny PIN"
    }
}

/** Poziomy dostępu jak w panelu Estyma: fabryczne PIN-y z data/access_levels.json (wspólne dla wszystkich klientów), obsługiwane tylko po stronie klienta.
 *  ESP jest bramką i ich nie zna; o zapisie decyduje uprawnienie tokenu. Domyślnie poziom 0; PIN odblokowuje poziom na 5 min bezczynności. PIN deweloperski odblokowuje opcje dev (BETA/OTA). */
object BoilerAccess {
    private const val AUTOLOCK_MS = 5 * 60 * 1000L
    private fun p() = Ctl.ctx.getSharedPreferences("boiler_access", Context.MODE_PRIVATE)
    private val table: Pair<Map<String, Int>, String?> by lazy {
        try {
            val j = org.json.JSONObject(Ctl.ctx.assets.open("access_levels.json").bufferedReader().use { it.readText() }); val m = HashMap<String, Int>()
            val a = j.getJSONArray("levels"); for (i in 0 until a.length()) m[a.getJSONObject(i).getString("pin").trimStart('0')] = a.getJSONObject(i).getInt("level")
            m to j.optJSONObject("dev")?.optString("pin")?.trimStart('0')
        } catch (e: Exception) { emptyMap<String, Int>() to null }
    }
    private var dev by mutableStateOf(false)   // stan Compose: opcje deweloperskie pojawiaja sie i znikaja od razu
    /** Biezacy poziom dla interfejsu (odswiezany po wpisaniu PIN-u, blokadzie i auto-blokadzie). */
    val flow = kotlinx.coroutines.flow.MutableStateFlow(0)
    private var fails = 0; private var until = 0L
    fun level(): Int { val l = p().getInt("level", 0); val t = p().getLong("at", 0L); if (l > 0 && (t == 0L || System.currentTimeMillis() - t > AUTOLOCK_MS)) { lock(); return 0 }; flow.value = l; return l }
    fun dev(): Boolean = dev
    /** Wynik: 1..3 = poziom, 0 = błędny PIN, -1 = PIN deweloperski, -2 = zablokowane po zbyt wielu próbach. */
    fun unlock(pin: String): Int {
        val now = System.currentTimeMillis(); if (now < until) return -2
        val k = pin.trim().trimStart('0')
        if (k.isNotEmpty() && k == table.second) { dev = true; fails = 0; return -1 }
        val lv = table.first[k]
        if (lv != null) { fails = 0; p().edit().putInt("level", lv).putLong("at", now).apply(); flow.value = lv; return lv }
        if (++fails >= 5) { until = now + 60000; fails = 0 }
        return 0
    }
    /** Dotkniecie ekranu przedluza odblokowany poziom (blokada liczy sie od ostatniej aktywnosci, nie od wpisania PIN-u). */
    fun touch() {
        if (flow.value == 0) return
        val now = System.currentTimeMillis(); val t = p().getLong("at", 0L)
        if (now - t in 10_000L..AUTOLOCK_MS) p().edit().putLong("at", now).apply()
    }
    fun lock() { dev = false; p().edit().putInt("level", 0).remove("at").apply(); flow.value = 0 }
}
