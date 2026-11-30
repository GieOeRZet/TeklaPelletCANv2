package pl.tekla.pellet

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Aktualizacje (jak w WLED): "Sprawdz aktualizacje" pyta GitHub; nowe firmware pobiera TELEFON i wgrywa je do modulu (modul nie musi miec internetu).
 *  Dodatkowo, gdy modul sam ma internet, moze pobrac wydanie sam (wymaga tokenu z zapisem). Wgranie z telefonu wymaga hasla urzadzenia (operacje serwisowe). */
@Composable
fun UpdatesCard(ui: Ui) {
    val scope = rememberCoroutineScope()
    var app by remember { mutableStateOf<Updates.Release?>(null) }
    var checked by remember { mutableStateOf(false) }
    var checking by remember { mutableStateOf(false) }
    var fwNow by remember { mutableStateOf<String?>(null) }
    var fwSelf by remember { mutableStateOf<Triple<String, String, Boolean>?>(null) }
    var busy by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    var prog by remember { mutableStateOf<Float?>(null) }
    var pw by remember { mutableStateOf("") }
    fun check(force: Boolean) {
        scope.launch {
            checking = true
            app = Updates.latest(force); checked = true
            if (!ui.src.isDemo) { fwNow = ui.src.moduleFw(); fwSelf = ui.src.fwUpdateInfo() }
            checking = false
        }
    }
    LaunchedEffect(ui.src) { check(false) }
    Card("AKTUALIZACJE") {
        val appNew = Updates.appUpdate(app)
        Text("Aplikacja: ${BuildConfig.VERSION_NAME}" + when { !checked -> " (sprawdzam…)"; app == null -> " (nie można sprawdzić nowej wersji)"; appNew -> " → dostępna ${app!!.version}"; else -> " (aktualna)" }, color = Txt, fontSize = 14.sp)
        if (appNew) Button({ Updates.openDownload(app!!) }, Modifier.fillMaxWidth().padding(top = 6.dp)) { Text("Pobierz nową wersję aplikacji") }
        if (!ui.src.isDemo) {
            val latest = app?.version; val cur = fwNow
            val newer = latest != null && cur != null && Updates.newer(latest, cur)
            Text("Moduł: " + (cur ?: "brak danych (offline?)") + (if (latest == null || cur == null) "" else if (newer) " → dostępna $latest" else " (aktualny)"), color = Txt, fontSize = 14.sp, modifier = Modifier.padding(top = 10.dp))
            if (newer) {
                if (!ui.src.serviceUnlocked) OutlinedTextField(pw, { pw = it }, label = { Text("Hasło urządzenia (do wgrania firmware)") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), modifier = Modifier.fillMaxWidth().padding(top = 6.dp))
                Button({
                    busy = true; prog = null; status = ""
                    scope.launch {
                        if (!ui.src.serviceUnlocked) { val e = ui.src.serviceUnlock(pw); if (e != null) { ui.toast(e); busy = false; return@launch } }
                        status = "Pobieram firmware $latest na telefon…"; prog = 0f
                        val (bin, derr) = Updates.downloadFirmware(latest!!) { p -> prog = p / 100f }
                        prog = null
                        if (bin == null) { status = derr ?: "Nie udało się pobrać pliku"; busy = false; return@launch }
                        val e = ui.src.fwInstall(bin, latest) { m -> status = m }
                        if (e == null) { fwNow = ui.src.moduleFw(); status = "Gotowe: moduł działa na wersji $latest" } else status = e
                        busy = false
                    }
                }, Modifier.fillMaxWidth().padding(top = 6.dp), enabled = !busy && (ui.src.serviceUnlocked || pw.isNotEmpty())) { Text(if (busy) "Aktualizuję…" else "Zaktualizuj moduł do $latest") }
            }
            val self = fwSelf
            if (self != null && self.third && !busy) OutlinedButton({
                busy = true; status = "Moduł pobiera sam…"
                scope.launch {
                    val e = ui.src.fwUpdateStart()
                    if (e != null) { ui.toast(e); busy = false; status = "" } else {
                        while (true) { delay(2000); val s = ui.src.fwUpdateStatus() ?: (5 to "moduł restartuje się"); status = s.second; if (s.first == 5 || s.first == 4) break }
                        busy = false
                    }
                }
            }, Modifier.fillMaxWidth().padding(top = 6.dp)) { Text("Niech moduł pobierze sam (ma internet) → ${self.second}") }
        }
        OutlinedButton({ check(true) }, Modifier.fillMaxWidth().padding(top = 10.dp), enabled = !checking && !busy) { Text(if (checking) "Sprawdzam…" else "Sprawdź aktualizacje") }
        prog?.let { LinearProgressIndicator(progress = { it }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp)) }
        if (status.isNotEmpty()) Text(status, color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 6.dp))
        if (!ui.src.isDemo) Text("Telefon pobiera firmware z GitHub i wgrywa go do modułu, więc moduł nie musi mieć dostępu do internetu. Moduł sprawdza obraz i w razie problemu wraca do poprzedniej wersji.", color = Mut, fontSize = 11.sp, modifier = Modifier.padding(top = 6.dp))
    }
}
