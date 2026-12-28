package pl.tekla.pellet

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

/** Ekran INTERNET kotla (menu panelu, wiersz 20, poziom 1): SSID i haslo Wi-Fi, ktorym kociol laczy sie z siecia (modul -> kociol).
 *  RE (analiza/.../ui_model/uzupelnienia_edytory_progi.json, internet_editor + internet_editor.json; MEASURED + STRONG):
 *  SSID = system.ssid_part_1..6, haslo = system.key_part_1..6, kazde 6 x u32 big-endian (4 znaki na parametr), limit 24 znaki, ASCII, haslo jawne, bez Anuluj w panelu.
 *  ROZNICA WZGLEDEM PANELU (decyzja wlasciciela 2026-12-08, nie-RE): panel zapisuje po kazdym znaku; tu edycja lokalna i JEDEN zapis po "Zapisz"
 *  (tylko zmienione czesci), potem odczyt zwrotny i porownanie. Zapis idzie przez modul (token z uprawnieniem zapisu); nic nie zapisuje sie samo.
 *  Stary wiersz "Internet" prowadzil do konfiguracji modulu ESP - zostaje dostepny jako wiersz ponizej (bez utraty funkcji). */
@Composable
fun InternetView(ui: Ui) {
    var ssid by remember { mutableStateOf<String?>(null) }; var key by remember { mutableStateOf<String?>(null) }
    var edit by remember { mutableStateOf<Int?>(null) }   // 1 = SSID, 2 = haslo
    var reload by remember { mutableIntStateOf(0) }
    LaunchedEffect(reload) {
        val v = ui.src.read(BoilerWifiText.SSID + BoilerWifiText.KEY)
        ssid = BoilerWifiText.decode(BoilerWifiText.SSID.map { v[it] }); key = BoilerWifiText.decode(BoilerWifiText.KEY.map { v[it] })
    }
    val gone = ui.gone(BoilerWifiText.SSID[0])   // brak PID w kotle: wiersze znikaja jak w pozostalych ekranach
    Card("Internet kotła") {
        Text("Sieć Wi‑Fi, z którą łączy się kocioł. Zmiana jest zapisywana raz, po „Zapisz” (panel zapisuje po każdym znaku).", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(bottom = 6.dp))
        if (!gone) {
            RowItem("SSID", ssid ?: "…", false, if (ssid == null) null else { { edit = 1 } })
            RowItem("Hasło", key ?: "…", false, if (key == null) null else { { edit = 2 } })   // jawne, jak w panelu
        }
    }
    Card("Moduł ESP") { RowItem("Konfiguracja modułu ESP (Wi‑Fi · CAN · OTA)", "›") { ui.go("module") } }
    edit?.let { which ->
        InternetEditDialog(ui, if (which == 1) "SSID" else "Hasło", if (which == 1) BoilerWifiText.SSID else BoilerWifiText.KEY, (if (which == 1) ssid else key) ?: "", { edit = null }) { reload++; edit = null }
    }
}

@Composable
private fun InternetEditDialog(ui: Ui, title: String, pids: List<String>, cur: String, close: () -> Unit, saved: () -> Unit) {
    var txt by remember { mutableStateOf(cur) }; var err by remember { mutableStateOf("") }; var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    AlertDialog(onDismissRequest = { if (!busy) close() }, title = { Text(title) }, text = { Column {
        OutlinedTextField(txt, { s -> txt = PanelCharsets.filter(s, BoilerWifiText.MAX) }, singleLine = true, enabled = !busy, label = { Text("$title (do ${BoilerWifiText.MAX} znaków, ASCII)") })
        Text("${txt.length}/${BoilerWifiText.MAX}", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp))
        if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp) } },
        confirmButton = { TextButton({
            if (busy) return@TextButton
            busy = true; err = ""
            scope.launch {
                val want = BoilerWifiText.encode(txt)
                val now = ui.src.read(pids); var e: String? = null
                for (i in pids.indices) { if (e == null && now[pids[i]]?.let { Math.round(it) } != Math.round(want[i])) e = ui.src.write(pids[i], want[i]) }   // tylko zmienione czesci; stop na pierwszym bledzie
                if (e == null) {   // odczyt zwrotny: wszystkie 6 czesci musza zgadzac sie z zapisanym
                    val back = ui.src.read(pids)
                    if (pids.indices.any { back[pids[it]]?.let { b -> Math.round(b) } != Math.round(want[it]) }) e = "Odczyt zwrotny nie potwierdził zapisu - sprawdź wartość i spróbuj ponownie."
                }
                busy = false
                if (e == null) { ui.toast("Zapisano"); saved() } else err = e
            } }, enabled = !busy) { Text("Zapisz") } },
        dismissButton = { TextButton(close, enabled = !busy) { Text("Anuluj") } })
}
