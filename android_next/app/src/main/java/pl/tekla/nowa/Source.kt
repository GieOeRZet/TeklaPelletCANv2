package pl.tekla.nowa

import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class ClientRow(val i: Int, val name: String, val write: Boolean)
class IpInfo(val dhcp: Boolean, val ip: String, val mask: String, val gw: String, val dns1: String, val dns2: String)
/** Teksty alarmow panelu (kod -> PL) z assets/alarm_codes.json (ta sama lista co w integracji HA; firmware nie wysyla tekstu). */
object AlarmTexts {
    private val m: Map<String, String> by lazy { try { val j = JSONObject(Ctl.ctx.text("alarm_codes.json")); j.keys().asSequence().associateWith { k -> j.optString(k) } } catch (e: Throwable) { emptyMap() } }
    fun text(code: Int): String = m[code.toString()] ?: ""
}
class AlarmRow(val n: Int, val code: Int, val text: String, val state: String, val active: Boolean = false, val unconfirmed: Boolean = false, val ts: Long = 0L)   // marker na Pulpicie i przycisk POTWIERDZ: aktywny albo niepotwierdzony (regula panelu)
class NodeRow(val node: Int, val name: String, val state: String)

/** Zrodlo danych: tryb demo (wbudowane dane) albo urzadzenie ESP (REST). UI jest identyczne dla obu. */
interface DataSource {
    val isDemo: Boolean
    val values: StateFlow<Map<String, Double>>
    val connected: StateFlow<Boolean>
    val level: StateFlow<Int>
    val fullMode: StateFlow<Boolean>
    /** PID uznane przez modul za nieobecne w kotle (np. starszy firmware kotla): pole "absent" z GET /api/params. Tylko w pamieci (nie zapisywane), aktualizowane przy kazdym odczycie; starszy modul bez pola = zawsze puste. */
    val absent: StateFlow<Set<String>>
    suspend fun read(pids: List<String>): Map<String, Double>
    suspend fun write(pid: String, v: Double): String?            // null = OK, inaczej komunikat bledu
    suspend fun alarms(): List<AlarmRow>?   // null = nie udalo sie odczytac (brak modulu/CAN); pusta lista = historia pusta
    suspend fun alarmAck(n: Int): String?                          // potwierdzenie alarmu (POST /api/alarms/ack, token z zapisem); null = OK
    suspend fun network(): List<NodeRow>
    suspend fun wifiStatus(): String
    suspend fun wifiScan(): List<Pair<String, Int>>
    suspend fun wifiSave(ssid: String, pass: String): String?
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
    suspend fun syncClockNow(): String?                          // reczne ustawienie zegara kotla z telefonu (zapis 0x372F/0x2165; wymaga tokenu z zapisem)
    suspend fun devUnlock(password: String): String?            // konto DEV (osobne haslo modulu) - opcje BETA/OTA
    suspend fun fwUpdateInfo(): Triple<String, String, Boolean>?   // (wersja modulu, ostatnie wydanie, dostepna aktualizacja)
    suspend fun fwUpdateStart(): String?                           // modul sam pobiera wydanie (wymaga tokenu z zapisem); null = rozpoczeto
    suspend fun moduleFw(): String?                                // wersja firmware modulu (GET /api/info); null = brak odpowiedzi
    suspend fun fwInstall(bin: ByteArray, expected: String?, onStatus: (String) -> Unit): String?   // expected = oczekiwana wersja (null: plik wybrany recznie - wystarczy, ze modul wstanie); wgranie pliku firmware z telefonu (POST /api/ota/fw, wymaga odblokowania operacji serwisowych); null = sukces
    suspend fun fwUpdateStatus(): Pair<Int, String>?               // (stan 0-5, komunikat)
    suspend fun betaInfo(): Pair<String, String>?               // (wersja pracujaca, wersja w kanale BETA)
    suspend fun betaStart(): String?
    suspend fun betaStatus(): Pair<Int, String>?                // (stan 0-5, komunikat)
    suspend fun ipInfo(): IpInfo?
    suspend fun ipApply(i: IpInfo): String?                      // zmiana adresu IP z potwierdzeniem z nowego adresu (inaczej modul wraca do starych ustawien)
    suspend fun diag(): List<Pair<String, String>>                 // stan modulu (GET /api/diag) do ekranu diagnostyki; pusta lista = brak odpowiedzi
    fun close()
}

private fun fmtPid(p: String) = normPid(p)

/** Demo: prosta, spojna symulacja domu z jednym obiegiem CO (krzywa pogodowa, termostat) i zasobnikiem CWU. 1 s ekranu = 20 s kotla. Konfiguracja jest edytowalna. */
class DemoSource(private val model: AppModel, scope: CoroutineScope) : DataSource {
    override val isDemo = true
    private val store = HashMap<String, Double>()
    private val _values = MutableStateFlow<Map<String, Double>>(emptyMap())
    override val values: StateFlow<Map<String, Double>> = _values
    override val connected = MutableStateFlow(true)
    override val level = MutableStateFlow(0)
    override val fullMode = MutableStateFlow(true)
    override val absent = MutableStateFlow<Set<String>>(Ctl.injectedAbsent)
    private var job: Job? = null
    private var boiler = 57.0; private var tank = 47.5; private var phase = 5; private var left = 60; private var power = 62.0; private var acked = false

    init {
        for (rows in model.lists.values) for (r in rows) if (r.pid != null) { store[r.pid] = r.def * model.scale(r.pid); if (r.text) CoName.partPids(r.pid).forEach { store.putIfAbsent(it, 0.0) } }
        for (r in model.config) store.putIfAbsent(r.pid, r.def)
        store.putAll(model.demoValues); store.putAll(model.demoConfig); store.putAll(DEMO_START)
        for (p in DC_PIDS) model.demoValues[p]?.let { store[p] = it * 10.0 }   // /api/params oddaje te PID-y jako surowe dC
        for (c in model.circuits) for (p in c.pids) store[p] = model.defaultMask.toDouble()
        for (p in listOf("0x3608" to 1284.0, "0x3609" to 312.0, "0x3610" to 61.0, "0x3611" to 1905.0, "0x3612" to 2210.0, "0x3507" to 6480.0, "0x3618" to 0.0, "0x3619" to 0.0, "0x362A" to 7.0, "0x0004" to 180.0, "0x3664" to 2213.0, "0x0003" to 0.0, "0x3506" to 1.0)) store[p.first] = p.second
        publish()
        if (!Ctl.freeze) job = scope.launch { while (isActive) { delay(1000); step(); publish() } }
    }
    private fun g(p: String) = store[p] ?: 0.0
    /** Uproszczony cykl palnika wg kolejnosci stanow z RE: 0 -> 7 -> 1 -> 2 -> 5 -> 6 -> 0. */
    private fun step() {
        val on = g("0x2005") != 0.0; val set = 60.0; val hot = boiler >= set + 1; val cold = boiler < set - g("0x2208")
        if (left > 0) left--
        when (phase) {
            0 -> if (on && cold) { phase = 7; left = 8 }
            7 -> if (left == 0) { phase = 1; left = 14 }
            1 -> if (left == 0) { phase = 2; left = 8 }
            2 -> if (left == 0) { phase = 5 }
            5 -> { power = (power + (set - boiler) * 0.6).coerceIn(50.0, 100.0); if (hot || !on) { phase = 6; left = 12 } }
            6 -> if (left == 0) phase = 0
        }
        val co = g("0x2064") != 0.0; val heatWater = g("0x2014") != 0.0 && (tank < g("0x201A") - g("0x2212") || g("0x2210") != 0.0 || g("0x2278") != 0.0) && tank < g("0x201A")
        store["0x2278"] = if (heatWater && boiler > tank + 5) 1.0 else 0.0; store["0x2299"] = if (co && boiler > 45) 1.0 else 0.0
        if (!heatWater) store["0x2210"] = 0.0
        boiler += (if (phase == 5) power / 100 * 0.42 else if (phase == 2) 0.1 else 0.0) - (if (g("0x2299") != 0.0) 0.13 else 0.02) - (if (g("0x2278") != 0.0) 0.1 else 0.0)
        tank += if (g("0x2278") != 0.0) 0.12 else -0.004
        if (phase == 5) { store["0x3601"] = (g("0x3601") - power * 0.0002).coerceAtLeast(0.0) }
    }
    private fun publish() {
        val m = HashMap(store); val run = phase in intArrayOf(1, 2, 5); val pw = if (phase == 5) power else if (run) 30.0 else 0.0
        fun r1(x: Double) = Math.round(x * 10) / 10.0
        m["0x2001"] = r1(boiler); m["0x2110"] = r1(tank); m["0x2007"] = phase.toDouble(); m["0x4000"] = r1(boiler - 14); m["0x2004"] = if (g("0x2005") != 0.0) 60.0 else 7.0
        val prog = g("0x2014").toInt(); val planOn = { id: String -> planActive(model, id, store) }
        val w = if (g("0x2210") != 0.0) g("0x2010") else when (prog) { 0 -> 7.0; 1 -> g("0x2012"); 2 -> if (planOn("cwu")) g("0x2010") else g("0x2012"); else -> g("0x2010") }
        m["0x201A"] = w; store["0x201A"] = w
        val cp = g("0x2064").toInt(); val base = if (g("0x2142") == 0.0) g("0x2146") else Curve.at(g("0x3721"), Curve.points(1) { store[it] })
        val calc = if (cp == 0) 7.0 else (base - if (cp == 1 || (cp == 2 && !planOn("co1"))) g("0x22E5") else 0.0).coerceAtMost(g("0x22D5"))
        m["0x22AD"] = Math.floor(calc); m["0x22F5"] = if (cp == 0) 7.0 else Math.floor(calc) + g("0x22B1"); m["0x4001"] = r1(calc + 0.4); m["0x22FD"] = if (cp == 0) 4.0 else if (g("0x2299") != 0.0) 1.0 else 3.0
        m["0x4005"] = Math.floor(pw); m["0x3706"] = r1(pw * 0.18); m["0x3710"] = r1(pw * 0.18 / 4.4); m["0x2250"] = if (phase == 5 || phase == 2) 88.0 else if (phase == 1) 12.0 else 0.0; m["0x226C"] = if (run) 41.0 else 33.0
        m["0x2254"] = if (run || phase == 6 || phase == 7) 1.0 else 0.0; m["0x2251"] = if (phase == 5) 1.0 else 0.0; m["0x2252"] = if (phase == 5 || phase == 1) 1.0 else 0.0; m["0x2253"] = if (phase == 1) 1.0 else 0.0; m["0x2276"] = if (phase == 7) 1.0 else 0.0; m["0x2277"] = if (boiler > 45) 1.0 else 0.0
        m["0x3602"] = if (g("0x3601") < g("0x3603")) 1.0 else 0.0; m["0x2124"] = g("0x3507") * 10
        m.putAll(Ctl.injected); m.keys.removeAll(absent.value); _values.value = m
    }
    override suspend fun read(pids: List<String>): Map<String, Double> = pids.map { normPid(it) }.filter { it !in absent.value }.mapNotNull { p -> (_values.value[p] ?: store[p])?.let { p to it } }.toMap()
    override suspend fun write(pid: String, v: Double): String? { delay(250); store[normPid(pid)] = v; publish(); return null }
    override suspend fun alarms(): List<AlarmRow> { val now = System.currentTimeMillis() / 1000 + java.util.TimeZone.getDefault().getOffset(System.currentTimeMillis()) / 1000
        val inj = Ctl.injectedAlarm
        return listOfNotNull(if (inj != null) AlarmRow(3, inj, AlarmTexts.text(inj), "AKTYWNY", true, !acked, now - 1500) else null, AlarmRow(2, 50, AlarmTexts.text(50), "potwierdzony", false, false, now - 5 * 86400), AlarmRow(1, 139, AlarmTexts.text(139), "potwierdzony", false, false, now - 31 * 86400)) }
    override suspend fun alarmAck(n: Int): String? { acked = true; return null }
    override suspend fun network() = listOf(NodeRow(4, "Kocioł", "pracuje"), NodeRow(95, "Moduł PelletCAN", "pracuje"))
    override suspend fun diag() = listOf("Wersja" to "demo", "Sygnał Wi‑Fi" to "−52 dBm", "Magistrala CAN" to "pracuje")
    override suspend fun wifiStatus() = "DomowaSiec ●"
    override suspend fun wifiScan() = listOf("DomowaSiec" to -52, "Goscinna" to -70)
    override suspend fun wifiSave(ssid: String, pass: String): String? = DEMO_NO
    override suspend fun changePassword(newPw: String): String? = DEMO_NO
    override suspend fun restart(password: String): String? = DEMO_NO
    override suspend fun factoryReset(password: String): String? = DEMO_NO
    override suspend fun log() = listOf("start (demo)", "dane przykładowe")
    override suspend fun serviceUnlock(password: String): String? = null
    override val serviceUnlocked = true
    override suspend fun clients() = listOf(ClientRow(0, "Ten telefon (demo)", true))
    override suspend fun revokeClient(i: Int): String? = DEMO_NO
    override suspend fun setClientWrite(i: Int, write: Boolean): String? = DEMO_NO
    override suspend fun setDeviceName(name: String): String? = DEMO_NO
    override suspend fun setRecovery(code: String): String? = DEMO_NO
    override suspend fun syncClockNow(): String? = DEMO_NO
    override suspend fun devUnlock(password: String): String? = DEMO_NO
    override suspend fun fwUpdateInfo(): Triple<String, String, Boolean>? = null
    override suspend fun fwUpdateStart(): String? = DEMO_NO
    override suspend fun moduleFw(): String? = null
    override suspend fun fwInstall(bin: ByteArray, expected: String?, onStatus: (String) -> Unit): String? = DEMO_NO
    override suspend fun fwUpdateStatus(): Pair<Int, String>? = 0 to ""
    override suspend fun betaInfo(): Pair<String, String>? = null
    override suspend fun betaStart(): String? = DEMO_NO
    override suspend fun betaStatus(): Pair<Int, String>? = 0 to ""
    override suspend fun ipInfo() = IpInfo(true, "192.168.1.50", "255.255.255.0", "192.168.1.1", "192.168.1.1", "")
    override suspend fun ipApply(i: IpInfo): String? = DEMO_NO
    override fun close() { job?.cancel() }
}
private const val DEMO_NO = "To są dane przykładowe. Połącz aplikację z modułem, żeby użyć tej funkcji."
/** Punkt startu demo: 1 obieg CO (krzywa pogodowa, termostat), CWU, bez bufora i solarow. */
private val DEMO_START = mapOf("0x2105" to 1.0, "0x2106" to 1.0, "0x2107" to 0.0, "0x2108" to 0.0, "0x350A" to 1.0, "0x350D" to 0.0, "0x3629" to 0.0, "0x3600" to 135.0, "0x3603" to 20.0, "0x3604" to 5.0, "0x3601" to 74.0,
    "0x2002" to 2.0, "0x2003" to 65.0, "0x2005" to 1.0, "0x215F" to -3.5, "0x3721" to -2.9, "0x3729" to 0.0, "0x3505" to 1.0, "0x2064" to 2.0, "0x2014" to 2.0, "0x2142" to 1.0, "0x22A1" to 4.0, "0x2301" to 1.0,
    "0x2010" to 50.0, "0x2012" to 40.0, "0x2212" to 5.0, "0x22C5" to 55.0, "0x400C" to 48.0, "0x22C9" to 40.0, "0x22CD" to 32.0, "0x22D5" to 60.0, "0x22E5" to 5.0, "0x22B1" to 5.0, "0x2299" to 1.0, "0x2278" to 0.0)

val ERR = mapOf(
    "blocked" to "Parametr zablokowany (poza listami panelu).",
    "out_of_range" to "Wartość poza zakresem.",
    "not_writable" to "Parametr tylko do odczytu.",
    "unknown_pid" to "Nieznany parametr.",
    "no_encoding" to "Zapis tego parametru nie jest obsługiwany.",
    "bad_password" to "Błędne hasło.",
    "locked" to "Zbyt wiele prób - spróbuj za chwilę.",
    "can_timeout" to "Brak odpowiedzi kotła.",
    "verify_failed" to "Odczyt zwrotny nie potwierdził zapisu.",
    "unauthorized" to "Sesja wygasła - połącz ponownie.", "read_only_client" to "Ten telefon jest sparowany tylko do odczytu.", "dev_locked" to "Konto DEV zablokowane - podaj hasło DEV.",
)

const val OFFLINE_MSG = "Moduł jest offline – zmiana niemożliwa. Pokazuję ostatnie znane wartości."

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
    override val level = MutableStateFlow(0)
    override val fullMode = MutableStateFlow(true)
    private val _absent = MutableStateFlow<Set<String>>(emptySet())   // tylko w pamieci: po aktualizacji firmware kotla parametry maja wrocic
    override val absent: StateFlow<Set<String>> = _absent
    private var job: Job? = null
    private var timeSynced = false
    private var lastTimeAttempt = 0L
    private var svcPw: String? = null
    override val serviceUnlocked: Boolean get() = svcPw != null
    private fun base() = (if (host.startsWith("http")) host else "http://$host").trimEnd('/')

    suspend fun call(method: String, path: String, body: JSONObject? = null): JSONObject = withContext(Dispatchers.IO) {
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
        val now = System.currentTimeMillis(); val phone = (now + java.util.TimeZone.getDefault().getOffset(now)) / 1000L   // zegar kotla NIE zna strefy: timestamp = czas LOKALNY zapisany jak UTC (RE PASS 62; odczyt 0x2165 z kotla 2026-12-22 = czas lokalny). Wyslanie UTC cofaloby zegar i harmonogramy o 1-2 h
        val j = call("GET", "/api/time"); val boiler = j.optLong("boiler_timestamp", 0L)
        if (!force && boiler > 0L && kotlin.math.abs(phone - boiler) <= 120L) return null
        val p = call("POST", "/api/time", JSONObject().put("epoch", phone))
        if (!p.optBoolean("ok")) return (if (p.optString("code") == "read_only_client") "Ten telefon jest sparowany tylko do odczytu (zmień w Więcej › Moduł › Połączone urządzenia)." else "Nie udało się zsynchronizować zegara kotła: " + err(p)).also { Ctl.notify(it) }
        if (p.optLong("boiler_timestamp", 0L) != phone) return "Kocioł nie potwierdził synchronizacji zegara.".also { Ctl.notify(it) }
        Ctl.notify("Zegar kotła zsynchronizowany z telefonem."); return null
    }
    override suspend fun syncClockNow(): String? { offline()?.let { return it }; return syncPhoneTime(true) }
    override suspend fun devUnlock(password: String): String? { offline()?.let { return it }; val j = call("POST", "/api/dev/unlock", JSONObject().put("password", password)); return if (j.optBoolean("ok")) null else err(j) }
    override suspend fun fwUpdateInfo(): Triple<String, String, Boolean>? { val j = call("GET", "/api/update"); return if (j.optBoolean("ok")) Triple(j.optString("current"), j.optString("latest"), j.optBoolean("available")) else null }
    override suspend fun fwUpdateStart(): String? { offline()?.let { return it }; val j = call("POST", "/api/update"); return if (j.optBoolean("ok")) null else if (j.optString("code") == "read_only_client") "Ten telefon jest sparowany tylko do odczytu (zmień w Więcej › Moduł › Połączone urządzenia)." else err(j) }
    override suspend fun moduleFw(): String? { val j = call("GET", "/api/info"); return if (j.optBoolean("ok")) j.optString("fw").ifEmpty { null } else null }
    override suspend fun fwInstall(bin: ByteArray, expected: String?, onStatus: (String) -> Unit): String? {
        svc()?.let { return it }
        onStatus("Wgrywam do modułu (ok. 20 s)…")
        val up: String? = withContext(Dispatchers.IO) {
            try {
                val c = http.newBuilder().writeTimeout(120, TimeUnit.SECONDS).readTimeout(120, TimeUnit.SECONDS).build()
                val req = Request.Builder().url(base() + "/api/ota/fw").post(bin.toRequestBody("application/octet-stream".toMediaType())).apply { token?.let { header("Authorization", "Bearer $it") } }.build()
                c.newCall(req).execute().use { r ->
                    val t = r.body?.string() ?: ""
                    if (r.isSuccessful && t.contains("\"ok\":true")) null
                    else { val code = try { JSONObject(t).optString("code") } catch (e: Exception) { "" }; if (code == "bad_pack") "Moduł odrzucił plik (to nie jest firmware tego modułu albo plik uszkodzony)" else ERR[code] ?: ("Moduł odrzucił plik (" + code.ifEmpty { "http ${r.code}" } + ")") }
                }
            } catch (e: Exception) { "?" }   // moduł mógł zrestartować się zanim odpowiedział - sprawdzimy wersję poniżej
        }
        if (up != null && up != "?") return up
        onStatus("Moduł się restartuje, sprawdzam wersję…")
        for (i in 0 until 40) {
            delay(3000); val v = moduleFw()
            if (expected == null) { if (v != null && i >= 3) { onStatus("Moduł działa na wersji $v"); return null } }
            else {
                if (v != null && v.removePrefix("v") == expected.removePrefix("v")) return null
                if (v != null && i > 4 && up == null) return "Moduł działa na wersji $v zamiast $expected (możliwe wycofanie po nieudanym starcie)"
            }
        }
        return if (expected == null) "Moduł nie odpowiedział po restarcie w ciągu 2 minut" else "Moduł nie zgłosił wersji $expected w ciągu 2 minut"
    }
    override suspend fun fwUpdateStatus(): Pair<Int, String>? { val j = call("GET", "/api/update/status"); return if (j.optBoolean("ok")) j.optInt("state") to j.optString("msg") else null }
    override suspend fun betaInfo(): Pair<String, String>? { val j = call("GET", "/api/dev/beta"); return if (j.optBoolean("ok")) j.optString("current") to j.optString("version") else null }
    override suspend fun betaStart(): String? { val j = call("POST", "/api/dev/beta/update"); return if (j.optBoolean("ok")) null else err(j) }
    override suspend fun betaStatus(): Pair<Int, String>? { val j = call("GET", "/api/dev/beta/status"); return if (j.optBoolean("ok")) j.optInt("state") to j.optString("msg") else null }

    private suspend fun poll(): Boolean {
        val j = call("GET", "/api/state?all=1")   // REST: bez all=1 modul zwraca tylko zestaw podstawowy (CO/CWU/paliwo = "--")
        if (!j.optBoolean("ok")) { connected.value = false; if (j.optString("code") == "unauthorized" && !authNotified) { authNotified = true; Ctl.notify("Moduł odwołał to połączenie - połącz się ponownie w Więcej › Moduł.") }; return false }
        connected.value = true; fullMode.value = true; val v = j.optJSONObject("v") ?: return true; val m = HashMap(_values.value)
        for (k in v.keys()) m[normPid(k)] = v.getDouble(k); _values.value = m
        if (_absent.value.isNotEmpty()) _absent.value = _absent.value - m.keys   // PID, ktory dostal wartosc, wraca do list
        
        return true
    }
    override suspend fun read(pids: List<String>): Map<String, Double> {
        val out = HashMap<String, Double>()
        for (chunk in pids.chunked(12)) {
            val j = call("GET", "/api/params?pids=" + chunk.joinToString(",")); val v = j.optJSONObject("values") ?: continue
            val got = HashSet<String>(); for (k in v.keys()) { out[normPid(k)] = v.getDouble(k); got += normPid(k) }
            val ab = j.optJSONArray("absent")   // brak pola (starszy modul) = zachowanie bez zmian; PID bez wartosci i bez wpisu w absent = jeszcze nie odczytany (PENDING)
            if (ab != null) { val a = HashSet<String>(); for (i in 0 until ab.length()) a += normPid(ab.optString(i)); _absent.value = (_absent.value - chunk.map { normPid(it) }.toSet()) + (a - got) }
        }
        return out
    }
    override suspend fun write(pid: String, v: Double): String? {
        offline()?.let { return it }
        val j = call("PUT", "/api/param/" + fmtPid(pid), JSONObject().put("value", v)); if (!j.optBoolean("ok")) return err(j)
        if (_values.value.containsKey(fmtPid(pid))) _values.value = HashMap(_values.value).also { it[fmtPid(pid)] = j.optDouble("v", v) }; return null   // tylko zestaw na zywo; reszta idzie przez odczyt parametrow
    }

    override suspend fun alarms(): List<AlarmRow>? = call("GET", "/api/alarms?n=8").takeIf { it.optBoolean("ok") }?.optJSONArray("alarms")?.objs()?.map {
        val act = it.optBoolean("active"); val unc = if (it.has("unconfirmed")) it.optBoolean("unconfirmed") else !it.optBoolean("acked")
        AlarmRow(it.optInt("n"), it.optInt("code"), it.optString("text").ifBlank { AlarmTexts.text(it.optInt("code")) }, if (act) "AKTYWNY" else if (unc) "niepotwierdzony" else "potwierdzony", act, unc, it.optLong("ts", 0L))
    }
    override suspend fun alarmAck(n: Int): String? { offline()?.let { return it }; val j = call("POST", "/api/alarms/ack", JSONObject().put("n", n)); return if (j.optBoolean("ok")) null else err(j) }
    override suspend fun network(): List<NodeRow> = (call("GET", "/api/network").optJSONArray("nodes")?.objs() ?: emptyList()).map { NodeRow(it.optInt("node"), it.optString("name"), it.optString("state")) }
    override fun close() { job?.cancel(); job = null }
    // ---- operacje serwisowe: najpierw odblokowanie haslem (5 min); haslo trzymane tylko w pamieci procesu i odnawiane automatycznie
    override suspend fun serviceUnlock(password: String): String? { offline()?.let { return it }; val j = call("POST", "/api/service/unlock", JSONObject().put("password", password)); if (!j.optBoolean("ok")) return err(j); svcPw = password; return null }
    private suspend fun svc(): String? { offline()?.let { return it }; val pw = svcPw ?: return "Najpierw odblokuj operacje serwisowe hasłem urządzenia."; val j = call("POST", "/api/service/unlock", JSONObject().put("password", pw)); return if (j.optBoolean("ok")) null else { svcPw = null; err(j) } }
    private suspend fun svcCall(method: String, path: String, body: JSONObject? = null): String? { svc()?.let { return it }; val j = call(method, path, body); return if (j.optBoolean("ok")) null else err(j) }
    override suspend fun wifiStatus(): String { val j = call("GET", "/api/wifi"); return if (j.optBoolean("ok")) j.optString("ssid", "--") + if (j.optBoolean("connected")) " ●" else " ○" else err(j) }
    override suspend fun wifiScan(): List<Pair<String, Int>> { if (svc() != null) return emptyList(); return (call("GET", "/api/wifi/scan").optJSONArray("networks")?.objs() ?: emptyList()).map { it.optString("ssid") to it.optInt("rssi") }.distinctBy { it.first } }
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
    override suspend fun diag(): List<Pair<String, String>> {
        val j = call("GET", "/api/diag"); if (!j.optBoolean("ok")) return emptyList()
        fun t(sec: Long) = when { sec >= 86400 -> "${sec / 86400} d ${sec % 86400 / 3600} h"; sec >= 3600 -> "${sec / 3600} h ${sec % 3600 / 60} min"; else -> "${sec / 60} min" }
        return listOfNotNull("Wersja" to j.optString("fw"), if (j.has("rssi")) "Sygnał Wi‑Fi" to "${j.optInt("rssi")} dBm".replace('-', '−') else null, if (j.has("ssid")) "Sieć" to j.optString("ssid") else null,
            if (j.has("uptime")) "Działa od" to t(j.optLong("uptime")) else null, if (j.has("reset")) "Ostatni start" to when (val r = j.optInt("reset")) { 1 -> "włączenie zasilania"; 3 -> "restart"; 4 -> "błąd programu"; 5, 6, 7 -> "zawieszenie"; 9 -> "spadek zasilania"; else -> "kod $r" } else null, if (j.has("can")) "Kocioł na magistrali" to if (j.optBoolean("can")) "odpowiada" else "brak odpowiedzi" else null,
            if (j.has("can_age_ms")) "Ostatnia odpowiedź" to num(j.optLong("can_age_ms") / 1000.0, 1) + " s temu" else null, if (j.has("heap_free")) "Wolna pamięć" to "${j.optLong("heap_free") / 1024} KB" else null)
    }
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
        return Paired(id.getString("id"), id.optString("name", "PelletCAN"), host, j.getString("token")) to null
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
