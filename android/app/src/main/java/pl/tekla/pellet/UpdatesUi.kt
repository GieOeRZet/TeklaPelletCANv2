package pl.tekla.pellet

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import kotlinx.coroutines.launch

/** Aktualizacje (jak w WLED): "Sprawdz aktualizacje" pyta GitHub; nowe firmware pobiera TELEFON i wgrywa je do modulu (modul nie musi miec internetu).
 *  Gdy automatyczne wykrycie zawiedzie: "Wybierz wersje..." (lista wydan) albo "Wgraj z pliku (.bin)...". Wgranie wymaga hasla urzadzenia (operacje serwisowe).
 *  Gdy modul sam ma internet, moze tez pobrac wydanie sam (wymaga tokenu z zapisem). */
@Composable
fun UpdatesCard(ui: Ui) {
    val scope = rememberCoroutineScope()
    var app by remember { mutableStateOf<Updates.Release?>(null) }
    var rels by remember { mutableStateOf<List<Updates.Release>>(emptyList()) }
    var checked by remember { mutableStateOf(false) }
    var checking by remember { mutableStateOf(false) }
    var fwNow by remember { mutableStateOf<String?>(null) }
    var fwSelf by remember { mutableStateOf<Triple<String, String, Boolean>?>(null) }
    var busy by remember { mutableStateOf(false) }
    var status by remember { mutableStateOf("") }
    var prog by remember { mutableStateOf<Float?>(null) }
    var pw by remember { mutableStateOf("") }
    var pick by remember { mutableStateOf(false) }
    var fwRels by remember { mutableStateOf(emptyList<Updates.Release>()) }   // wydania firmware modulu (repo flash), osobne wersje niz aplikacja
    var beta by remember { mutableStateOf(false) }   // kanal BETA (przedwydanie 'beta'); wybor widoczny tylko po odblokowaniu trybu deweloperskiego
    var betaRel by remember { mutableStateOf<Updates.Release?>(null) }
    fun check(force: Boolean) {
        scope.launch {
            checking = true
            rels = Updates.releases(force); app = rels.firstOrNull(); fwRels = Updates.firmwareReleases(force); betaRel = if (beta) Updates.betaFirmware() else null; checked = true
            if (!ui.src.isDemo) { fwNow = ui.src.moduleFw(); fwSelf = ui.src.fwUpdateInfo() }
            checking = false
        }
    }
    LaunchedEffect(ui.src) { check(false) }
    // wspolny przebieg wgrania: odblokowanie serwisowe -> zaladowanie pliku -> wgranie -> potwierdzenie wersji
    fun runInstall(expected: String?, label: String, load: suspend () -> Pair<ByteArray?, String?>) {
        busy = true; prog = null; status = ""
        scope.launch {
            if (!ui.src.serviceUnlocked) { val e = ui.src.serviceUnlock(pw); if (e != null) { ui.toast(e); busy = false; return@launch } }
            status = "Przygotowuję $label…"; prog = 0f
            val (bin, derr) = load()
            prog = null
            if (bin == null) { status = derr ?: "Nie udało się wczytać pliku"; busy = false; return@launch }
            val e = ui.src.fwInstall(bin, expected) { m -> status = m }
            if (e == null) { fwNow = ui.src.moduleFw(); status = "Gotowe: moduł działa na wersji ${fwNow ?: expected ?: ""}".trim() } else status = e
            busy = false
        }
    }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) runInstall(null, "plik firmware") {
            val b = withContext(Dispatchers.IO) { try { Ctl.ctx.contentResolver.openInputStream(uri)?.use { it.readBytes() } } catch (e: Exception) { null } }
            if (b == null) Pair<ByteArray?, String?>(null, "Nie można odczytać wybranego pliku")
            else if (b.size < 1_000_000 || b.size > 1_900_000 || (b[0].toInt() and 0xFF) != 0xE9) Pair<ByteArray?, String?>(null, "To nie wygląda na firmware modułu (oczekiwany plik tekla_pellet.bin, ok. 1,4 MB)")
            else Pair<ByteArray?, String?>(b, null)
        }
    }
    Card("AKTUALIZACJE") {
        val appNew = Updates.appUpdate(app)
        Text("Aplikacja: ${BuildConfig.VERSION_NAME}" + when { !checked -> " (sprawdzam…)"; app == null -> " (nie można sprawdzić nowej wersji)"; appNew -> " → dostępna ${app!!.version}"; else -> " (aktualna)" }, color = Txt, fontSize = 14.sp)
        if (appNew) Button({ Updates.openDownload(app!!) }, Modifier.fillMaxWidth().padding(top = 6.dp)) { Text("Pobierz nową wersję aplikacji") }
        if (!ui.src.isDemo) {
            if (BoilerAccess.dev()) Row(Modifier.fillMaxWidth().padding(top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) { Text("Kanał BETA firmware", color = Txt, fontSize = 14.sp); Text(if (beta) "wersje próbne (przedwydania)" else "tylko wydania stabilne", color = Mut, fontSize = 11.sp) }
                Switch(beta, { beta = it; check(true) }, enabled = !busy)
            }
            val latest = if (beta) betaRel?.version else fwRels.firstOrNull()?.version; val cur = fwNow
            val newer = latest != null && cur != null && (if (beta) latest != cur else Updates.newer(latest, cur))
            Text("Moduł: " + (cur ?: "brak danych (offline?)") + (if (latest == null || cur == null) "" else if (newer) " → dostępna $latest" else " (aktualny)"), color = Txt, fontSize = 14.sp, modifier = Modifier.padding(top = 10.dp))
            if (!ui.src.serviceUnlocked) OutlinedTextField(pw, { pw = it }, label = { Text("Hasło urządzenia (do wgrania firmware)") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), modifier = Modifier.fillMaxWidth().padding(top = 6.dp))
            val canInstall = !busy && (ui.src.serviceUnlocked || pw.isNotEmpty())
            if (newer) Button({ runInstall(latest, "firmware $latest") { if (beta) Updates.downloadFirmware(latest!!, Updates.BETA_URL) { p -> prog = p / 100f } else Updates.downloadFirmware(latest!!) { p -> prog = p / 100f } } }, Modifier.fillMaxWidth().padding(top = 6.dp), enabled = canInstall) { Text(if (busy) "Aktualizuję…" else "Zaktualizuj moduł do $latest") }
            Row(Modifier.fillMaxWidth().padding(top = 4.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton({ if (fwRels.isEmpty()) { ui.toast("Brak listy wydań (brak internetu lub GitHub nie odpowiada)"); check(true) } else pick = true }, Modifier.weight(1f), enabled = canInstall) { Text("Wybierz wersję…", fontSize = 13.sp) }
                OutlinedButton({ picker.launch(arrayOf("*/*")) }, Modifier.weight(1f), enabled = canInstall) { Text("Wgraj z pliku…", fontSize = 13.sp) }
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
        val fresh = (rels.filter { Updates.newer(it.version, BuildConfig.VERSION_NAME) }.take(3) + (if (ui.src.isDemo || fwNow == null) emptyList() else fwRels.filter { Updates.newer(it.version, fwNow!!) }.take(3)))
        if (fresh.isNotEmpty()) ChangelogBlock(fresh)
        OutlinedButton({ check(true) }, Modifier.fillMaxWidth().padding(top = 10.dp), enabled = !checking && !busy) { Text(if (checking) "Sprawdzam…" else "Sprawdź aktualizacje") }
        prog?.let { LinearProgressIndicator(progress = { it }, modifier = Modifier.fillMaxWidth().padding(top = 8.dp)) }
        if (status.isNotEmpty()) Text(status, color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 6.dp))
        if (!ui.src.isDemo) Text("Telefon pobiera firmware z GitHub i wgrywa go do modułu, więc moduł nie musi mieć dostępu do internetu. Moduł sprawdza obraz i w razie problemu wraca do poprzedniej wersji.", color = Mut, fontSize = 11.sp, modifier = Modifier.padding(top = 6.dp))
    }
    if (pick) AlertDialog(onDismissRequest = { pick = false }, title = { Text("Wybierz wersję firmware") }, text = {
        Column(Modifier.heightIn(max = 320.dp).verticalScroll(rememberScrollState())) {
            for (r in fwRels) TextButton({ pick = false; runInstall(r.version, "firmware ${r.version}") { Updates.downloadFirmware(r.version) { p -> prog = p / 100f } } }, Modifier.fillMaxWidth()) {
                Text(r.version + (if (r.version == fwRels.firstOrNull()?.version) "  (najnowsza)" else "") + (if (r.version == fwNow) "  (zainstalowana)" else ""), modifier = Modifier.fillMaxWidth())
            }
        }
    }, confirmButton = { TextButton({ pick = false }) { Text("Anuluj") } })
}

/** „Co nowego”: opisy wydań nowszych niż zainstalowane (z docs/CHANGELOG.md w opisie wydania GitHub). */
@Composable
fun ChangelogBlock(rels: List<Updates.Release>) {
    var open by remember { mutableStateOf(false) }
    Column(Modifier.fillMaxWidth().padding(top = 10.dp)) {
        Text("Co nowego", color = Txt, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
        for (r in rels.take(if (open) 6 else 1)) {
            Text(r.version, color = Acc, fontSize = 13.sp, fontWeight = FontWeight.Medium, modifier = Modifier.padding(top = 6.dp))
            Text(r.notes.ifBlank { "(brak opisu)" }, color = Mut, fontSize = 12.sp, maxLines = if (open) Int.MAX_VALUE else 6, overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis)
        }
        if (rels.size > 1 || rels.any { it.notes.lines().size > 6 }) TextButton({ open = !open }) { Text(if (open) "Zwiń" else "Pokaż pełną listę zmian") }
    }
}
