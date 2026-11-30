package pl.tekla.pellet

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Aktualizacje: nowa wersja aplikacji (pobranie APK) i firmware modulu (aktualizacja przez sam modul; wymaga tokenu z zapisem). */
@Composable
fun UpdatesCard(ui: Ui) {
    val scope = rememberCoroutineScope()
    var app by remember { mutableStateOf<Updates.Release?>(null) }
    var checked by remember { mutableStateOf(false) }
    var fw by remember { mutableStateOf<Triple<String, String, Boolean>?>(null) }
    var busy by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    LaunchedEffect(ui.src) { app = Updates.latest(); checked = true; if (!ui.src.isDemo) fw = ui.src.fwUpdateInfo() }
    Card("AKTUALIZACJE") {
        val appNew = Updates.appUpdate(app)
        Text("Aplikacja: ${BuildConfig.VERSION_NAME}" + when { !checked -> " (sprawdzam…)"; app == null -> " (nie można sprawdzić nowej wersji)"; appNew -> " → dostępna ${app!!.version}"; else -> " (aktualna)" }, color = Txt, fontSize = 14.sp)
        if (appNew) Button({ Updates.openDownload(app!!) }, Modifier.fillMaxWidth().padding(top = 6.dp)) { Text("Pobierz nową wersję aplikacji") }
        if (!ui.src.isDemo) {
            val f = fw
            Text("Moduł: " + (if (f == null) "brak danych (offline albo moduł bez dostępu do internetu)" else f.first + (if (f.third) " → dostępna ${f.second}" else " (aktualny)")), color = Txt, fontSize = 14.sp, modifier = Modifier.padding(top = 10.dp))
            if (f != null && f.third) Button({
                busy = true; status = "start…"
                scope.launch {
                    val e = ui.src.fwUpdateStart()
                    if (e != null) { ui.toast(e); busy = false; status = "" } else {
                        while (true) { delay(2000); val s = ui.src.fwUpdateStatus() ?: (5 to "moduł restartuje się"); status = s.second; if (s.first == 5 || s.first == 4) break }
                        busy = false
                    }
                }
            }, Modifier.fillMaxWidth().padding(top = 6.dp), enabled = !busy) { Text(if (busy) "Aktualizuję…" else "Zaktualizuj moduł do ${f.second}") }
            if (status.isNotEmpty()) Text(status, color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp))
            Text("Aktualizacja modułu wymaga tokenu z uprawnieniem zapisu. Moduł sam pobiera plik z GitHub, sprawdza obraz i w razie problemu wraca do poprzedniej wersji.", color = Mut, fontSize = 11.sp, modifier = Modifier.padding(top = 6.dp))
        }
    }
}
