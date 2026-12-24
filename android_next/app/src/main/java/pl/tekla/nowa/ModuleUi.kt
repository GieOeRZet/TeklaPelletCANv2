package pl.tekla.nowa

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.net.wifi.WifiManager
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.biometric.BiometricManager
import androidx.biometric.BiometricPrompt
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

// ---- Laczenie z modulem

fun pairSheet(host: String, name: String) { Nav.sheet = { close ->
    var pw by remember { mutableStateOf("") }; var code by remember { mutableStateOf("") }; var rec by remember { mutableStateOf(false) }; var err by remember { mutableStateOf<String?>(null) }; var busy by remember { mutableStateOf(false) }; val scope = rememberCoroutineScope()
    fun go() { if (busy || pw.isEmpty()) return; busy = true; err = null; scope.launch { if (rec) { val e = recoverPassword(host, code, pw); if (e != null) { err = e; busy = false; return@launch } }
        val (p, e) = pairDevice(host, pw, Ctl.clientName); busy = false; if (p != null) { Ctl.addPaired(p); Nav.pick(Tab.HOME); Nav.say("Połączono: ${p.name}"); close() } else err = e } }
    SheetTitle(if (rec) "Nowe hasło modułu" else "Połącz: $name", if (rec) "Podaj kod odzyskiwania zapisany przy konfiguracji i wymyśl nowe hasło." else "Hasło modułu podajesz tylko raz. To samo, którego używasz w obecnej aplikacji.")
    if (rec) Field("Kod odzyskiwania", code) { code = it.uppercase() }
    Field(if (rec) "Nowe hasło, co najmniej 8 znaków" else "Hasło modułu", pw, secret = true, onDone = { go() }) { pw = it }
    err?.let { Note(it, pal.bad) }
    Btn(if (rec) "Ustaw hasło i połącz" else "Połącz", Modifier.fillMaxWidth(), enabled = pw.isNotEmpty() && (!rec || code.isNotBlank()), busy = busy) { go() }
    Btn(if (rec) "Pamiętam hasło" else "Nie pamiętam hasła", Modifier.fillMaxWidth(), Look.BARE) { rec = !rec; err = null }
} }

@Composable
fun ConnectScreen() {
    val found by Discovery.found.collectAsState(); var host by remember { mutableStateOf("") }; LaunchedEffect(Unit) { Discovery.start(Ctl.ctx) }; val fresh = found.values.filter { f -> Ctl.devices.none { it.id == f.id } }
    Page("Połącz z kotłem") {
        Panel {
            Text("W Twojej sieci", color = pal.ink, style = T.title)
            if (fresh.isEmpty()) Row(Modifier.padding(top = 12.dp), verticalAlignment = Alignment.CenterVertically) { if (!Ctl.still) CircularProgressIndicator(Modifier.size(22.dp), color = pal.ink2, strokeWidth = 2.5.dp); Spacer(Modifier.width(14.dp)); Note("Szukam modułu. Telefon musi być w tej samej sieci Wi‑Fi co moduł.") }
            for (f in fresh) Row(Modifier.fillMaxWidth().padding(top = 10.dp).clip(InnerShape).background(pal.raised).clickable { pairSheet(f.host, f.name) }.padding(16.dp), verticalAlignment = Alignment.CenterVertically) { Ico(Glyph.Module, 22.dp); Spacer(Modifier.width(14.dp)); Column(Modifier.weight(1f)) { Text(f.name, color = pal.ink, style = T.strong); Note(f.host + if (f.fw.isNotEmpty()) ", wersja ${f.fw}" else "") }; Ico(Glyph.Next, 18.dp, pal.ink3) }
        }
        Panel { Text("Znam adres", color = pal.ink, style = T.title); Spacer(Modifier.height(10.dp)); Field("Adres modułu", host, hint = "np. 192.168.1.50") { host = it.trim() }; Spacer(Modifier.height(10.dp)); Btn("Dalej", Modifier.fillMaxWidth(), Look.SOFT, enabled = host.isNotEmpty()) { pairSheet(host, host) } }
        Lines({ Line("Nowy moduł", "Pierwsza konfiguracja przez Bluetooth", icon = Glyph.Bluetooth, chevron = true) { Nav.go("bluetooth") } })
        if (Ctl.devices.isNotEmpty()) { Section("Połączone moduły"); LineList(Ctl.devices.map { d -> { Line(d.name, d.host, icon = if (d.id == Ctl.activeId) Glyph.Check else Glyph.Module, end = { IconBtn(Glyph.Trash, "Usuń ${d.name}") { confirmSheet("Usunąć ${d.name}?", "Aplikacja zapomni ten moduł. Żeby wrócić, podasz hasło jeszcze raz.", "Usuń", true) { Ctl.forget(d.id) } } }) { Ctl.activate(d.id); Nav.pick(Tab.HOME) } } }) }
    }
}

private fun phoneSsids(c: Context): List<String> = try {
    val ok = c.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED || (Build.VERSION.SDK_INT >= 33 && c.checkSelfPermission(Manifest.permission.NEARBY_WIFI_DEVICES) == PackageManager.PERMISSION_GRANTED)
    @Suppress("DEPRECATION") if (!ok) emptyList() else { val w = c.applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager; val cur = w.connectionInfo?.ssid?.trim('"')?.takeIf { it.isNotEmpty() && it != "<unknown ssid>" }; (listOfNotNull(cur) + w.scanResults.sortedByDescending { it.level }.map { it.SSID }).filter { it.isNotEmpty() }.distinct() }
} catch (e: Exception) { emptyList() }

/** Wynik klasycznej prosby o uprawnienia (MainActivity.onRequestPermissionsResult). */
object PermResult { @Volatile var cb: (() -> Unit)? = null }

/** Pierwsza konfiguracja modulu przez Bluetooth (docs/API_ESP.md sekcja 12): znajdz -> Wi-Fi i haslo -> modul laczy sie z siecia -> aplikacja sama sie paruje. */
@Composable
fun BluetoothScreen() {
    val scope = rememberCoroutineScope(); val ctx = Ctl.ctx; val act = LocalContext.current; val devs by Ble.devices.collectAsState(); val clip = LocalClipboardManager.current
    var scanning by remember { mutableStateOf(false) }; var sel by remember { mutableStateOf<BleDev?>(null) }; var info by remember { mutableStateOf<JSONObject?>(null) }; var ssid by remember { mutableStateOf("") }; var wpw by remember { mutableStateOf("") }; var pw by remember { mutableStateOf("") }; var useRec by remember { mutableStateOf(false) }; var rec by remember { mutableStateOf("") }
    var msg by remember { mutableStateOf<String?>(null) }; var bad by remember { mutableStateOf(false) }; var busy by remember { mutableStateOf(false) }; var code by remember { mutableStateOf<String?>(null) }; var nets by remember { mutableStateOf(emptyList<String>()) }; var toSettings by remember { mutableStateOf(false) }; var paired by remember { mutableStateOf<Paired?>(null) }
    fun ok(p: String) = ctx.checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED
    val ble = if (Build.VERSION.SDK_INT >= 31) listOf(Manifest.permission.BLUETOOTH_SCAN, Manifest.permission.BLUETOOTH_CONNECT) else listOf(Manifest.permission.ACCESS_FINE_LOCATION); val wifi = if (Build.VERSION.SDK_INT >= 33) listOf(Manifest.permission.NEARBY_WIFI_DEVICES) else listOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)
    fun fail(t: String) { msg = t; bad = true }
    fun scan() { scanning = Ble.startScan(ctx); if (!scanning) fail(Ble.lastError.ifEmpty { "Nie udało się uruchomić wyszukiwania." }) else { msg = null; toSettings = false; nets = phoneSsids(ctx) } }
    fun after() { if (ble.all { ok(it) }) scan() else { fail("Bez zgody na urządzenia w pobliżu nie znajdę modułu. Włącz ją w ustawieniach aplikacji."); toSettings = true } }
    fun ask() { val miss = (ble + wifi).distinct().filter { !ok(it) }; if (miss.isEmpty()) { scan(); return }; val a = act as? android.app.Activity ?: return fail("Nie mogę poprosić o zgodę. Włącz ją w ustawieniach aplikacji.")
        PermResult.cb = { after() }; try { androidx.core.app.ActivityCompat.requestPermissions(a, miss.toTypedArray(), 77) } catch (e: Exception) { PermResult.cb = null; fail("Nie mogę poprosić o zgodę. Włącz ją w ustawieniach aplikacji."); toSettings = true } }
    DisposableEffect(Unit) { onDispose { Ble.stopScan(); PermResult.cb = null } }
    fun send(i: JSONObject, d: BleDev, setup: Boolean) { busy = true; bad = false; msg = "Wysyłam ustawienia…"; val newCode = if (setup) newRecoveryCode() else null
        scope.launch {
            val j = JSONObject().put("ssid", ssid).put("wifi_pass", wpw); if (setup) j.put("password", pw).put("recovery", newCode) else if (useRec) j.put("recovery", rec.trim()).put("new_password", pw) else j.put("password", pw)
            val s = Ble.Session(ctx, d.address); var e = s.connect(); var st = -1; if (e == null) { val r = s.provision(j); st = r.first; e = r.second }; s.close(); if (e == null) e = bleStateMsg(st)
            if (e != null) { fail(e); busy = false; return@launch }
            if (newCode != null) code = newCode; msg = "Moduł łączy się z Wi‑Fi. To może potrwać do 90 sekund."; val id = i.optString("id"); var p: Paired? = null
            for (k in 0 until 45) { delay(2000); val f = Discovery.found.value[id]; if (f != null) { p = pairDevice(f.host, pw, Ctl.clientName).first; if (p != null) break } }
            busy = false; if (p != null) { paired = p; msg = null } else fail("Moduł zapisał ustawienia, ale nie widzę go w sieci. Sprawdź hasło Wi‑Fi i spróbuj jeszcze raz.")
        } }
    Page("Nowy moduł") {
        val i = info; val d = sel; val done = paired
        code?.let { c -> Panel { Text("Kod odzyskiwania", color = pal.ink, style = T.title); Spacer(Modifier.height(8.dp)); Text(c, color = pal.ink, style = figure(26.sp)); Spacer(Modifier.height(6.dp)); Note("Zapisz go teraz. Pozwoli ustawić nowe hasło, gdy zapomnisz obecnego. Nie pokażę go ponownie."); Spacer(Modifier.height(10.dp)); Btn("Kopiuj", look = Look.SOFT, icon = Glyph.Copy) { clip.setText(AnnotatedString(c)); Nav.say("Skopiowano") } } }
        if (done != null) { Panel { Text("Gotowe", color = pal.ink, style = T.title); Note("${done.name} jest w Twojej sieci."); Spacer(Modifier.height(12.dp)); Btn("Przejdź do kotła", Modifier.fillMaxWidth()) { Ctl.addPaired(done); Nav.pick(Tab.HOME) } }; return@Page }
        if (d == null) Panel {
            Text("Znajdź moduł", color = pal.ink, style = T.title); Spacer(Modifier.height(4.dp)); Note("Moduł bez Wi‑Fi włącza Bluetooth na czas konfiguracji. Podejdź do niego z telefonem."); Spacer(Modifier.height(12.dp)); Btn(if (scanning) "Szukam… dotknij, by zacząć od nowa" else "Szukaj", Modifier.fillMaxWidth(), icon = Glyph.Bluetooth) { ask() }
            for (x in devs.values.sortedByDescending { it.rssi }) Row(Modifier.fillMaxWidth().padding(top = 10.dp).clip(InnerShape).background(pal.raised).clickable { Ble.stopScan(); scanning = false; sel = x; info = null; msg = "Łączę z ${x.name}…"; bad = false
                scope.launch { val s = Ble.Session(ctx, x.address); val e = try { s.connect() } catch (_: Exception) { "Błąd Bluetooth" }; val r = if (e == null) s.info() else null; s.close(); if (r != null) { info = r; msg = null; try { @Suppress("DEPRECATION") (ctx.getSystemService(Context.WIFI_SERVICE) as WifiManager).startScan() } catch (_: Exception) { }; delay(3000); phoneSsids(ctx).takeIf { it.isNotEmpty() }?.let { nets = it } } else { fail(e ?: "Nie udało się odczytać modułu."); sel = null } } }.padding(16.dp)) { Text(x.name, Modifier.weight(1f), color = pal.ink, style = T.strong); Note("${x.rssi} dBm") }
        }
        else if (i != null) Panel {
            val setup = i.optBoolean("setup_needed"); Text(i.optString("name", d.name), color = pal.ink, style = T.title); Note("Wersja ${i.optString("fw")}"); if (i.optInt("api") != 2) { Spacer(Modifier.height(8.dp)); Note("Ta wersja modułu nie pasuje do aplikacji.", pal.bad) }
            Spacer(Modifier.height(12.dp)); FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { for (n in nets.take(8)) Text(n, Modifier.clip(CircleShape).background(if (n == ssid) pal.ink else pal.raised).clickable { ssid = n }.padding(horizontal = 16.dp, vertical = 11.dp), color = if (n == ssid) pal.onInk else pal.ink, style = T.small) }
            Spacer(Modifier.height(10.dp)); Field("Nazwa sieci Wi‑Fi", ssid) { ssid = it }; Spacer(Modifier.height(8.dp)); Field("Hasło Wi‑Fi", wpw, secret = true) { wpw = it }; Spacer(Modifier.height(8.dp))
            if (useRec && !setup) { Field("Kod odzyskiwania", rec) { rec = it.uppercase() }; Spacer(Modifier.height(8.dp)) }
            Field(if (setup) "Wymyśl hasło modułu, co najmniej 8 znaków" else if (useRec) "Nowe hasło modułu" else "Hasło modułu", pw, secret = true) { pw = it }
            if (!setup) Btn(if (useRec) "Pamiętam hasło" else "Nie pamiętam hasła", look = Look.BARE) { useRec = !useRec }
            Spacer(Modifier.height(12.dp)); Btn("Skonfiguruj", Modifier.fillMaxWidth(), enabled = ssid.isNotBlank() && pw.length >= (if (setup || useRec) 8 else 1) && (!useRec || rec.isNotBlank()), busy = busy) { send(i, d, setup) }
            if (!busy) Btn("Wybierz inny moduł", Modifier.fillMaxWidth(), Look.BARE) { sel = null; info = null; msg = null }
        }
        msg?.let { Notice(it, if (bad) Glyph.Alert else Glyph.Info, if (bad) pal.bad else pal.ink2, if (toSettings) "Ustawienia" else null) { try { ctx.startActivity(android.content.Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.fromParts("package", ctx.packageName, null)).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (_: Exception) { } } }
    }
}

// ---- Modul: stan i operacje serwisowe (haslo modulu, wazne 5 min po stronie modulu)

/** Wykonaj operacje serwisowa; gdy trzeba, najpierw zapytaj o haslo modulu. */
fun withService(b: Boiler, act: () -> Unit) { if (b.src.serviceUnlocked) act() else Nav.sheet = { close -> var pw by remember { mutableStateOf("") }; var err by remember { mutableStateOf<String?>(null) }; var busy by remember { mutableStateOf(false) }; val scope = rememberCoroutineScope()
    fun go() { if (busy || pw.isEmpty()) return; busy = true; scope.launch { err = b.src.serviceUnlock(pw); busy = false; if (err == null) { Nav.sheet = null; act() } } }
    SheetTitle("Podaj hasło modułu", "Jest potrzebne do zmiany ustawień samego modułu."); Field("Hasło modułu", pw, secret = true, onDone = { go() }) { pw = it; err = null }; err?.let { Note(it, pal.bad) }; Btn("Dalej", Modifier.fillMaxWidth(), enabled = pw.isNotEmpty(), busy = busy) { go() } } }

/** Jedno pole tekstowe i jeden zapis w arkuszu. */
private fun textSheet(title: String, sub: String?, label: String, yes: String, secret: Boolean = false, min: Int = 1, start: String = "", run: suspend (String) -> String?, done: String) { Nav.sheet = { close -> var t by remember { mutableStateOf(start) }; var err by remember { mutableStateOf<String?>(null) }; var busy by remember { mutableStateOf(false) }; val scope = rememberCoroutineScope()
    SheetTitle(title, sub); Field(label, t, secret = secret) { t = it; err = null }; err?.let { Note(it, pal.bad) }; Btn(yes, Modifier.fillMaxWidth(), enabled = t.length >= min, busy = busy) { busy = true; scope.launch { err = run(t); busy = false; if (err == null) { Nav.say(done); close() } } } } }

@Composable
fun ModuleScreen() {
    val b = boiler; val src = b.src; val scope = Ctl.scope; var diag by remember { mutableStateOf<List<Pair<String, String>>>(emptyList()) }; LaunchedEffect(src) { while (true) { diag = src.diag(); delay(5000) } }; val clip = LocalClipboardManager.current
    fun run(done: String, f: suspend () -> String?) { scope.launch { val e = f(); Nav.say(e ?: done, bad = e != null) } }
    Page("Moduł") {
        Panel { Row(verticalAlignment = Alignment.CenterVertically) { Dot(if (b.connected) pal.ok else pal.bad, 11.dp); Spacer(Modifier.width(12.dp)); Column(Modifier.weight(1f)) { Text(Ctl.activeName(), color = pal.ink, style = T.title); Note(if (b.connected) "Połączono" else "Nie odpowiada. Pokazuję ostatnie znane wartości.") }; Btn("Zmień", look = Look.SOFT) { Nav.go("connect") } } }
        if (diag.isNotEmpty()) LineList(diag.map { (l, v) -> { Line(l, value = v) } })
        Section("Zegar kotła")
        var auto by remember { mutableStateOf(Ctl.autoTime) }
        Lines({ Line("Ustaw zegar kotła z telefonu", "Od zegara zależą plany tygodnia", icon = Glyph.Clock) { confirmSheet("Ustawić zegar kotła?", "Kocioł dostanie godzinę z telefonu.", "Ustaw zegar") { run("Zegar kotła ustawiony") { src.syncClockNow() } } } },
            { Line("Pilnuj zegara automatycznie", "Poprawia zegar, gdy różni się o ponad 2 minuty", end = { Toggle(auto) { auto = it; Ctl.autoTime = it } }) })
        Section("Sieć")
        Lines({ Line("Wi‑Fi", "Zmień sieć modułu", icon = Glyph.Wifi, chevron = true) { withService(b) { wifiSheet(b) } } }, { Line("Adres IP", "Automatyczny lub stały", icon = Glyph.Net, chevron = true) { withService(b) { scope.launch { val i = src.ipInfo(); if (i == null) Nav.say("Nie udało się odczytać adresu.", bad = true) else ipSheet(b, i) } } } })
        Section("Dostęp")
        Lines({ Line("Połączone urządzenia", "Telefony i Home Assistant", icon = Glyph.Phone, chevron = true) { withService(b) { clientsSheet(b) } } },
            { Line("Zmień hasło modułu", icon = Glyph.Key, chevron = true) { withService(b) { textSheet("Nowe hasło modułu", "Urządzenia już połączone zostają połączone.", "Hasło, co najmniej 8 znaków", "Zmień hasło", true, 8, run = { src.changePassword(it) }, done = "Hasło zmienione") } } },
            { Line("Nowy kod odzyskiwania", "Na wypadek zapomnienia hasła", icon = Glyph.Key, chevron = true) { withService(b) { val c = newRecoveryCode(); confirmSheet("Utworzyć nowy kod?", "Poprzedni kod przestanie działać.", "Utwórz kod") { scope.launch { val e = src.setRecovery(c); if (e != null) Nav.say(e, bad = true) else Nav.sheet = { close -> SheetTitle("Zapisz ten kod", "Nie pokażę go ponownie."); Text(c, color = pal.ink, style = figure(27.sp)); Btn("Kopiuj", Modifier.fillMaxWidth(), Look.SOFT, Glyph.Copy) { clip.setText(AnnotatedString(c)); Nav.say("Skopiowano") }; Btn("Zapisałem", Modifier.fillMaxWidth()) { close() } } } } } } },
            { Line("Nazwa modułu", icon = Glyph.Pencil, chevron = true) { withService(b) { textSheet("Nazwa modułu", null, "Do 23 znaków", "Zapisz", start = Ctl.activeName().take(23), run = { src.setDeviceName(it.trim().take(23)) }, done = "Nazwa zapisana") } } })
        Section("Diagnostyka")
        Lines({ Line("Sieć CAN", "Urządzenia na magistrali kotła", icon = Glyph.Net, chevron = true) { Nav.go("network") } }, { Line("Dziennik", icon = Glyph.Log, chevron = true) { Nav.go("log") } },
            { Line("Uruchom moduł ponownie", "Kocioł pracuje dalej", icon = Glyph.Refresh) { withService(b) { confirmSheet("Uruchomić moduł ponownie?", "Połączenie wróci po kilkunastu sekundach. Kocioł pracuje dalej.", "Uruchom ponownie") { run("Moduł uruchamia się ponownie") { src.restart("") } } } } },
            { Line("Przywróć ustawienia fabryczne modułu", icon = Glyph.Trash) { withService(b) { confirmSheet("Wyczyścić moduł?", "Skasuje hasło, Wi‑Fi i wszystkie połączone urządzenia. Trzeba będzie skonfigurować go od nowa przez Bluetooth.", "Wyczyść moduł", true) { run("Moduł wyczyszczony") { src.factoryReset("") } } } } })
    }
}

private fun wifiSheet(b: Boiler) { Nav.sheet = { close -> var nets by remember { mutableStateOf<List<Pair<String, Int>>?>(null) }; var ssid by remember { mutableStateOf("") }; var pw by remember { mutableStateOf("") }; var err by remember { mutableStateOf<String?>(null) }; var busy by remember { mutableStateOf(false) }; var now by remember { mutableStateOf("") }; val scope = rememberCoroutineScope()
    LaunchedEffect(Unit) { now = b.src.wifiStatus().removeSuffix(" ●").removeSuffix(" ○"); nets = b.src.wifiScan() }
    SheetTitle("Wi‑Fi modułu", if (now.isEmpty()) null else "Teraz: $now")
    if (nets == null) Note("Moduł szuka sieci…") else Column(Modifier.clip(InnerShape).background(pal.raised.copy(alpha = .55f))) { for ((n, r) in nets!!.take(8)) Row(Modifier.fillMaxWidth().clickable { ssid = n }.padding(horizontal = 16.dp, vertical = 13.dp)) { Text(n, Modifier.weight(1f), color = pal.ink, style = if (n == ssid) T.strong else T.body); if (n == ssid) Ico(Glyph.Check, 20.dp) else Note("$r dBm") } }
    Field("Nazwa sieci", ssid) { ssid = it }; Field("Hasło sieci", pw, secret = true) { pw = it }; err?.let { Note(it, pal.bad) }
    Btn("Połącz moduł z tą siecią", Modifier.fillMaxWidth(), enabled = ssid.isNotBlank(), busy = busy) { busy = true; scope.launch { err = b.src.wifiSave(ssid, pw); busy = false; if (err == null) { Nav.say("Moduł przełącza sieć"); close() } } } } }

private fun ipSheet(b: Boiler, i: IpInfo) { Nav.sheet = { close -> var dh by remember { mutableStateOf(i.dhcp) }; val f = remember { mutableStateListOf(i.ip, i.mask, i.gw, i.dns1, i.dns2) }; var err by remember { mutableStateOf<String?>(null) }; var busy by remember { mutableStateOf(false) }; val scope = rememberCoroutineScope()
    SheetTitle("Adres IP modułu", "Po zmianie aplikacja sprawdzi nowy adres. Jeśli się nie połączy w minutę, moduł wróci do poprzedniego."); Segments(listOf(Seg(1, "Automatyczny"), Seg(0, "Stały")), if (dh) 1 else 0) { dh = it == 1 }
    if (!dh) for ((k, l) in listOf("Adres", "Maska", "Brama", "DNS 1", "DNS 2 (opcjonalnie)").withIndex()) Field(l, f[k]) { f[k] = it.trim() } else Note("Teraz: ${i.ip}")
    err?.let { Note(it, pal.bad) }; Btn("Zastosuj", Modifier.fillMaxWidth(), busy = busy) { busy = true; scope.launch { err = b.src.ipApply(IpInfo(dh, f[0], f[1], f[2], f[3], f[4])); busy = false; if (err == null) { Nav.say("Adres zmieniony"); close() } } } } }

private fun clientsSheet(b: Boiler) { Nav.sheet = { _ -> var l by remember { mutableStateOf<List<ClientRow>?>(null) }; var rev by remember { mutableIntStateOf(0) }; val scope = rememberCoroutineScope(); LaunchedEffect(rev) { l = b.src.clients() }
    SheetTitle("Połączone urządzenia", "Przełącznik decyduje, czy urządzenie może zmieniać ustawienia kotła."); if (l == null) Note("Czytam…")
    for (c in l ?: emptyList()) Row(verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text(c.name, color = pal.ink, style = T.body); Note(if (c.write) "może zmieniać" else "tylko podgląd") }; Toggle(c.write) { w -> scope.launch { b.src.setClientWrite(c.i, w)?.let { Nav.say(it, bad = true) }; rev++ } }; IconBtn(Glyph.Trash, "Odłącz ${c.name}") { scope.launch { b.src.revokeClient(c.i)?.let { Nav.say(it, bad = true) }; rev++ } } } } }

@Composable
fun InternetScreen() { val b = boiler; Probe(BoilerWifiText.SSID); Probe(BoilerWifiText.KEY); val ssid = BoilerWifiText.decode(BoilerWifiText.SSID.map { b.raw(it) }); val key = BoilerWifiText.decode(BoilerWifiText.KEY.map { b.raw(it) }); var show by remember { mutableStateOf(false) }
    fun edit(title: String, pids: List<String>, cur: String) { Nav.sheet = { close -> var t by remember { mutableStateOf(cur) }; SheetTitle(title, "Do ${BoilerWifiText.MAX} znaków, bez polskich liter."); Field(title, t) { t = PanelCharsets.filter(it, BoilerWifiText.MAX) }
        Btn("Zapisz", Modifier.fillMaxWidth(), enabled = t != cur) { val w = BoilerWifiText.encode(t); val o = BoilerWifiText.encode(cur); Ctl.scope.launch { val ch = pids.indices.filter { w[it] != o[it] }.map { pids[it] to w[it] }; if (b.put(ch)) { val back = b.src.read(pids); Extra.put(b.src, back); if (pids.indices.all { back[pids[it]] == w[it] }) Nav.say("Zapisano") else Nav.say("Kocioł nie potwierdził zapisu. Sprawdź wartość.", bad = true) } }; close() } } }
    Page("Wi‑Fi panelu kotła") { Note("Sieć, z którą łączy się sam kocioł, bez naszego modułu.", modifier = Modifier.padding(horizontal = 6.dp))
        Lines({ Line("Nazwa sieci", value = ssid?.ifEmpty { "brak" } ?: "…") { if (ssid != null) edit("Nazwa sieci", BoilerWifiText.SSID, ssid) } }, { Line("Hasło", value = if (key == null) "…" else if (show) key else if (key.isEmpty()) "brak" else "••••••", end = { Btn(if (show) "Ukryj" else "Pokaż", look = Look.BARE) { show = !show } }) { if (key != null) edit("Hasło sieci", BoilerWifiText.KEY, key) } }) } }

// ---- Aktualizacje: telefon pobiera firmware i wgrywa je do modulu
@Composable
fun UpdatesScreen() {
    val b = boiler; val src = b.src; val scope = rememberCoroutineScope(); var app by remember { mutableStateOf<Updates.Release?>(null) }; var fw by remember { mutableStateOf(emptyList<Updates.Release>()) }; var now by remember { mutableStateOf<String?>(null) }; var checked by remember { mutableStateOf(false) }; var busy by remember { mutableStateOf(false) }; var status by remember { mutableStateOf<String?>(null) }; var prog by remember { mutableStateOf<Float?>(null) }
    fun check(force: Boolean) { scope.launch { checked = false; app = Updates.latest(force); fw = Updates.firmwareReleases(force); now = src.moduleFw(); checked = true } }; LaunchedEffect(src) { check(false) }
    fun install(ver: String?, load: suspend () -> Pair<ByteArray?, String?>) = withService(b) { busy = true; status = "Pobieram…"; prog = 0f; scope.launch { val (bin, e) = load(); prog = null; if (bin == null) status = e else { val r = src.fwInstall(bin, ver) { status = it }; status = r ?: "Moduł działa na wersji ${src.moduleFw() ?: ver ?: "?"}"; now = src.moduleFw() }; busy = false } }
    val file = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { u -> if (u != null) install(null) { val d = withContext(Dispatchers.IO) { try { Ctl.ctx.contentResolver.openInputStream(u)?.use { it.readBytes() } } catch (_: Exception) { null } }; if (d == null || d.size !in 1_000_000..1_900_000 || (d[0].toInt() and 0xFF) != 0xE9) null to "To nie wygląda na plik modułu (tekla_pellet.bin)." else d to null } }
    Page("Aktualizacje") {
        val an = Updates.appUpdate(app)
        Panel { Text("Aplikacja", color = pal.ink, style = T.title); Note("Masz ${BuildConfig.VERSION_NAME}" + if (!checked) ", sprawdzam…" else if (an) ", jest ${app!!.version}" else ", najnowsza"); if (an) { Spacer(Modifier.height(12.dp)); Btn("Pobierz ${app!!.version}", Modifier.fillMaxWidth(), icon = Glyph.Download) { Updates.openDownload(app!!) }; if (app!!.notes.isNotBlank()) { Spacer(Modifier.height(10.dp)); Note(app!!.notes) } } }
        if (src.isDemo) Panel { Text("Moduł", color = pal.ink, style = T.title); Note("Połącz się z modułem, żeby sprawdzić jego wersję.") } else Panel {
            val last = fw.firstOrNull()?.version; val c = now; val nw = last != null && c != null && Updates.newer(last, c)
            Text("Moduł", color = pal.ink, style = T.title); Note(if (!checked) "Sprawdzam…" else if (c == null) "Moduł nie odpowiada" else "Ma $c" + if (last == null) ", nie mogę sprawdzić nowszej" else if (nw) ", jest $last" else ", najnowsza")
            if (nw) { Spacer(Modifier.height(12.dp)); Btn("Zaktualizuj do $last", Modifier.fillMaxWidth(), icon = Glyph.Download, busy = busy) { install(last) { Updates.downloadFirmware(last!!) { prog = it / 100f } } }; fw.first().notes.takeIf { it.isNotBlank() }?.let { Spacer(Modifier.height(10.dp)); Note(it) } }
            prog?.let { Spacer(Modifier.height(12.dp)); LinearProgressIndicator({ it }, Modifier.fillMaxWidth(), color = pal.ink, trackColor = pal.raised) }; status?.let { Spacer(Modifier.height(10.dp)); Text(it, color = pal.ink, style = T.small) }
            Spacer(Modifier.height(12.dp)); Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Btn("Inna wersja", Modifier.weight(1f), Look.SOFT, enabled = fw.isNotEmpty() && !busy) { Nav.sheet = { close -> SheetTitle("Wybierz wersję"); Column { for (r in fw.take(12)) Text(r.version + if (r.version == c) "  (zainstalowana)" else "", Modifier.fillMaxWidth().clickable { close(); install(r.version) { Updates.downloadFirmware(r.version) { prog = it / 100f } } }.padding(vertical = 14.dp), color = pal.ink, style = T.body) } } }; Btn("Z pliku", Modifier.weight(1f), Look.SOFT, enabled = !busy) { file.launch(arrayOf("*/*")) } }
            Spacer(Modifier.height(10.dp)); Note("Telefon pobiera plik i wgrywa go do modułu. Gdy nowa wersja nie wstanie, moduł wraca do poprzedniej.")
        }
        if (BoilerAccess.dev() && !src.isDemo) Lines({ Line("Kanał BETA modułu", "Wersje próbne", icon = Glyph.Hammer) { scope.launch { val r = Updates.betaFirmware(); if (r == null) Nav.say("Nie ma teraz wersji BETA.") else install(r.version) { Updates.downloadFirmware(r.version, Updates.BETA_URL) { prog = it / 100f } } } } })
        Btn(if (checked) "Sprawdź ponownie" else "Sprawdzam…", Modifier.fillMaxWidth(), Look.SOFT, Glyph.Refresh, enabled = checked && !busy) { check(true) }
    }
}

// ---- Aplikacja: wyglad i blokada
@Composable
fun AppScreen() {
    val act = LocalContext.current; var set by remember { mutableStateOf(AppLock.isSet()) }; var bio by remember { mutableStateOf(AppLock.biometricEnabled()) }
    Page("Wygląd i blokada") {
        Panel { Text("Motyw", color = pal.ink, style = T.title); Spacer(Modifier.height(12.dp)); Segments(listOf(Seg(0, "Jak telefon", Glyph.Phone), Seg(1, "Jasny", Glyph.Sun), Seg(2, "Ciemny", Glyph.Moon)), Ctl.theme) { Ctl.pickTheme(it) } }
        Section("Blokada aplikacji")
        LineList(listOfNotNull<@Composable () -> Unit>(
            { Line(if (set) "Zmień PIN aplikacji" else "Ustaw PIN aplikacji", "Pyta przy każdym otwarciu. To nie jest PIN kotła.", icon = Glyph.Lock, chevron = true) { textSheet("PIN aplikacji", "Od 4 do 12 cyfr.", "PIN", "Ustaw PIN", true, 4, run = { t -> if (t.length !in 4..12 || t.any { !it.isDigit() }) "Wpisz od 4 do 12 cyfr." else { AppLock.set(t); Ctl.unlocked = true; set = true; null } }, done = "PIN ustawiony") } },
            if (set) ({ Line("Odcisk palca lub twarz", icon = Glyph.Finger, end = { Toggle(bio) { w -> if (w && BiometricManager.from(act).canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_WEAK) != BiometricManager.BIOMETRIC_SUCCESS) Nav.say("Ten telefon nie ma ustawionej biometrii.", bad = true) else { bio = w; AppLock.setBiometric(w) } } }) }) else null,
            if (set) ({ Line("Wyłącz blokadę", icon = Glyph.Unlock) { AppLock.clear(); set = false; bio = false; Nav.say("Blokada wyłączona") } }) else null))
        if (Ctl.devices.isNotEmpty() && !boiler.src.isDemo) { Section("Pokaz"); Lines({ Line("Pokaż dane przykładowe", "Do obejrzenia aplikacji bez kotła", icon = Glyph.Info, chevron = true) { Ctl.useDemo(); Nav.pick(Tab.HOME) } }) }
    }
}

@Composable
fun LockScreen() {
    val act = LocalContext.current; var pin by remember { mutableStateOf("") }; var err by remember { mutableStateOf<String?>(null) }
    fun finger() { val a = act as? androidx.fragment.app.FragmentActivity ?: return; BiometricPrompt(a, object : BiometricPrompt.AuthenticationCallback() { override fun onAuthenticationSucceeded(r: BiometricPrompt.AuthenticationResult) { Ctl.unlocked = true }; override fun onAuthenticationError(c: Int, m: CharSequence) { if (c != BiometricPrompt.ERROR_NEGATIVE_BUTTON && c != BiometricPrompt.ERROR_USER_CANCELED) err = m.toString() } })
        .authenticate(BiometricPrompt.PromptInfo.Builder().setTitle("Odblokuj PelletCAN").setNegativeButtonText("Wpiszę PIN").build()) }
    LaunchedEffect(Unit) { if (AppLock.biometricEnabled()) finger() }
    fun go() { val e = AppLock.check(pin); if (e == null) Ctl.unlocked = true else { err = e; pin = "" } }
    Column(Modifier.fillMaxSize().systemBarsPadding().imePadding().padding(32.dp), verticalArrangement = Arrangement.spacedBy(14.dp, Alignment.CenterVertically), horizontalAlignment = Alignment.CenterHorizontally) {
        Ico(Glyph.Flame, 44.dp, pal.ember); Text("Podaj PIN aplikacji", color = pal.ink, style = T.head, textAlign = TextAlign.Center); Field("PIN", pin, Modifier.widthIn(max = 320.dp), secret = true, digits = true, onDone = { go() }) { pin = it.filter(Char::isDigit).take(12); err = null }; err?.let { Note(it, pal.bad) }
        Btn("Odblokuj", Modifier.widthIn(max = 320.dp).fillMaxWidth(), enabled = pin.length >= 4) { go() }; if (AppLock.biometricEnabled()) Btn("Odcisk palca", look = Look.BARE, icon = Glyph.Finger) { finger() }
    }
}

/** Po awarii: pokazuje zapisana przyczyne, nic nie wysyla. */
@Composable
fun CrashNotice() { val clip = LocalClipboardManager.current; LaunchedEffect(Unit) { val t = CrashLog.read(Ctl.ctx) ?: return@LaunchedEffect; CrashLog.clear(Ctl.ctx)
    Nav.sheet = { close -> SheetTitle("Aplikacja zamknęła się poprzednio", "Zapisałem przyczynę. Skopiuj ją i prześlij, żeby poprawić błąd."); Text(t.take(900), color = pal.ink2, style = T.tiny); Btn("Kopiuj przyczynę", Modifier.fillMaxWidth(), icon = Glyph.Copy) { clip.setText(AnnotatedString(t)); Nav.say("Skopiowano"); close() } } } }
