package pl.tekla.pellet

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.TimeUnit
import kotlin.math.sin

class ClientRow(val i: Int, val name: String, val write: Boolean)
class IpInfo(val dhcp: Boolean, val ip: String, val mask: String, val gw: String, val dns1: String, val dns2: String)
/** Teksty alarmow panelu (kod -> PL) z assets/alarm_codes.json (ta sama lista co w integracji HA; firmware nie wysyla tekstu). */
object AlarmTexts {
    private val m: Map<String, String> by lazy { try { val j = JSONObject(Ctl.ctx.assets.open("alarm_codes.json").bufferedReader().use { it.readText() }); j.keys().asSequence().associateWith { k -> j.optString(k) } } catch (e: Throwable) { emptyMap() } }
    fun text(code: Int): String = m[code.toString()] ?: ""
}
class AlarmRow(val n: Int, val code: Int, val text: String, val state: String, val active: Boolean = false, val unconfirmed: Boolean = false)   // marker na Pulpicie i przycisk POTWIERDZ: aktywny albo niepotwierdzony (regula panelu)
class NodeRow(val node: Int, val name: String, val state: String)

/** Zrodlo danych: tryb demo (wbudowane dane) albo urzadzenie ESP (REST). UI jest identyczne dla obu. */
interface DataSource {
    val isDemo: Boolean
    val values: StateFlow<Map<String, Double>>
    val connected: StateFlow<Boolean>
    /** false = modul odpowiada, ale kociol milczy na magistrali CAN (GET /api/info, pole "can"): wartosci na ekranie sa nieaktualne. */
    val boilerOk: StateFlow<Boolean>
    val level: StateFlow<Int>
    val fullMode: StateFlow<Boolean>
    /** Parametry uznane przez modul za nieobecne w kotle (np. starszy firmware kotla): pole "absent" odpowiedzi. Tylko w pamieci (nie zapisywane), aktualizowane przy kazdym odczycie; starszy modul bez pola = zawsze puste. */
    val absent: StateFlow<Set<String>>
    suspend fun read(pids: List<String>): Map<String, Double>
    suspend fun write(pid: String, v: Double): String?            // null = OK, inaczej komunikat bledu
    suspend fun alarms(): List<AlarmRow>?   // null = nie udalo sie odczytac (brak modulu/CAN); pusta lista = historia pusta
    suspend fun alarmAck(n: Int): String?                          // potwierdzenie alarmu (POST /api/alarms/ack, token z zapisem); null = OK
    suspend fun network(): List<NodeRow>
    suspend fun wifiStatus(): String
    suspend fun wifiScan(): List<Pair<String, Int>>
    suspend fun wifiSave(ssid: String, pass: String): String?
    suspend fun antenna(): Antenna?                              // antena Wi-Fi modulu; null = brak odpowiedzi albo firmware < 0.5.59
    suspend fun antennaSet(external: Boolean): String?           // czeka na wynik proby (do 45 s, modul sam wraca do poprzedniej anteny); null = przelaczono
    suspend fun changePassword(newPw: String): String?
    suspend fun restart(password: String): String?
    suspend fun factoryReset(password: String): String?
    suspend fun log(): List<String>
    suspend fun serviceUnlock(password: String): String?          // odblokowanie operacji serwisowych modulu (haslo, 5 min)
    val serviceUnlocked: Boolean
    suspend fun clients(): List<ClientRow>
    suspend fun revokeClient(i: Int): String?
    suspend fun setClientWrite(i: Int, write: Boolean): String?   // uprawnienie zapisu tokenu klienta (odblokowanie serwisowe)
    suspend fun setDeviceName(name: String): String?
    suspend fun setRecovery(code: String): String?
    suspend fun syncClockNow(): String?                          // reczne ustawienie zegara kotla z telefonu (wymaga tokenu z zapisem)
    suspend fun devUnlock(password: String): String?            // konto DEV (osobne haslo modulu) - opcje BETA/OTA
    suspend fun fwUpdateInfo(): Triple<String, String, Boolean>?   // (wersja modulu, ostatnie wydanie, dostepna aktualizacja)
    suspend fun fwUpdateStart(): String?                           // modul sam pobiera wydanie (wymaga tokenu z zapisem); null = rozpoczeto
    suspend fun moduleFw(): String?                                // wersja firmware modulu (GET /api/info); null = brak odpowiedzi
    suspend fun fwInstall(bin: ByteArray, expected: String?, onProgress: (FwProgress) -> Unit): String?   // expected = oczekiwana wersja (null: plik wybrany recznie - wystarczy, ze modul wstanie); wgranie pliku firmware z telefonu (POST /api/ota/fw, wymaga odblokowania operacji serwisowych); null = sukces
    suspend fun fwUpdateStatus(): Pair<Int, String>?               // (stan 0-5, komunikat)
    suspend fun betaInfo(): Pair<String, String>?               // (wersja pracujaca, wersja w kanale BETA)
    suspend fun betaStart(): String?
    suspend fun betaStatus(): Pair<Int, String>?                // (stan 0-5, komunikat)
    suspend fun ipInfo(): IpInfo?
    suspend fun ipApply(i: IpInfo): String?                      // zmiana adresu IP z potwierdzeniem z nowego adresu (inaczej modul wraca do starych ustawien)
    fun close()
}

/** Antena Wi-Fi modulu (GET /api/antenna): pracujaca, trwajaca proba, wynik ostatniej (ok, no_link, weaker, none) i sygnal [dBm, 0 = nieznany]. */
data class Antenna(val external: Boolean, val trial: Boolean, val result: String, val rssi: Int, val before: Int, val after: Int)

/** Demo: dane przykladowe + cykl pracy palnika (jak serwer-atrapa WWW). Konfiguracja kotla (obwody, CWU, bufor...) jest edytowalna i zmienia menu. */
class DemoSource(private val model: AppModel, private val scope: CoroutineScope) : DataSource {
    override val isDemo = true
    private val store = HashMap<String, Double>()
    private val _values = MutableStateFlow<Map<String, Double>>(emptyMap())
    override val values: StateFlow<Map<String, Double>> = _values
    override val connected = MutableStateFlow(true)
    override val boilerOk = MutableStateFlow(true)
    override val level = MutableStateFlow(BoilerAccess.level())
    override val fullMode = MutableStateFlow(true)
    override val absent = MutableStateFlow<Set<String>>(Ctl.injectedAbsent)   // demo: symulacja przez --es absent "nazwa,nazwa" (zrzuty CI)
    private var tick = Ctl.startTick
    private var job: Job? = null

    init {
        for (rows in model.lists.values) for (r in rows) if (r.pid != null) { store[r.pid] = r.def * model.scale(r.pid); if (r.text) CoName.partPids(r.pid).forEach { store.putIfAbsent(it, 0.0) } }
        store.putAll(model.demoValues); store.putAll(model.demoConfig)
        store["kociol.program"] = 2.0   // demo: program kotla = Harmonogram
        for (c in model.circuits) for (p in c.pids) store[p] = model.defaultMask.toDouble()
        publish()
        job = scope.launch { while (isActive) { delay(1000); tick++; publish() } }
    }

    private fun publish() {
        val m = HashMap(store); m.keys.removeAll(absent.value); if (Ctl.freeze) { m.putAll(Ctl.injected); _values.value = m; return }
        val ph = (tick / 8) % 8; val bs = intArrayOf(0, 1, 2, 5, 5, 6, 7, 0)[ph]; val run = bs in 1..8
        fun w(a: Double, b: Double) = Math.round((a + sin(tick / 6.0) * b) * 10) / 10.0
        m["palnik.state"] = bs.toDouble(); m["kociol.temp"] = w(62.0, 3.0); m["kociol.return_temp"] = w(41.0, 1.0); m["co1.temp_measured"] = w(48.0, 2.0); m["cwu.measured_temperature"] = w(53.0, 1.0)
        m["palnik.power"] = if (run) 30.0 else 0.0; m["palnik.current_burner_power"] = if (run) 5.2 else 0.0; m["palnik.fuel_consumption"] = if (run) 1.4 else 0.0; m["palnik.brightness"] = if (run) 100.0 else 0.0
        m["palnik.feeder_temperature"] = if (run) 31.0 else 0.0; m["palnik.blower_rpm"] = if (run) 52.0 else 0.0
        m["palnik.blower"] = if (run) 1.0 else 0.0; m["palnik.storage_feeder"] = if (run && tick % 6 < 3) 1.0 else 0.0
        m["palnik.burner_feeder"] = if (bs == 1 || bs == 5) 1.0 else 0.0; m["palnik.igniter"] = if (bs == 1) 1.0 else 0.0; m["palnik.grate_move_indicator"] = if (bs == 7) 1.0 else 0.0
        m["co1.mixer_state"] = if (ph == 2) 2.0 else if (ph == 5) 1.0 else 0.0
        m.putAll(Ctl.injected); m.keys.removeAll(absent.value); _values.value = m
    }

    override suspend fun read(pids: List<String>): Map<String, Double> = pids.filter { it !in absent.value }.mapNotNull { p -> store[p]?.let { p to it } }.toMap()
    override suspend fun write(pid: String, v: Double): String? { store[pid] = v; publish(); return null }
    override suspend fun alarms() = listOf(AlarmRow(1, 12, "Przykładowy alarm (dane demo)", "potwierdzony"))
    override suspend fun alarmAck(n: Int): String? = null
    override suspend fun network() = listOf(NodeRow(4, "Kocioł", "pracuje"), NodeRow(95, "TeklaPellet (ten moduł)", "pracuje"))
    override suspend fun wifiStatus() = "DomowaSiec (demo) ●"
    private var ant = Antenna(false, false, "none", -76, 0, 0)
    override suspend fun antenna(): Antenna? = ant
    override suspend fun antennaSet(external: Boolean): String? { delay(1500); ant = Antenna(external, false, "ok", if (external) -58 else -76, ant.rssi, if (external) -58 else -76); return null }
    override suspend fun wifiScan() = listOf("DomowaSiec" to -52, "Goscinna" to -70)
    override suspend fun wifiSave(ssid: String, pass: String): String? = null
    override suspend fun changePassword(newPw: String): String? = null
    override suspend fun restart(password: String): String? = null
    override suspend fun factoryReset(password: String): String? = null
    override suspend fun log() = listOf("start aplikacji (demo)", "dane przykładowe")
    override suspend fun serviceUnlock(password: String): String? = null
    override val serviceUnlocked = true
    override suspend fun clients() = listOf(ClientRow(0, "Ten telefon (demo)", true))
    override suspend fun revokeClient(i: Int): String? = null
    override suspend fun setClientWrite(i: Int, write: Boolean): String? = null
    override suspend fun setDeviceName(name: String): String? = null
    override suspend fun setRecovery(code: String): String? = null
    override suspend fun syncClockNow(): String? = "Tryb demo: brak kotła"
    override suspend fun devUnlock(password: String): String? = null
    override suspend fun fwUpdateInfo(): Triple<String, String, Boolean>? = null
    override suspend fun fwUpdateStart(): String? = "Aktualizacja niedostępna w trybie demo"
    override suspend fun moduleFw(): String? = null
    override suspend fun fwInstall(bin: ByteArray, expected: String?, onProgress: (FwProgress) -> Unit): String? = "Aktualizacja niedostępna w trybie demo"
    override suspend fun fwUpdateStatus(): Pair<Int, String>? = 0 to ""
    override suspend fun betaInfo(): Pair<String, String>? = "demo" to "demo"
    override suspend fun betaStart(): String? = "Aktualizacja niedostępna w trybie demo"
    override suspend fun betaStatus(): Pair<Int, String>? = 0 to ""
    override suspend fun ipInfo() = IpInfo(true, "192.168.1.50", "255.255.255.0", "192.168.1.1", "192.168.1.1", "")
    override suspend fun ipApply(i: IpInfo): String? = null
    override fun close() { job?.cancel() }
}

val ERR = mapOf(
    "blocked" to "Parametr zablokowany (poza listami panelu).",
    "out_of_range" to "Wartość poza zakresem.",
    "not_writable" to "Parametr tylko do odczytu.",
    "unknown_pid" to "Nieznany parametr.", "unknown_key" to "Nieznany parametr.",
    "no_encoding" to "Zapis tego parametru nie jest obsługiwany.",
    "bad_password" to "Błędne hasło.",
    "locked" to "Zbyt wiele prób - spróbuj za chwilę.",
    "can_timeout" to "Brak odpowiedzi kotła.",
    "verify_failed" to "Odczyt zwrotny nie potwierdził zapisu.",
    "unauthorized" to "Sesja wygasła - połącz ponownie.", "read_only_client" to "Ten telefon jest sparowany tylko do odczytu.", "dev_locked" to "Konto DEV zablokowane - podaj hasło DEV.",
)

private const val BOILER_SET = "kociol.set_manual_temp"
private const val WRITTEN_TTL = 60_000L
const val OFFLINE_MSG = "Moduł jest offline – zmiana niemożliwa. Pokazuję ostatnie znane wartości."

/** Slownik nazw parametrow (assets/keymap.json: nazwa -> [numer rejestru, dzielnik surowej wartosci z /api/params]); jedyne miejsce z numerami.
 *  Sluzy wylacznie modulom z inna wersja slownika niz aplikacja (firmware do 0.5.54); znika razem z obsluga numerow (etap 5, docs/KLUCZE_ZAMIAST_PID.md). */
private object KeyMap {
    private val o = JSONObject(Ctl.ctx.assets.open("keymap.json").bufferedReader().use { it.readText() })
    val version: Int = o.getInt("version")
    private val num = HashMap<String, String>(); private val div = HashMap<String, Double>(); private val name = HashMap<String, String>()
    init { val k = o.getJSONObject("keys"); for (key in k.keys()) { val e = k.getJSONArray(key); val p = e.getString(0); num[key] = p; div[key] = e.getDouble(1); name[p.uppercase()] = key } }
    fun pid(key: String): String? = num[key]
    fun key(pid: String): String? = name[pid.uppercase()]
    fun fromParams(key: String, v: Double): Double = v / (div[key] ?: 1.0)
}

/** Urzadzenie ESP: REST (docs/API_ESP.md). Autoryzacja tokenem klienta (POST /api/pair, raz). Dane na zywo przez odpytywanie /api/state co 1 s; ostatnie znane wartosci sa zapamietywane
 *  (modul offline = widac ostatni stan, a proba zmiany daje komunikat). */
class RemoteSource(host: String, private val scope: CoroutineScope, private var token: String? = null, val deviceId: String = "") : DataSource {
    override val isDemo = false
    @Volatile var host: String = host; private set
    private val http = OkHttpClient.Builder().connectTimeout(4, TimeUnit.SECONDS).readTimeout(8, TimeUnit.SECONDS).build()
    private val json = "application/json".toMediaType()
    private val _values = MutableStateFlow<Map<String, Double>>(if (deviceId.isNotEmpty()) DeviceStore.cacheGet(Ctl.ctx, deviceId) else emptyMap())
    override val values: StateFlow<Map<String, Double>> = _values
    override val connected = MutableStateFlow(false)
    override val boilerOk = MutableStateFlow(true)
    private var canFails = 0; private var nextInfo = 0L; private var nextSet = 0L
    private var fresh = false   // false = _values moze zawierac wartosci z pamieci telefonu albo sprzed utraty polaczenia
    private val written = java.util.concurrent.ConcurrentHashMap<String, Long>()   // zapisany parametr -> czas; spoza zestawu na zywo wygasa po WRITTEN_TTL (nie wisi zamrozony)
    override val level = MutableStateFlow(0)
    override val fullMode = MutableStateFlow(true)
    private val _absent = MutableStateFlow<Set<String>>(emptySet())   // tylko w pamieci: po aktualizacji firmware kotla parametry maja wrocic
    override val absent: StateFlow<Set<String>> = _absent
    private var job: Job? = null
    private var timeSynced = false
    private var lastTimeAttempt = 0L
    private var svcPw by mutableStateOf<String?>(null)   // stan Compose: karta aktualizacji od razu widzi odblokowanie
    override val serviceUnlocked: Boolean get() = svcPw != null
    @Volatile private var uploading = false   // trwa wgrywanie firmware: serwer modulu jest jednowatkowy, wiec inne zapytania tylko zajmowalyby slabe lacze
    private fun base() = (if (host.startsWith("http")) host else "http://$host").trimEnd('/')

    suspend fun call(method: String, path: String, body: JSONObject? = null): JSONObject = withContext(Dispatchers.IO) {
        if (uploading) return@withContext JSONObject().put("ok", false).put("code", "updating").put("msg", "Trwa aktualizacja modułu.")
        try {
            val rb = if (method == "GET") null else (body?.toString() ?: "{}").toRequestBody(json)
            val req = Request.Builder().url(base() + path).method(method, rb).apply { token?.let { header("Authorization", "Bearer $it") } }.build()
            http.newCall(req).execute().use { r -> val t = r.body?.string() ?: "{}"; try { JSONObject(t) } catch (e: Exception) { JSONObject().put("ok", false).put("code", "bad_response") } }
        } catch (e: Exception) { JSONObject().put("ok", false).put("code", "network").put("msg", e.message ?: "brak połączenia") }
    }
    private fun err(j: JSONObject): String = ERR[j.optString("code")]?.let { m -> if (j.has("sent")) m + " (wysłano " + j.optInt("sent") + ", odczyt " + j.optInt("back") + ")" else m } ?: (j.optString("msg").ifEmpty { "Błąd: " + j.optString("code") })
    private fun offline(): String? = if (connected.value) null else OFFLINE_MSG.also { Ctl.notify(it) }

    fun start() {
        if (job != null) return
        job = scope.launch {
            var lastSave = 0L; var downSince = 0L
            while (isActive) {
                if (uploading) { delay(1000); continue }
                val ok = poll()
                if (ok) { downSince = 0; if (Ctl.autoTime && !timeSynced && System.currentTimeMillis() - lastTimeAttempt > 60000L) { lastTimeAttempt = System.currentTimeMillis(); timeSynced = syncPhoneTime(false) == null } } else { timeSynced = false
                    if (downSince == 0L) downSince = System.currentTimeMillis()
                    if (deviceId.isNotEmpty() && System.currentTimeMillis() - downSince > 8000) Discovery.hostFor(deviceId)?.let { if (it != host) { host = it; Ctl.deviceMoved(deviceId, it) } }   // adres moze sie zmienic (DHCP): znajdz po id
                }
                if (deviceId.isNotEmpty() && ok && System.currentTimeMillis() - lastSave > 15000) { lastSave = System.currentTimeMillis(); DeviceStore.cachePut(Ctl.ctx, deviceId, _values.value) }
                delay(1000)
            }
        }
    }
    private var authNotified = false
    /** null = zrobione/nie trzeba; inaczej komunikat. Automat (force=false) koryguje zegar tylko przy roznicy > 2 min; reczny (force=true) zawsze. */
    private suspend fun syncPhoneTime(force: Boolean): String? {
        val now = System.currentTimeMillis(); val phone = (now + java.util.TimeZone.getDefault().getOffset(now)) / 1000L   // zegar kotla NIE zna strefy: timestamp = czas LOKALNY zapisany jak UTC (RE PASS 62; odczyt system.compatibility_timestamp z kotla 2026-12-22 = czas lokalny). Wyslanie UTC cofaloby zegar i harmonogramy o 1-2 h
        val j = call("GET", "/api/time"); val boiler = j.optLong("boiler_timestamp", 0L)
        if (!force && boiler > 0L && kotlin.math.abs(phone - boiler) <= 120L) return null
        val p = call("POST", "/api/time", JSONObject().put("epoch", phone))
        if (!p.optBoolean("ok")) return (if (p.optString("code") == "read_only_client") "Ten telefon jest sparowany tylko do odczytu (zmień w Moduł ESP › Sparowani klienci)." else "Nie udało się zsynchronizować zegara kotła: " + err(p)).also { Ctl.notify(it) }
        if (p.optLong("boiler_timestamp", 0L) - phone !in 0L..5L) return "Kocioł nie potwierdził synchronizacji zegara.".also { Ctl.notify(it) }
        Ctl.notify("Zegar kotła zsynchronizowany z telefonem."); return null
    }
    override suspend fun syncClockNow(): String? { offline()?.let { return it }; return syncPhoneTime(true) }
    override suspend fun devUnlock(password: String): String? { offline()?.let { return it }; val j = call("POST", "/api/dev/unlock", JSONObject().put("password", password)); return if (j.optBoolean("ok")) null else err(j) }
    override suspend fun fwUpdateInfo(): Triple<String, String, Boolean>? { val j = call("GET", "/api/update"); return if (j.optBoolean("ok")) Triple(j.optString("current"), j.optString("latest"), j.optBoolean("available")) else null }
    override suspend fun fwUpdateStart(): String? { offline()?.let { return it }; val j = call("POST", "/api/update"); return if (j.optBoolean("ok")) null else if (j.optString("code") == "read_only_client") "Ten telefon jest sparowany tylko do odczytu (zmień w Moduł ESP › Sparowani klienci)." else err(j) }
    override suspend fun moduleFw(): String? { val j = call("GET", "/api/info"); return if (j.optBoolean("ok")) j.optString("fw").ifEmpty { null } else null }
    override suspend fun fwInstall(bin: ByteArray, expected: String?, onProgress: (FwProgress) -> Unit): String? = FwUpload.install(expected,
        info = { val j = call("GET", "/api/info"); if (j.optBoolean("ok")) FwInfo(j.optString("fw"), j.optLong("uptime")) else null },
        unlock = { svc() },
        send = { onPct -> uploading = true; try { withContext(Dispatchers.IO) { FwUpload.post(base() + "/api/ota/fw", token, bin, onPct = onPct) } } finally { uploading = false } },
        report = onProgress)
    override suspend fun fwUpdateStatus(): Pair<Int, String>? { val j = call("GET", "/api/update/status"); return if (j.optBoolean("ok")) j.optInt("state") to j.optString("msg") else null }
    override suspend fun betaInfo(): Pair<String, String>? { val j = call("GET", "/api/dev/beta"); return if (j.optBoolean("ok")) j.optString("current") to j.optString("version") else null }
    override suspend fun betaStart(): String? { val j = call("POST", "/api/dev/beta/update"); return if (j.optBoolean("ok")) null else err(j) }
    override suspend fun betaStatus(): Pair<Int, String>? { val j = call("GET", "/api/dev/beta/status"); return if (j.optBoolean("ok")) j.optInt("state") to j.optString("msg") else null }

    private var pollFails = 0
    /** Zapytania po nazwach tylko przy DOKLADNIE tej samej wersji slownika (1 = stare nazwy i skale); null = jeszcze nie sprawdzono (po kazdej przerwie pytamy od nowa, bo modul mogl dostac inny firmware). */
    @Volatile private var byName: Boolean? = null
    private suspend fun names(): Boolean = byName ?: call("GET", "/api/identity").let { i -> if (i.optBoolean("ok")) (i.optInt("keys") == KeyMap.version).also { byName = it } else false }
    /** Odczyt jednej paczki: wartosci pod nazwami w jednostkach z ekranu + parametry nieobecne w kotle (null = starszy modul bez pola "absent"). */
    private suspend fun fetch(keys: List<String>): Pair<Map<String, Double>, Set<String>?>? {
        val n = names()
        val j = call("GET", if (n) "/api/p?keys=" + keys.joinToString(",") else "/api/params?pids=" + keys.mapNotNull { KeyMap.pid(it) }.joinToString(","))
        val v = j.optJSONObject("values") ?: return null
        val got = HashMap<String, Double>(); for (k in v.keys()) { if (n) got[k] = v.getDouble(k) else KeyMap.key(k)?.let { got[it] = KeyMap.fromParams(it, v.getDouble(k)) } }
        return got to j.optJSONArray("absent")?.strs()?.mapNotNull { if (n) it else KeyMap.key(it) }?.toSet()
    }
    private suspend fun poll(): Boolean {
        val n = names()
        val j = call("GET", if (n) "/api/v" else "/api/state?all=1")   // po numerach: bez all=1 modul zwraca tylko zestaw podstawowy (CO/CWU/paliwo = "--"); wartosci sa juz przeliczone (inaczej niz w /api/params)
        if (!j.optBoolean("ok")) { byName = null; if (++pollFails >= 2 || j.optString("code") == "unauthorized") { connected.value = false; fresh = false }   // pojedynczy nieudany odczyt to jeszcze nie offline
            if (j.optString("code") == "unauthorized" && !authNotified) { authNotified = true; Ctl.notify("Moduł odwołał to połączenie - sparuj go ponownie w Ustawieniach.") }; return false }
        pollFails = 0; connected.value = true; fullMode.value = true; val v = j.optJSONObject("v") ?: return true
        val now = System.currentTimeMillis(); val got = HashMap<String, Double>(); for (k in v.keys()) { if (n) got[k] = v.getDouble(k) else KeyMap.key(k)?.let { got[it] = v.getDouble(k) } }
        val m = HashMap(_values.value)
        if (!fresh) { fresh = true; m.keys.retainAll { it in got || written.containsKey(it) || it == BOILER_SET } }   // po (ponownym) polaczeniu: wartosci, ktorych modul nie podaje, nie udaja biezacych
        for ((p, t) in written.entries.toList()) if (now - t > WRITTEN_TTL) { written.remove(p); if (p !in got && p != BOILER_SET) m.remove(p) }
        m.putAll(got)
        if (BOILER_SET !in got && now >= nextSet) { nextSet = now + 15000   // zadana reczna kotla (pokazywana na postoju) nie nalezy do zestawu "na zywo"
            fetch(listOf(BOILER_SET))?.first?.get(BOILER_SET)?.let { m[BOILER_SET] = it } }
        _values.value = m
        if (now >= nextInfo) { val i = call("GET", "/api/info")   // stan magistrali CAN co 15 s; dwa kolejne odczyty bez kotla = komunikat
            if (i.has("can")) { canFails = if (i.optString("can") == "ok") 0 else canFails + 1; boilerOk.value = canFails < 2 }
            nextInfo = now + (if (canFails == 1) 5000 else 15000) }
        if (_absent.value.isNotEmpty()) _absent.value = _absent.value - m.keys   // parametr, ktory dostal wartosc, wraca do list
        
        return true
    }
    override suspend fun read(pids: List<String>): Map<String, Double> {
        Ctl.awaitVisible(); val out = HashMap<String, Double>()
        for (chunk in pids.chunked(12)) {   // 12 nazw po maks. 63 znaki miesci sie w limicie zapytania modulu
            val (got, ab) = fetch(chunk) ?: continue; out.putAll(got)
            if (ab != null) _absent.value = (_absent.value - chunk.toSet()) + (ab - got.keys)   // brak pola (starszy modul) = zachowanie bez zmian; parametr bez wartosci i bez wpisu w absent = jeszcze nie odczytany (PENDING)
        }
        return out
    }
    override suspend fun write(pid: String, v: Double): String? {
        offline()?.let { return it }
        val j = call("PUT", if (names()) "/api/p/$pid" else "/api/param/" + (KeyMap.pid(pid) ?: return ERR["unknown_key"]), JSONObject().put("value", v)); if (!j.optBoolean("ok")) return err(j)
        written[pid] = System.currentTimeMillis(); _values.value = HashMap(_values.value).also { it[pid] = j.optDouble("v", v) }; return null
    }

    override suspend fun alarms(): List<AlarmRow>? = Ctl.awaitVisible().let { call("GET", "/api/alarms?n=8") }.takeIf { it.optBoolean("ok") }?.optJSONArray("alarms")?.objs()?.map {
        val act = it.optBoolean("active"); val unc = if (it.has("unconfirmed")) it.optBoolean("unconfirmed") else !it.optBoolean("acked")
        AlarmRow(it.optInt("n"), it.optInt("code"), it.optString("text").ifBlank { AlarmTexts.text(it.optInt("code")) }, if (act) "AKTYWNY" else if (unc) "niepotwierdzony" else "potwierdzony", act, unc)
    }
    override suspend fun alarmAck(n: Int): String? { offline()?.let { return it }; val j = call("POST", "/api/alarms/ack", JSONObject().put("n", n)); return if (j.optBoolean("ok")) null else err(j) }
    override suspend fun network(): List<NodeRow> = (call("GET", "/api/network").optJSONArray("nodes")?.objs() ?: emptyList()).map { NodeRow(it.optInt("node"), it.optString("name"), it.optString("state")) }
    override fun close() { job?.cancel(); job = null }
    // ---- operacje serwisowe: najpierw odblokowanie haslem (5 min); haslo trzymane tylko w pamieci procesu i odnawiane automatycznie
    override suspend fun serviceUnlock(password: String): String? { val j = call("POST", "/api/service/unlock", JSONObject().put("password", password)); if (!j.optBoolean("ok")) return svcErr(j); svcPw = password; return null }
    private fun svcErr(j: JSONObject) = if (j.optString("code") == "network") "Moduł nie odpowiada (słabe Wi-Fi albo inna sieć). Spróbuj ponownie." else err(j)
    /** Pyta modul zamiast wierzyc ostatniemu odpytywaniu; haslo zapominane tylko wtedy, gdy modul je odrzucil (chwilowy zanik Wi-Fi nie moze go kasowac). */
    private suspend fun svc(): String? { val pw = svcPw ?: return "Najpierw odblokuj operacje serwisowe hasłem urządzenia."; val j = call("POST", "/api/service/unlock", JSONObject().put("password", pw)); return if (j.optBoolean("ok")) null else { if (j.optString("code") == "bad_password") svcPw = null; svcErr(j) } }
    private suspend fun svcCall(method: String, path: String, body: JSONObject? = null): String? { svc()?.let { return it }; val j = call(method, path, body); return if (j.optBoolean("ok")) null else err(j) }
    override suspend fun wifiStatus(): String { val j = call("GET", "/api/wifi"); return if (j.optBoolean("ok")) j.optString("ssid", "--") + if (j.optBoolean("connected")) " ●" else " ○" else err(j) }
    override suspend fun wifiScan(): List<Pair<String, Int>> { if (svc() != null) return emptyList(); return (call("GET", "/api/wifi/scan").optJSONArray("networks")?.objs() ?: emptyList()).map { it.optString("ssid") to it.optInt("rssi") }.distinctBy { it.first } }
    override suspend fun antenna(): Antenna? { val j = call("GET", "/api/antenna"); return if (j.optBoolean("ok")) Antenna(j.optString("active") == "external", j.optBoolean("trial"), j.optString("result"), j.optInt("rssi"), j.optInt("rssi_before"), j.optInt("rssi_after")) else null }
    override suspend fun antennaSet(external: Boolean): String? {
        val j = call("POST", "/api/antenna", JSONObject().put("antenna", if (external) "external" else "internal")); if (!j.optBoolean("ok")) return err(j)
        repeat(40) { delay(2000); val a = antenna() ?: return@repeat   // w trakcie proby modul moze na chwile zniknac z sieci
            if (a.trial) return@repeat
            return if (a.external == external) null else if (a.result == "weaker") "Sygnał był słabszy (${a.after} dBm zamiast ${a.before} dBm), moduł wrócił do poprzedniej anteny. Sprawdź, czy zewnętrzna jest podpięta." else "Na tej antenie nie było połączenia, moduł wrócił do poprzedniej." }
        return "Moduł nie podał wyniku. Sprawdź za chwilę, która antena pracuje."
    }
    override suspend fun wifiSave(ssid: String, pass: String): String? = svcCall("POST", "/api/wifi", JSONObject().put("ssid", ssid).put("pass", pass))
    override suspend fun changePassword(newPw: String): String? { val e = svcCall("POST", "/api/password", JSONObject().put("new", newPw)); if (e == null) svcPw = newPw; return e }
    override suspend fun restart(password: String): String? { if (password.isNotEmpty()) svcPw = password; return svcCall("POST", "/api/restart") }
    override suspend fun factoryReset(password: String): String? { if (password.isNotEmpty()) svcPw = password; return svcCall("POST", "/api/factory_reset", JSONObject().put("confirm", "RESET")) }
    override suspend fun clients(): List<ClientRow> { if (svc() != null) return emptyList(); return (call("GET", "/api/clients").optJSONArray("clients")?.objs() ?: emptyList()).map { ClientRow(it.optInt("i"), it.optString("name"), it.optBoolean("write")) } }
    override suspend fun setClientWrite(i: Int, write: Boolean): String? = svcCall("POST", "/api/clients/$i", JSONObject().put("write", write))
    override suspend fun revokeClient(i: Int): String? = svcCall("DELETE", "/api/clients/$i")
    override suspend fun setDeviceName(name: String): String? = svcCall("POST", "/api/device", JSONObject().put("name", name))
    override suspend fun setRecovery(code: String): String? = svcCall("POST", "/api/recovery", JSONObject().put("code", code))
    override suspend fun ipInfo(): IpInfo? {
        if (svc() != null) return null; val j = call("GET", "/api/ip"); if (!j.optBoolean("ok")) return null
        val c = j.optJSONObject("current"); val sv = j.optJSONObject("saved")
        return IpInfo(sv?.optBoolean("dhcp", true) ?: true, c?.optString("ip") ?: "", c?.optString("mask") ?: "", c?.optString("gw") ?: "", c?.optString("dns1") ?: "", c?.optString("dns2") ?: "")
    }
    /** Zmiana IP: POST /api/ip, potem w 60 s potwierdzenie z NOWEGO adresu (staly: podany; DHCP: adres znaleziony w mDNS po id). Bez potwierdzenia modul sam wraca do poprzednich ustawien. */
    override suspend fun ipApply(i: IpInfo): String? {
        svc()?.let { return it }
        val body = JSONObject().put("dhcp", i.dhcp); if (!i.dhcp) body.put("ip", i.ip).put("mask", i.mask).put("gw", i.gw).put("dns1", i.dns1).put("dns2", i.dns2)
        val j = call("POST", "/api/ip", body); if (!j.optBoolean("ok")) return if (j.optString("code") == "bad_ip") "Niepoprawny adres (maska, brama w tej samej podsieci, nie adres sieci/rozgłoszeniowy)." else err(j)
        val old = host; val newIp = j.optString("new_ip").ifEmpty { if (i.dhcp) "" else i.ip }
        val end = System.currentTimeMillis() + 55000
        while (System.currentTimeMillis() < end) {
            delay(2500)
            for (h in listOfNotNull(newIp.ifEmpty { null }, if (deviceId.isNotEmpty()) Discovery.hostFor(deviceId) else null, old).distinct()) {
                host = h; val r = call("POST", "/api/net/confirm")
                if (r.optBoolean("ok")) { if (deviceId.isNotEmpty()) Ctl.deviceMoved(deviceId, h); return null }
            }
        }
        host = old; return "Nie udało się potwierdzić nowego adresu w 60 s - moduł wraca do poprzednich ustawień."
    }
    override suspend fun log(): List<String> = call("GET", "/api/log").optJSONArray("lines")?.strs() ?: emptyList()
}

/** Pierwsze parowanie: sprawdza tozsamosc (api == 2), potem POST /api/pair haslem -> staly token klienta. Zwraca sparowany modul albo komunikat bledu. */
suspend fun pairDevice(host: String, password: String, clientName: String): Pair<Paired?, String?> {
    val rs = RemoteSource(host, Ctl.scope)
    try {
        val id = rs.call("GET", "/api/identity"); if (!id.optBoolean("ok")) return null to "Nie znaleziono modułu pod adresem $host."
        if (id.optInt("api") != 2) return null to "Niezgodna wersja API modułu (${id.optInt("api")}); zaktualizuj aplikację lub firmware."
        if (id.optBoolean("setup_needed")) return null to "Moduł nie jest skonfigurowany - użyj „Nowy moduł (Bluetooth)” albo strony serwisowej."
        val j = rs.call("POST", "/api/pair", JSONObject().put("password", password).put("name", clientName).put("write", true))
        if (!j.optBoolean("ok")) return null to (ERR[j.optString("code")] ?: when (j.optString("code")) { "too_many_clients" -> "Moduł ma już 8 sparowanych klientów - usuń któregoś na stronie serwisowej."; else -> "Błąd parowania: " + j.optString("code") })
        return Paired(id.getString("id"), id.optString("name", "TeklaPellet"), host, j.getString("token")) to null
    } finally { rs.close() }
}

/** Zapomniane haslo: kod odzyskiwania + nowe haslo (bez fizycznego dostepu). */
suspend fun recoverPassword(host: String, code: String, newPassword: String): String? {
    val rs = RemoteSource(host, Ctl.scope); try {
        val j = rs.call("POST", "/api/recover", JSONObject().put("code", code.trim().uppercase()).put("new", newPassword)); if (j.optBoolean("ok")) return null
        return when (j.optString("code")) { "bad_code" -> "Błędny kod odzyskiwania."; "no_recovery" -> "Ten moduł nie ma ustawionego kodu odzyskiwania."; "locked" -> "Zbyt wiele prób - spróbuj za minutę."; "bad_request" -> "Nowe hasło musi mieć min. 8 znaków."; else -> rs.callMsg(j) }
    } finally { rs.close() }
}
private fun RemoteSource.callMsg(j: JSONObject) = j.optString("msg").ifEmpty { "Błąd: " + j.optString("code") }

/** Kod odzyskiwania generowany w aplikacji (20 znakow, ~100 bitow): XXXX-XXXX-XXXX-XXXX-XXXX. */
fun newRecoveryCode(): String { val a = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"; val r = java.security.SecureRandom(); return (0 until 20).map { a[r.nextInt(32)] }.chunked(4).joinToString("-") { it.joinToString("") } }
