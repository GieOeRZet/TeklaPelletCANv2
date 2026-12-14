package pl.tekla.pellet

import kotlinx.coroutines.delay
import org.json.JSONObject

/** Presety fabryczne parametrow dla modelu kotla (tabela 23 z binarki panelu; assets/presety_modeli.json = data/presety_modeli.json, generator tools/gen_presety_modeli.py).
 *  Kod modelu = rejestr 0x0004. Tylko podpowiedz w oknie edycji (nic nie jest zapisywane do kotla). Wartosci w pliku sa surowe (przed skala PID). */
object Presets {
    private val doc: JSONObject? by lazy { try { JSONObject(Ctl.ctx.assets.open("presety_modeli.json").bufferedReader().use { it.readText() }).optJSONObject("models") } catch (e: Exception) { null } }
    private var code: Int? = null

    /** Podpowiedz „Fabryczne (model): wartosc” albo null, gdy brak modelu/presetu dla tego parametru. */
    suspend fun hint(src: DataSource, pid: String, scale: Double): String? {
        val models = doc ?: return null
        var c = code
        var tries = 0
        while (c == null && tries < 3) { c = try { src.read(listOf("0x0004"))["0x0004"]?.toInt() } catch (e: Exception) { null }; if (c == null) { tries++; delay(1500) } }
        if (c == null) return null; code = c
        val m = models.optJSONObject(c.toString()) ?: return null
        val p = m.optJSONObject("p") ?: return null
        if (!p.has(pid)) return null
        val v = p.getDouble(pid) * (if (scale > 0.0) scale else 1.0)
        return "Fabryczne (" + m.optString("name") + "): " + f1(v, if (scale < 1.0) 1 else 0)
    }
}
