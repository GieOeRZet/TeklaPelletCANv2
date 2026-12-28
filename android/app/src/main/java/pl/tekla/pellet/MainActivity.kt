package pl.tekla.pellet

import android.content.Context
import android.graphics.BitmapFactory
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.core.view.WindowCompat
import androidx.compose.runtime.*
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch

/** Stan aplikacji (jedna instancja na proces): model, aktywne zrodlo danych (demo / ESP), obrazy z assets. */
object Ctl {
    lateinit var ctx: Context
    lateinit var model: AppModel
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)
    var startScreen: String? = null
    var injected: Map<String, Double> = emptyMap()   // do zrzutow w CI: --es inject "palnik.state=3;kociol.temp=45.5" (nadpisuje wartosci demo po symulacji)
    var injectedAbsent: Set<String> = emptySet()      // do zrzutow w CI: --es absent "palnik.lambda_oxygen,co1.max_temp" (tryb demo: te parametry sa nieobecne w kotle)
    var freeze = false                                // --ez freeze true: bez symulacji cyklu palnika, tylko store + inject
    var startTick = 0   // do zrzutow w CI: --ei tick 24 = palnik w fazie pracy
    var source by mutableStateOf<DataSource?>(null)
    val icons = HashMap<Int, ImageBitmap?>()
    val devices = mutableStateListOf<Paired>()
  var appUnlocked by mutableStateOf(false)
    var activeId by mutableStateOf<String?>(null)
    /** Czy aplikacja jest na ekranie (onStart..onStop). W tle nie odpytujemy modulu: stan, alarmy i nastawy czekaja na powrot. */
    private val visible = MutableStateFlow(true)
    suspend fun awaitVisible() { visible.first { it } }
    fun show() { visible.value = true; Discovery.start(ctx); (source as? RemoteSource)?.start() }
    fun hide() { visible.value = false; (source as? RemoteSource)?.close(); Discovery.stop() }
    fun init(c: Context) {
        if (::ctx.isInitialized) return
        ctx = c.applicationContext; model = AppModel(ctx)
        devices.addAll(try { DeviceStore.load(ctx) } catch (e: Exception) { emptyList() }); Discovery.start(ctx)
        val act = DeviceStore.active(ctx)?.let { id -> devices.firstOrNull { it.id == id } }
        if (act != null) connectTo(act) else source = DemoSource(model, scope)   // bez sparowanego modulu: demo z przykladowymi wartosciami
    }
    private fun connectTo(d: Paired) { source?.close(); activeId = d.id; DeviceStore.setActive(ctx, d.id); source = RemoteSource(d.host, scope, d.token, d.id).also { if (visible.value) it.start() } }
    fun useDemo() { source?.close(); activeId = null; DeviceStore.setActive(ctx, null); source = DemoSource(model, scope) }
    /** Dodaje (lub aktualizuje po id) sparowany modul i przelacza na niego. */
    fun addPaired(p: Paired) { devices.removeAll { it.id == p.id }; devices.add(p); DeviceStore.save(ctx, devices); connectTo(p) }
    fun activate(id: String) { devices.firstOrNull { it.id == id }?.let { connectTo(it) } }
    fun forget(id: String) { devices.removeAll { it.id == id }; DeviceStore.save(ctx, devices); if (activeId == id) { if (devices.isNotEmpty()) activate(devices.first().id) else useDemo() } }
    fun deviceMoved(id: String, host: String) { devices.firstOrNull { it.id == id }?.let { it.host = host; DeviceStore.save(ctx, devices) } }
    fun activeName(): String = devices.firstOrNull { it.id == activeId }?.name ?: "TeklaPellet"
    fun notify(msg: String) { scope.launch { android.widget.Toast.makeText(ctx, msg, android.widget.Toast.LENGTH_LONG).show() } }
    /** Wyglad: 0 systemowy, 1 jasny, 2 ciemny (pamietany w aplikacji). */
    var themeMode: Int
        get() = ctx.getSharedPreferences("tp", Context.MODE_PRIVATE).getInt("theme_mode", 0)
        set(v) { ctx.getSharedPreferences("tp", Context.MODE_PRIVATE).edit().putInt("theme_mode", v).apply(); Pal.mode = v }
    /** Automatyczna synchronizacja zegara kotla z telefonem (zapis do kotla) - domyslnie WYLACZONA. */
    var autoTime: Boolean
        get() = ctx.getSharedPreferences("tp", Context.MODE_PRIVATE).getBoolean("auto_time", false)
        set(v) { ctx.getSharedPreferences("tp", Context.MODE_PRIVATE).edit().putBoolean("auto_time", v).apply() }
    val clientName: String get() = ("Android " + android.os.Build.MODEL).take(23).replace("\"", "").replace("\\", "")
    fun icon(n: Int): ImageBitmap? = icons.getOrPut(n) { try { ctx.assets.open("ic/$n.png").use { BitmapFactory.decodeStream(it)?.asImageBitmap() } } catch (e: Exception) { null } }
}

class MainActivity : androidx.fragment.app.FragmentActivity() {
    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        PermResult.cb?.let { PermResult.cb = null; it() }
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        WindowCompat.getInsetsController(window, window.decorView).apply {
            isAppearanceLightStatusBars = false
            isAppearanceLightNavigationBars = false
        }
        Ctl.startTick = intent?.getIntExtra("tick", 0) ?: 0
        Ctl.freeze = intent?.getBooleanExtra("freeze", false) ?: false
        Ctl.injected = (intent?.getStringExtra("inject") ?: "").split(',', ';').mapNotNull { kv -> val p = kv.split('='); if (p.size == 2) p[0].trim().let { k -> p[1].trim().toDoubleOrNull()?.let { v -> k to v } } else null }.toMap()
        Ctl.injectedAbsent = (intent?.getStringExtra("absent") ?: "").split(',', ';').map { it.trim() }.filter { it.isNotEmpty() }.toSet()
        CrashLog.install(this)
        Ctl.init(this)
        Ctl.appUnlocked = !AppLock.isSet()
        intent?.getStringExtra("pin")?.let { BoilerAccess.unlock(it) }   // do zrzutow w CI: --es pin 900 (fabryczny PIN poziomu 1 z data/access_levels.json)
        Pal.mode = Ctl.themeMode
        intent?.getStringExtra("theme")?.let { Pal.mode = when (it) { "light" -> 1; "dark" -> 2; else -> 0 } }   // do zrzutow w CI: --es theme light
        Ctl.startScreen = intent?.getStringExtra("screen")   // do zrzutow w CI: am start --es screen kociol
        setContent { TeklaApp(); CrashDialog() }
    }

    override fun onStart() { super.onStart(); Ctl.show() }
    override fun onStop() { Ctl.hide(); super.onStop() }
    override fun onUserInteraction() { super.onUserInteraction(); BoilerAccess.touch() }
    override fun onResume() { super.onResume(); Ctl.appUnlocked = !AppLock.isSet() }
    override fun onPause() { BoilerAccess.lock(); Ctl.appUnlocked = false; super.onPause() }
}
