package pl.tekla.pellet

import android.content.Context
import android.content.Intent
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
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
                sb.append("TeklaPellet ").append(BuildConfig.VERSION_NAME).append(" | Android ").append(android.os.Build.VERSION.RELEASE).append(" (API ").append(android.os.Build.VERSION.SDK_INT).append(") | ")
                    .append(android.os.Build.MANUFACTURER).append(' ').append(android.os.Build.MODEL).append(" | wątek ").append(t.name).append('\n').append(android.util.Log.getStackTraceString(e))
                file(app).writeText(sb.toString().take(6000))
            } catch (_: Throwable) { }
            prev?.uncaughtException(t, e)
        }
    }

    fun read(c: Context): String? = try { file(c).takeIf { it.exists() }?.readText() } catch (_: Exception) { null }
    fun clear(c: Context) { try { file(c).delete() } catch (_: Exception) { } }
}

/** Okno po awarii: pokazuje zapisany stos, pozwala go skopiowac albo udostepnic (np. do czatu). */
@Composable
fun CrashDialog() {
    var text by remember { mutableStateOf(CrashLog.read(Ctl.ctx)) }
    val clip = LocalClipboardManager.current
    val t = text ?: return
    AlertDialog(onDismissRequest = { }, title = { Text("Aplikacja zamknęła się wcześniej") }, text = {
        Column { Text("Zapisałem przyczynę. Skopiuj ją i prześlij, a poprawię błąd.", fontSize = 13.sp)
            Column(Modifier.padding(top = 8.dp).heightIn(max = 260.dp).verticalScroll(rememberScrollState())) { Text(t, fontSize = 10.sp) } }
    }, confirmButton = {
        TextButton({ clip.setText(AnnotatedString(t)) }) { Text("Kopiuj") }
    }, dismissButton = {
        Column {
            TextButton({ try { Ctl.ctx.startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, t), "Udostępnij").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (_: Exception) { } }) { Text("Udostępnij") }
            TextButton({ CrashLog.clear(Ctl.ctx); text = null }) { Text("Zamknij") }
        }
    })
}
