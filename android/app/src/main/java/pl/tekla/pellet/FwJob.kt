package pl.tekla.pellet

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Trwajaca aktualizacja modulu. Zyje w zakresie aplikacji, nie ekranu: przejscie na inny ekran ani blokada aplikacji jej nie przerywa, a po powrocie widac biezacy stan. */
object FwJob {
    var busy by mutableStateOf(false); private set
    var progress by mutableStateOf<FwProgress?>(null); private set
    var startedAt = 0L; private set
    var changedAt = 0L; private set   // ostatni ruch: ekran odroznia dlugie wgrywanie od zaniku Wi-Fi

    private fun set(p: FwProgress) { Ctl.scope.launch { if (busy) { progress = p; changedAt = System.currentTimeMillis() } } }

    /** [load] zwraca plik albo komunikat bledu; [password] tylko gdy operacje serwisowe nie sa jeszcze odblokowane. */
    fun start(src: DataSource, expected: String?, label: String, password: String, onDone: (String?) -> Unit = {}, load: suspend (onPct: (Int) -> Unit) -> Pair<ByteArray?, String?>) {
        if (busy) return
        busy = true; startedAt = System.currentTimeMillis(); changedAt = startedAt; progress = FwProgress("Sprawdzam hasło urządzenia…", null)
        Ctl.scope.launch {
            val e = try {
                (if (src.serviceUnlocked) null else src.serviceUnlock(password)) ?: run {
                    set(FwProgress("Przygotowuję $label", null))
                    val (bin, err) = load { p -> set(FwProgress("Telefon pobiera $label", p)) }
                    if (bin == null) err ?: "Nie udało się wczytać pliku" else src.fwInstall(bin, expected) { set(it) }
                }
            } catch (x: Exception) { "Aktualizacja przerwana: " + (x.message ?: x.javaClass.simpleName) }
            val v = if (e == null) src.moduleFw() ?: expected else null
            busy = false; progress = FwProgress(e ?: "Gotowe: moduł działa na wersji ${v ?: "nowej"}", null)
            onDone(v)
        }
    }
}

/** Pasek i opis etapu. Licznik czasu tyka takze wtedy, gdy procent stoi, wiec widac, ze aplikacja pracuje. */
@Composable
fun FwProgressView() {
    val p = FwJob.progress ?: return
    if (!FwJob.busy) { Text(p.text, color = Txt, fontSize = 13.sp, modifier = Modifier.padding(top = 8.dp)); return }
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(Unit) { while (true) { now = System.currentTimeMillis(); delay(1000) } }
    val s = ((now - FwJob.startedAt) / 1000).coerceAtLeast(0); val stalled = p.pct != null && now - FwJob.changedAt > 4000
    Column(Modifier.fillMaxWidth().padding(top = 8.dp)) {
        Text(p.text + (p.pct?.let { ": $it%" } ?: "") + " · %d:%02d".format(s / 60, s % 60), color = Txt, fontSize = 14.sp)
        if (p.pct != null) LinearProgressIndicator(progress = { p.pct / 100f }, modifier = Modifier.fillMaxWidth().padding(top = 6.dp))
        else LinearProgressIndicator(Modifier.fillMaxWidth().padding(top = 6.dp))
        Text(if (stalled) "Słabe Wi-Fi: czekam, aż transfer ruszy dalej…" else "Zostaw aplikację otwartą. Całość trwa zwykle 1–2 minuty.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp))
    }
}
