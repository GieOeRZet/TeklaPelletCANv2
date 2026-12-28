package pl.tekla.pellet

import androidx.compose.foundation.*
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.json.JSONArray
import org.json.JSONObject

// Tabele nastaw kotlow Tekla (instrukcja "Tabele nastaw kotlow serii BIO", 02/2025, str. 6-14) + kalkulator czasu podawania.
// Dane: assets/tabele_nastaw.json (= data/tabele_nastaw.json, generator tools/gen_tabele_nastaw.py). Ekran tylko do odczytu: NIC nie jest zapisywane do kotla.
// Procedura producenta (str. 6): kociol OFF, podawanie 600 s (10 min), zwazyc paliwo [kg] x 6 = test wydajnosci [kg/h]; z tabeli czas podawania [s] -> Palnik / Serwis / Podawanie max.

class TabModel(val name: String, val alt: List<String>, val page: Int, val kgh: List<Double>, val czas: List<Double>, val rows: List<Pair<String, String>>, val note: String?) {
    val title: String get() = name + (if (alt.isNotEmpty()) " / " + alt.joinToString(" / ") else "")
}
class TabGroup(val name: String, val models: List<TabModel>)
class TabData(val groups: List<TabGroup>, val codes: Map<String, Pair<String, String?>>)   // codes: kod z parametru system.parameters_set_number -> (nazwa z katalogu panelu, model z tabel albo null)

fun loadTabele(ctx: android.content.Context): TabData {
    val j = JSONObject(ctx.assets.open("tabele_nastaw.json").bufferedReader().use { it.readText() })
    fun nums(a: JSONArray) = (0 until a.length()).map { a.getDouble(it) }
    fun fmt(x: Double) = if (x % 1.0 == 0.0) x.toInt().toString() else x.toString().replace('.', ',')
    val groups = j.getJSONArray("grupy").objs().map { g ->
        TabGroup(g.getString("grupa"), g.getJSONArray("modele").objs().map { m ->
            TabModel(m.getString("model"), m.getJSONArray("alt_models").strs(), m.getInt("strona"), nums(m.getJSONArray("test_kgh")), nums(m.getJSONArray("czas_s")),
                listOf("Powietrze min." to m.getString("powietrze_min"), "Powietrze max" to m.getString("powietrze_max"), "Podawanie fabryczne [s]" to fmt(m.getDouble("podawanie_fabryczne_s")),
                    "Moc min." to m.get("moc_min").toString(), "Moc max" to m.get("moc_max").toString(), "Próg foto" to m.get("prog_foto").toString(), "Dawka startowa paliwa" to m.get("dawka_startowa").toString()),
                m.str("uwagi"))
        })
    }
    val kk = j.getJSONObject("kody_kotla"); val codes = kk.keys().asSequence().associateWith { k -> kk.getJSONObject(k).let { it.getString("nazwa") to it.str("model") } }
    return TabData(groups, codes)
}

/** Czas podawania [s] dla wyniku testu [kg/h]: wartosc z tabeli, a miedzy kolumnami interpolacja liniowa; poza zakresem tabeli = skrajna kolumna (flaga "poza"); trzeci element = indeks najblizszej kolumny. */
fun feedTime(m: TabModel, x: Double): Triple<Double, Boolean, Int> {
    val k = m.kgh; val t = m.czas
    val near = k.indices.minByOrNull { Math.abs(k[it] - x) } ?: 0
    if (x <= k.first()) return Triple(t.first(), x < k.first(), near)
    if (x >= k.last()) return Triple(t.last(), x > k.last(), near)
    val i = k.indices.first { k[it + 1] >= x }
    val f = (x - k[i]) / (k[i + 1] - k[i])
    return Triple(t[i] + (t[i + 1] - t[i]) * f, false, near)
}

private fun parseNum(s: String): Double? = s.trim().replace(',', '.').toDoubleOrNull()
private fun r1(x: Double): String = (Math.round(x * 10.0) / 10.0).let { if (it % 1.0 == 0.0) it.toInt().toString() else it.toString().replace('.', ',') }
private fun r1dot(x: Double): String = r1(x).replace(',', '.')

@Composable
private fun PickerRow(label: String, value: String, items: List<String>, onPick: (Int) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Box {
        RowItem(label, "$value  ▾") { open = true }
        DropdownMenu(open, { open = false }) { items.forEachIndexed { i, s -> DropdownMenuItem(text = { Text(s) }, onClick = { open = false; onPick(i) }) } }
    }
}

@Composable
fun TabeleNastawView(ui: Ui) {
    val ctx = LocalContext.current
    val data = remember { loadTabele(ctx) }; val groups = data.groups
    var gi by rememberSaveable { mutableIntStateOf(0) }; var mi by rememberSaveable { mutableIntStateOf(0) }
    val g = groups[gi.coerceIn(0, groups.lastIndex)]; val m = g.models[mi.coerceIn(0, g.models.lastIndex)]
    var kg by rememberSaveable { mutableStateOf("") }; var kgh by rememberSaveable { mutableStateOf("") }   // dwa pola: waga z 10 min [kg] (x6) i wynik [kg/h]; zmiana jednego przelicza drugie
    val x = parseNum(kgh)
    // Typ kotla z parametru system.parameters_set_number ("Parameters set Number", katalog 23 modeli panelu): gdy da sie dopasowac do tabel, model wybiera sie sam (mozna zmienic recznie)
    var detected by rememberSaveable { mutableStateOf<String?>(null) }; var autoDone by rememberSaveable { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        if (autoDone) return@LaunchedEffect
        val v = try { ui.src.read(listOf("system.parameters_set_number"))["system.parameters_set_number"] } catch (e: Exception) { null }; autoDone = true
        val code = v?.let { Math.round(it).toInt().toString() }; val e = code?.let { data.codes[it] } ?: return@LaunchedEffect
        detected = e.first + (if (e.second == null) " (brak odpowiednika w tabelach – wybierz model ręcznie)" else "")
        if (e.second != null) groups.forEachIndexed { a, gr -> gr.models.forEachIndexed { b, mo -> if (mo.name == e.second) { gi = a; mi = b } } }
    }
    // Aktualne nastawy w kotle (tylko odczyt): "Podawanie max" palnik.max_feeding [s] i "Test wydajnosci" palnik.feeder_rate [kg/h] - skale 0,1 z modelu (RE: presety "Max Feeding [s]" w 0,1 s, "Feeder rate [dkg/h]")
    var boilerFeed by remember { mutableStateOf<Double?>(null) }; var boilerRate by remember { mutableStateOf<Double?>(null) }
    LaunchedEffect(Unit) { val r = try { ui.src.read(listOf("palnik.max_feeding", "palnik.feeder_rate")) } catch (e: Exception) { emptyMap() }; boilerFeed = r["palnik.max_feeding"]; boilerRate = r["palnik.feeder_rate"] }
    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Card("KOCIOŁ") {
            PickerRow("Typ kotła", g.name, groups.map { it.name }) { gi = it; mi = 0 }
            PickerRow("Model", m.title, g.models.map { it.title }) { mi = it }
            if (detected != null) Text("Z kotła: " + detected, color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp, bottom = 6.dp))
        }
        Card("KALKULATOR CZASU PODAWANIA") {
            Text("Kocioł wyłączony (OFF): podawanie z zasobnika 600 s (10 min), zważ paliwo i wpisz poniżej.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(bottom = 6.dp))
            boilerFeed?.let { RowItem("W kotle teraz: Podawanie max", r1(it) + " s") }
            boilerRate?.let { RowItem("W kotle teraz: test wydajności", r1(it) + " kg/h") }
            OutlinedTextField(kg, { kg = it; val v = parseNum(it); kgh = if (v == null) "" else r1dot(v * 6) }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Waga paliwa z 10 min [kg]") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
            Spacer(Modifier.height(6.dp))
            OutlinedTextField(kgh, { kgh = it; val v = parseNum(it); kg = if (v == null) "" else r1dot(v / 6) }, Modifier.fillMaxWidth(), singleLine = true, label = { Text("Wydajność [kg/h] (= waga x 6)") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
            if (x != null && x > 0) {
                val (t, outside, _) = feedTime(m, x)
                Row(Modifier.fillMaxWidth().padding(top = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text("Wyliczony czas podawania", color = Txt, fontSize = 15.sp, modifier = Modifier.weight(1f))
                    Text(r1(t) + " s", color = Acc, fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
                }
                if (outside) Text("Wynik poza zakresem tabeli (${r1(m.kgh.first())}–${r1(m.kgh.last())} kg/h): pokazano skrajną wartość z tabeli, sprawdź ważenie.", color = Warn, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp))
                Text("Wpisz w sterowniku: Palnik → Serwis → Podawanie max.", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp))
            }
        }
        Card("TABELA NASTAW – ${m.name}") {
            // trafienie w kolumne tabeli = ta kolumna podswietlona; wynik nietypowy = wlasna kolumna wstawiona w odpowiednim miejscu (interpolowany czas)
            val hit = if (x != null && x > 0) m.kgh.indexOfFirst { Math.abs(it - x) < 0.05 } else -1
            val own = x != null && x > 0 && hit < 0
            val cols = m.kgh.indices.map { Triple(m.kgh[it], m.czas[it], if (it == hit) 1 else 0) }.toMutableList()
            if (own) cols.add(m.kgh.indexOfFirst { it > x!! }.let { if (it < 0) cols.size else it }, Triple(x!!, feedTime(m, x).first, 2))
            Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                Column(Modifier.width(120.dp)) {
                    Text("Test [kg/h]", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(vertical = 8.dp))
                    Text("Czas podawania [s]", color = Mut, fontSize = 12.sp, modifier = Modifier.padding(vertical = 8.dp))
                }
                for ((kx, tx, kind) in cols) {
                    val sel = kind != 0
                    Column(Modifier.then(if (sel) Modifier.background(Acc.copy(alpha = if (kind == 2) .45f else .30f), RoundedCornerShape(8.dp)).border(if (kind == 2) 2.dp else 1.dp, Acc, RoundedCornerShape(8.dp)) else Modifier), horizontalAlignment = Alignment.CenterHorizontally) {
                        Text(r1(kx), color = Txt, fontSize = 15.sp, modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp))
                        Text(r1(tx), color = if (sel) Acc else Txt, fontWeight = FontWeight.SemiBold, fontSize = 15.sp, modifier = Modifier.padding(horizontal = 10.dp, vertical = 8.dp))
                    }
                }
            }
            if (own) Text("Podświetlona kolumna to Twój wynik – nie ma go w tabeli producenta, czas jest wyliczony między sąsiednimi kolumnami.", color = Mut, fontSize = 11.sp, modifier = Modifier.padding(top = 4.dp))
            else if (hit >= 0) Text("Twój wynik trafia dokładnie w kolumnę tabeli producenta.", color = Mut, fontSize = 11.sp, modifier = Modifier.padding(top = 4.dp))
            HorizontalDivider(color = Line, modifier = Modifier.padding(top = 4.dp))
            for ((l, v) in m.rows) RowItem(l, v)
            if (m.note != null) Text("Uwaga: " + m.note, color = Warn, fontSize = 12.sp, modifier = Modifier.padding(top = 6.dp))
            Text("Źródło: Tekla, Tabele nastaw kotłów serii BIO (02/2025), str. ${m.page}. Nastawy przyjęto dla peletu 6 mm. Ekran tylko do odczytu – nic nie jest zapisywane do kotła.", color = Mut, fontSize = 11.sp, modifier = Modifier.padding(top = 6.dp))
        }
    }
}
