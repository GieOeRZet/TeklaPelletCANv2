package pl.tekla.pellet

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.net.wifi.WifiManager
import android.os.Build
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import org.json.JSONObject

/** Okno parowania z modulem w sieci: haslo urzadzenia (raz) -> staly token. Zapomniane haslo: kod odzyskiwania + nowe haslo. */
@Composable
fun PairDialog(host: String, label: String, close: () -> Unit, done: (Paired) -> Unit) {
    var pw by remember { mutableStateOf("") }; var code by remember { mutableStateOf("") }; var recover by remember { mutableStateOf(false) }; var err by remember { mutableStateOf("") }; var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    AlertDialog(onDismissRequest = { if (!busy) close() }, title = { Text(if (recover) "Odzyskiwanie hasła" else "Sparuj: $label") }, text = {
        Column {
            if (recover) {
                Text("Wpisz kod odzyskiwania zapisany przy konfiguracji modułu i nowe hasło (min. 8 znaków).", color = Mut, fontSize = 13.sp)
                OutlinedTextField(code, { code = it.uppercase() }, label = { Text("Kod odzyskiwania") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            } else Text("Hasło urządzenia jest potrzebne tylko teraz - aplikacja zapamięta zaszyfrowany token, a nie hasło.", color = Mut, fontSize = 13.sp)
            OutlinedTextField(pw, { pw = it }, label = { Text(if (recover) "Nowe hasło urządzenia" else "Hasło urządzenia") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password), modifier = Modifier.fillMaxWidth())
            if (err.isNotEmpty()) Text(err, color = Bad, fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp))
            TextButton({ recover = !recover; err = "" }) { Text(if (recover) "Wróć do parowania" else "Nie pamiętam hasła") }
        }
    }, confirmButton = {
        TextButton({
            busy = true; err = ""
            scope.launch {
                if (recover) { val e = recoverPassword(host, code, pw); if (e != null) { err = e; busy = false; return@launch } }
                val (p, e) = pairDevice(host, pw, Ctl.clientName); busy = false
                if (p != null) done(p) else err = e ?: "Błąd parowania"
            }
        }, enabled = !busy && pw.isNotEmpty() && (!recover || code.isNotBlank())) { Text(if (busy) "…" else if (recover) "Ustaw i sparuj" else "Sparuj") }
    }, dismissButton = { TextButton({ close() }, enabled = !busy) { Text("Anuluj") } })
}

@Composable
fun AppSettings(ui: Ui) {
    val found by Discovery.found.collectAsState()
    var host by remember { mutableStateOf("") }
    var pairing by remember { mutableStateOf<Pair<String, String>?>(null) }
    var forget by remember { mutableStateOf<Paired?>(null) }
    LaunchedEffect(Unit) { Discovery.start(Ctl.ctx) }

    Card("MODUŁY TEKLA PELLET") {
        if (Ctl.devices.isEmpty()) {
            Text("Nie masz jeszcze sparowanego modułu. Aplikacja działa teraz w trybie DEMO.", color = Txt, fontSize = 16.sp, fontWeight = FontWeight.Medium)
            Text("Dodaj własny moduł poniżej. Po udanym sparowaniu DEMO zniknie całkowicie.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp))
        } else {
            Text("Sparowane moduły: ${Ctl.devices.size}. Aktywny: ${Ctl.activeName()}.", color = Mut, fontSize = 13.sp)
        }
        if (Ctl.devices.isNotEmpty()) {
            Spacer(Modifier.height(8.dp))
            for (d in Ctl.devices) Row(
                Modifier.fillMaxWidth().heightIn(min = 56.dp).clickable { Ctl.activate(d.id); ui.go("home") }.padding(horizontal = 4.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Box(Modifier.size(9.dp).background(if (d.id == Ctl.activeId) Okc else Mut, androidx.compose.foundation.shape.RoundedCornerShape(5.dp)))
                Spacer(Modifier.width(10.dp))
                Column(Modifier.weight(1f)) {
                    Text(d.name, color = Txt, fontSize = 15.sp, fontWeight = if (d.id == Ctl.activeId) FontWeight.SemiBold else FontWeight.Normal)
                    Text(d.host + " · " + d.id, color = Mut, fontSize = 11.sp)
                }
                TextButton({ forget = d }) { Text("Usuń", color = Bad) }
            }
        }
    }

    Card("WYKRYJ MODUŁ W SIECI") {
        Text("Tylko moduły TeklaPellet z usługi mDNS _teklapellet._tcp. To nie jest skan sieci Wi‑Fi.", color = Mut, fontSize = 12.sp)
        val fresh = found.values.filter { f -> Ctl.devices.none { it.id == f.id } }
        if (fresh.isEmpty()) {
            Text("Brak nowych modułów.", color = Txt, fontSize = 14.sp, modifier = Modifier.padding(top = 10.dp))
            Text("Telefon i moduł muszą być w tej samej sieci LAN.", color = Mut, fontSize = 11.sp)
        } else {
            for (f in fresh) Row(
                Modifier.fillMaxWidth().heightIn(min = 52.dp).clickable { pairing = f.host to f.name }.padding(horizontal = 4.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(Modifier.weight(1f)) {
                    Text(f.name, color = Txt, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                    Text(f.host + " · fw " + f.fw, color = Mut, fontSize = 11.sp)
                }
                Text("SPARUJ ›", color = Acc, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
            }
        }
    }

    Card("DODAJ ADRES RĘCZNIE") {
        Text("Gdy mDNS nie jest dostępne, podaj adres IP modułu.", color = Mut, fontSize = 12.sp)
        OutlinedTextField(host, { host = it }, label = { Text("Adres IP modułu") }, placeholder = { Text("np. 192.168.1.50") }, singleLine = true, modifier = Modifier.fillMaxWidth().padding(top = 6.dp))
        Button({ pairing = host.trim() to host.trim() }, Modifier.fillMaxWidth().padding(top = 8.dp), enabled = host.trim().isNotEmpty()) { Text("Sprawdź i sparuj") }
    }

    ThemeCard()
    UpdatesCard(ui)
    BleSetupCard(ui)
    BoilerAccessCard(ui)
    ClockCard()
    AppPinCard(ui)

    pairing?.let { (h, n) ->
        PairDialog(h, n, { pairing = null }) { p ->
            pairing = null; Ctl.addPaired(p); ui.toast("Sparowano: ${p.name}"); ui.go("home")
        }
    }

    forget?.let { d ->
        AlertDialog(
            onDismissRequest = { forget = null },
            title = { Text("Usunąć ${d.name}?") },
            text = { Text("Aplikacja zapomni ten moduł. Token pozostaje w module do czasu usunięcia klienta w Konfiguracji modułu ESP.") },
            confirmButton = { TextButton({ Ctl.forget(d.id); forget = null }) { Text("Usuń", color = Bad) } },
            dismissButton = { TextButton({ forget = null }) { Text("Anuluj") } }
        )
    }
}
private fun phoneSsids(c: Context): List<String> = try {
    val ok = c.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED || (Build.VERSION.SDK_INT >= 33 && c.checkSelfPermission(Manifest.permission.NEARBY_WIFI_DEVICES) == PackageManager.PERMISSION_GRANTED)
    @Suppress("DEPRECATION") if (!ok) emptyList() else {
        val w = c.applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
        val cur = w.connectionInfo?.ssid?.trim('"')?.takeIf { it.isNotEmpty() && it != "<unknown ssid>" }
        (listOfNotNull(cur) + w.scanResults.sortedByDescending { it.level }.map { it.SSID }).filter { it.isNotEmpty() }.distinct()
    }
} catch (e: Exception) { emptyList() }

/** Odswieza liste sieci telefonu: prosi system o skan (Android ogranicza czestotliwosc), czeka chwile i czyta wyniki. */
private suspend fun refreshPhoneSsids(c: Context): List<String> {
    try { @Suppress("DEPRECATION") (c.applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager).startScan() } catch (e: Exception) { }
    delay(3000); return phoneSsids(c)
}

@Composable
private fun ClockCard() {
    var on by remember { mutableStateOf(Ctl.autoTime) }
    Card("Zegar kotła") {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) { Text("Automatyczna synchronizacja z telefonem", color = Txt); Text("Domyślnie wyłączona. To zapis do kotła (wymaga tokenu z uprawnieniem zapisu); koryguje zegar przy różnicy powyżej 2 min. Ręcznie: Moduł ESP › Zegar kotła.", color = Mut, fontSize = 12.sp) }
            Switch(on, { on = it; Ctl.autoTime = it })
        }
    }
}

@Composable
private fun BoilerAccessCard(ui: Ui) {
    Card("Poziom dostępu (PIN panelu)") {
        Text("Aktualny poziom: " + BoilerAccess.level() + if (BoilerAccess.dev()) " · opcje deweloperskie włączone" else "", color = Acc, fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp))
        Row(Modifier.padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button({ ui.open(Dlg.Pin) }) { Text("Wpisz PIN") }
            GlassButton({ BoilerAccess.lock(); ui.toast("Poziom 0") }) { Text("Zablokuj", color = Txt) }
        }
    }
}

@Composable
private fun PinField(label: String, v: String, set: (String) -> Unit) = OutlinedTextField(v, set, label = { Text(label) }, singleLine = true, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.NumberPassword), modifier = Modifier.fillMaxWidth())

/** Pierwsza konfiguracja modulu przez Bluetooth: wykrycie -> Wi-Fi (z listy sieci telefonu) + haslo urzadzenia/PIN-y -> modul laczy sie z Wi-Fi, BLE sie wylacza -> aplikacja paruje automatycznie. */
@Composable
fun BleSetupCard(ui: Ui) {
    val scope = rememberCoroutineScope(); val ctx = Ctl.ctx; val devs by Ble.devices.collectAsState(); val clip = LocalClipboardManager.current
    var scanning by remember { mutableStateOf(false) }; var sel by remember { mutableStateOf<BleDev?>(null) }; var info by remember { mutableStateOf<JSONObject?>(null) }
    var ssid by remember { mutableStateOf("") }; var wpw by remember { mutableStateOf("") }; var pw by remember { mutableStateOf("") }
    var useRec by remember { mutableStateOf(false) }; var rec by remember { mutableStateOf("") }; var msg by remember { mutableStateOf("") }; var bad by remember { mutableStateOf(false) }; var busy by remember { mutableStateOf(false) }
    var newCode by remember { mutableStateOf<String?>(null) }; var nets by remember { mutableStateOf<List<String>>(emptyList()) }
    var needSettings by remember { mutableStateOf(false) }
    fun granted(p: String) = ctx.checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED
    // uprawnienia: do samego Bluetooth - "Urzadzenia w poblizu" (Android 12+) albo lokalizacja (starsze); osobno do listy sieci Wi-Fi telefonu (opcjonalne)
    val blePerms = if (Build.VERSION.SDK_INT >= 31) arrayOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT) else arrayOf(Manifest.permission.ACCESS_FINE_LOCATION)
    val wifiPerms = if (Build.VERSION.SDK_INT >= 33) arrayOf(Manifest.permission.NEARBY_WIFI_DEVICES) else arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)
    val allPerms = (blePerms + wifiPerms).distinct()
    fun scan() {
        scanning = Ble.startScan(ctx)
        if (!scanning) { msg = Ble.lastError.ifEmpty { "Nie udało się uruchomić skanowania." } + (if (Build.VERSION.SDK_INT < 31) " Na tym Androidzie skanowanie wymaga też włączonej lokalizacji w telefonie." else ""); bad = true }
        else { msg = ""; needSettings = false; nets = phoneSsids(ctx) }
    }
    fun afterPerms() {
        if (blePerms.all { granted(it) }) scan()
        else { msg = "Bez uprawnienia „Urządzenia w pobliżu” (Bluetooth) nie wykryję modułu. Włącz je w ustawieniach aplikacji."; bad = true; needSettings = true }
    }
    fun requestAndScan() {
        val miss = allPerms.filter { !granted(it) }
        if (miss.isEmpty()) { scan(); return }
        // klasyczna prosba (nie ActivityResult API): FragmentActivity odrzuca kody zadan > 16 bit
        var c: android.content.Context = ctx
        while (c is android.content.ContextWrapper && c !is android.app.Activity) c = c.baseContext
        val act = c as? android.app.Activity
        if (act == null) { msg = "Nie można wyświetlić prośby o uprawnienia. Włącz je w ustawieniach aplikacji."; bad = true; needSettings = true; return }
        PermResult.cb = { afterPerms() }
        try { androidx.core.app.ActivityCompat.requestPermissions(act, miss.toTypedArray(), 77) }
        catch (e: Throwable) { PermResult.cb = null; msg = "Nie można wyświetlić prośby o uprawnienia (" + e.javaClass.simpleName + (e.message?.let { ": " + it.take(80) } ?: "") + "). Włącz je w ustawieniach aplikacji."; bad = true; needSettings = true }
    }
    DisposableEffect(Unit) { onDispose { Ble.stopScan(); PermResult.cb = null } }
    Card("Nowy moduł (Bluetooth)") {
        val setup = info?.optBoolean("setup_needed") == true
        if (newCode != null) {
            Text("Kod odzyskiwania", color = Txt, fontWeight = FontWeight.SemiBold); Text(newCode!!, color = Acc2, fontSize = 20.sp, fontWeight = FontWeight.Bold)
            Text("Zapisz go w bezpiecznym miejscu. Jest widoczny tylko teraz i pozwala ustawić nowe hasło bez fizycznego dostępu do modułu.", color = Mut, fontSize = 12.sp)
            Row { TextButton({ clip.setText(AnnotatedString(newCode!!)) }) { Text("Kopiuj") }; TextButton({ newCode = null }) { Text("Zapisałem") } }
        }
        if (sel == null) {
            Text("Gdy moduł jest nowy albo nie ma Wi-Fi, udostępnia Bluetooth tylko na czas konfiguracji (po połączeniu z siecią Bluetooth się wyłącza).", color = Mut, fontSize = 13.sp)
            Button({ requestAndScan() }, Modifier.fillMaxWidth().padding(top = 8.dp)) { Text(if (scanning) "Szukam… (odśwież)" else "Szukaj modułów") }
            if (needSettings) TextButton({ try { ctx.startActivity(android.content.Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.fromParts("package", ctx.packageName, null)).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (e: Exception) { } }) { Text("Otwórz ustawienia aplikacji") }
            for (d in devs.values.sortedByDescending { it.rssi }) Row(Modifier.fillMaxWidth().heightIn(min = 48.dp).clickable {
                Ble.stopScan(); scanning = false; sel = d; info = null; msg = "Łączę z ${d.name}…"; bad = false
                scope.launch { val s = Ble.Session(ctx, d.address); val e = try { s.connect() } catch (x: Exception) { "Błąd Bluetooth" }; val i = if (e == null) s.info() else null; s.close(); if (i != null) { info = i; msg = "" } else { msg = e ?: "Nie udało się odczytać modułu."; bad = true; sel = null } }
            }.padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) { Text(d.name, color = Txt, modifier = Modifier.weight(1f)); Text("${d.rssi} dBm", color = Mut, fontSize = 12.sp) }
        } else if (info != null) {
            val i = info!!
            Text("${i.optString("name")} · ${i.optString("id")} · fw ${i.optString("fw")}", color = Mut, fontSize = 12.sp)
            if (i.optInt("api") != 2) Text("Niezgodna wersja API modułu.", color = Bad, fontSize = 13.sp)
            Text("Sieć Wi-Fi", color = Txt, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(top = 8.dp))
            LaunchedEffect(sel) { nets = phoneSsids(ctx); val r = refreshPhoneSsids(ctx); if (r.isNotEmpty()) nets = r }
            if (nets.isNotEmpty()) Row(Modifier.fillMaxWidth()) { Column { for (n in nets.take(8)) TextButton({ ssid = n }) { Text(n, color = if (n == ssid) Acc else Txt) } } }
            else Text("Telefon nie podał listy sieci (potrzebna zgoda na lokalizację i włączona lokalizacja w telefonie). Wpisz nazwę sieci ręcznie.", color = Mut, fontSize = 12.sp)
            TextButton({ scope.launch { nets = refreshPhoneSsids(ctx) } }) { Text("Odśwież listę sieci") }
            OutlinedTextField(ssid, { ssid = it }, label = { Text("Nazwa sieci (SSID)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(wpw, { wpw = it }, label = { Text("Hasło Wi-Fi") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth())
            if (setup) {
                Text("Hasło urządzenia służy wyłącznie do konfiguracji modułu. Poziomy dostępu kotła ustawiasz w aplikacji.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 6.dp))
                OutlinedTextField(pw, { pw = it }, label = { Text("Hasło urządzenia (min. 8 znaków)") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth())
            } else {
                if (useRec) { OutlinedTextField(rec, { rec = it.uppercase() }, label = { Text("Kod odzyskiwania") }, singleLine = true, modifier = Modifier.fillMaxWidth()); OutlinedTextField(pw, { pw = it }, label = { Text("Nowe hasło urządzenia") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth()) }
                else OutlinedTextField(pw, { pw = it }, label = { Text("Hasło urządzenia") }, singleLine = true, visualTransformation = PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth())
                TextButton({ useRec = !useRec }) { Text(if (useRec) "Mam hasło" else "Nie pamiętam hasła (kod odzyskiwania)") }
            }
            val ready = !busy && ssid.isNotBlank() && pw.length >= (if (setup || useRec) 8 else 1) && (!useRec || rec.isNotBlank())
            Row(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button({
                    busy = true; bad = false; msg = "Wysyłam konfigurację…"; val d = sel!!; val code = if (setup) newRecoveryCode() else null
                    scope.launch {
                        val j = JSONObject().put("ssid", ssid).put("wifi_pass", wpw)
                        if (setup) j.put("password", pw).put("recovery", code) else if (useRec) j.put("recovery", rec.trim()).put("new_password", pw) else j.put("password", pw)
                        val s = Ble.Session(ctx, d.address); var e = s.connect(); var st = -1
                        if (e == null) { val r = s.provision(j); st = r.first; e = r.second }
                        s.close(); if (e == null) e = bleStateMsg(st)
                        if (e != null) { msg = e; bad = true; busy = false; return@launch }
                        val id = i.optString("id"); if (code != null) newCode = code
                        msg = "Moduł łączy się z Wi-Fi… (do 90 s)"; var p: Paired? = null
                        for (k in 0 until 45) { delay(2000); val f = Discovery.found.value[id]; if (f != null) { val (pp, _) = pairDevice(f.host, pw, Ctl.clientName); if (pp != null) { p = pp; break } } }
                        busy = false
                        if (p != null) { Ctl.addPaired(p); msg = "Gotowe: moduł sparowany."; bad = false; sel = null; info = null; pw = ""; wpw = ""; ui.go("home") } else { msg = "Moduł zapisał konfigurację, ale nie pojawił się w sieci. Sprawdź hasło Wi-Fi i spróbuj „Wykryte w sieci”."; bad = true }
                    }
                }, enabled = ready) { Text(if (busy) "…" else "Skonfiguruj") }
                GlassButton({ sel = null; info = null; msg = "" }, enabled = !busy) { Text("Anuluj", color = Txt) }
            }
        }
        if (msg.isNotEmpty()) Text(msg, color = if (bad) Bad else Mut, fontSize = 13.sp, modifier = Modifier.padding(top = 6.dp))
    }
}

@Composable
private fun ThemeCard() {
    var mode by remember { mutableStateOf(Ctl.themeMode) }
    Card("WYGLĄD") {
        Text("Motyw aplikacji", color = Txt)
        Row(Modifier.fillMaxWidth().padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            for ((v, n) in listOf(0 to "Systemowy", 1 to "Jasny", 2 to "Ciemny")) {
                if (mode == v) Button({ }, Modifier.weight(1f), contentPadding = PaddingValues(horizontal = 4.dp)) { Text(n, fontSize = 13.sp, maxLines = 1, softWrap = false) }
                else GlassButton({ mode = v; Ctl.themeMode = v }, Modifier.weight(1f)) { Text(n, color = Txt, fontSize = 13.sp, maxLines = 1, softWrap = false) }
            }
        }
    }
}

/** Wynik klasycznej prosby o uprawnienia (MainActivity.onRequestPermissionsResult). */
object PermResult { @Volatile var cb: (() -> Unit)? = null }
