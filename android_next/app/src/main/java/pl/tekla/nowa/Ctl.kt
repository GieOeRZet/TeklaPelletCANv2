package pl.tekla.nowa

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

/** Stan aplikacji na proces: model, sparowane moduly, aktywne zrodlo danych (demo albo modul). */
object Ctl {
    lateinit var ctx: Context
    lateinit var model: AppModel
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    var injected: Map<String, Double> = emptyMap(); var injectedAbsent: Set<String> = emptySet(); var injectedAlarm: Int? = null; var freeze = false   // tylko demo: testy i zrzuty
    var still = false   // zrzuty: bez animacji ciaglych
    var source by mutableStateOf<DataSource?>(null)
    val devices = mutableStateListOf<Paired>()
    var unlocked by mutableStateOf(false)
    var activeId by mutableStateOf<String?>(null)
    var theme by mutableStateOf(0)   // 0 jak telefon, 1 jasny, 2 ciemny
    val ready get() = ::ctx.isInitialized

    private fun prefs() = ctx.getSharedPreferences("app", Context.MODE_PRIVATE)
    fun init(c: Context) {
        if (ready) return
        ctx = c.applicationContext; model = AppModel(ctx); theme = prefs().getInt("theme", 0)
        devices.addAll(try { DeviceStore.load(ctx) } catch (e: Exception) { emptyList() }); Discovery.start(ctx)
        val act = DeviceStore.active(ctx)?.let { id -> devices.firstOrNull { it.id == id } }
        if (act != null) connectTo(act) else source = DemoSource(model, scope)
    }
    private fun connectTo(d: Paired) { source?.close(); activeId = d.id; DeviceStore.setActive(ctx, d.id); source = RemoteSource(d.host, scope, d.token, d.id).also { it.start() } }
    fun useDemo() { source?.close(); activeId = null; DeviceStore.setActive(ctx, null); source = DemoSource(model, scope) }
    fun addPaired(p: Paired) { devices.removeAll { it.id == p.id }; devices.add(p); DeviceStore.save(ctx, devices); connectTo(p) }
    fun activate(id: String) { devices.firstOrNull { it.id == id }?.let { connectTo(it) } }
    fun forget(id: String) { devices.removeAll { it.id == id }; DeviceStore.save(ctx, devices); if (activeId == id) { if (devices.isNotEmpty()) activate(devices.first().id) else useDemo() } }
    fun deviceMoved(id: String, host: String) { devices.firstOrNull { it.id == id }?.let { it.host = host; DeviceStore.save(ctx, devices) } }
    fun activeName(): String = devices.firstOrNull { it.id == activeId }?.name ?: "Demo"
    fun notify(msg: String) { scope.launch { Nav.say(msg) } }
    fun pickTheme(v: Int) { theme = v; prefs().edit().putInt("theme", v).apply() }
    /** Automatyczne ustawianie zegara kotla z telefonu (zapis do kotla) - domyslnie wylaczone. */
    var autoTime: Boolean
        get() = prefs().getBoolean("auto_time", false)
        set(v) { prefs().edit().putBoolean("auto_time", v).apply() }
    val clientName: String get() = ("Nowa " + android.os.Build.MODEL).take(23).replace("\"", "").replace("\\", "")

    // probki licznika paliwa do prognozy (na modul)
    fun fuelSamples(): List<Pair<Long, Double>> = (prefs().getString("fuel_" + (activeId ?: "demo"), "") ?: "").split(';').mapNotNull { x -> val p = x.split(':'); if (p.size == 2) p[0].toLongOrNull()?.let { t -> p[1].toDoubleOrNull()?.let { t to it } } else null }
    fun fuelKeep(kg: Double) { val old = fuelSamples(); val s = Fuel.keep(old, System.currentTimeMillis(), kg); if (s != old) prefs().edit().putString("fuel_" + (activeId ?: "demo"), s.joinToString(";") { "${it.first}:${it.second}" }).apply() }
}
