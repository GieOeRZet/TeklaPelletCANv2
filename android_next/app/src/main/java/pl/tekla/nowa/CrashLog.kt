package pl.tekla.nowa

import android.content.Context
import java.io.File

/** Zapis przyczyny zamkniecia aplikacji (stos wyjatku) i pokazanie jej przy nastepnym uruchomieniu - bez adb/logcat. Nic nie jest wysylane w siec. */
object CrashLog {
    private fun file(c: Context) = File(c.filesDir, "last_crash.txt")

    fun install(c: Context) {
        val app = c.applicationContext
        val prev = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { t, e ->
            try {
                val sb = StringBuilder()
                sb.append("PelletCAN Nowa ").append(BuildConfig.VERSION_NAME).append(" | Android ").append(android.os.Build.VERSION.RELEASE).append(" (API ").append(android.os.Build.VERSION.SDK_INT).append(") | ")
                    .append(android.os.Build.MANUFACTURER).append(' ').append(android.os.Build.MODEL).append(" | wątek ").append(t.name).append('\n').append(android.util.Log.getStackTraceString(e))
                file(app).writeText(sb.toString().take(6000))
            } catch (_: Throwable) { }
            prev?.uncaughtException(t, e)
        }
    }

    fun read(c: Context): String? = try { file(c).takeIf { it.exists() }?.readText() } catch (_: Exception) { null }
    fun clear(c: Context) { try { file(c).delete() } catch (_: Exception) { } }
}
