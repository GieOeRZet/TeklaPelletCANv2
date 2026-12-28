package pl.tekla.nowa

/** Objasnienia nastaw prostym jezykiem. Tylko to, co potwierdza RE (docs/RE_*.md i ESTYMA_RE/docs/SPECYFIKACJA_ZAMIENNIKA.md); brak wpisu = sama nazwa z panelu.
 *  Klucz = PID bazowy (obiegi CO 2-4 maja ten sam opis). */
val HELP: Map<String, String> = mapOf(
    // kociol
    "0x2003" to "Stała temperatura kotła w programie ręcznym.",
    "0x2208" to "O ile stopni poniżej zadanej palnik ma ruszyć.",
    "0x2291" to "O ile stopni powyżej zadanej palnik ma zgasnąć.",
    "0x2207" to "Poniżej tej temperatury kocioł nie oddaje ciepła. Chroni przed zimną wodą w kotle.",
    "0x3708" to "Jak długo pompa kotła pracuje po zgaśnięciu palnika.",
    "0x3508" to "Od tej godziny kocioł ogranicza głośne czyszczenie.", "0x3509" to "Do tej godziny kocioł ogranicza głośne czyszczenie.",
    "0x216C" to "Mieszacz powrotu pilnuje, żeby do kotła nie wracała chłodniejsza woda.", "0x216E" to "Czas pełnego otwarcia siłownika mieszacza. Przepisz go z tabliczki siłownika.",
    "0x3604" to "Poniżej tego stanu peletu palnik staje (alarm „Brak paliwa”).", "0x3603" to "Poniżej tego stanu pojawia się alarm „Rezerwa paliwa”.",
    "0x3129" to "Poniżej tego ciśnienia pojawia się alarm.", "0x312A" to "Powyżej tego ciśnienia pojawia się alarm.",
    // obieg CO
    "0x2032" to "Temperatura w pokoju w godzinach komfortu. Działa, gdy jest czujnik pokojowy.", "0x2048" to "Temperatura w pokoju w trybie Eko. Działa, gdy jest czujnik pokojowy.",
    "0x22BD" to "O ile musi się ochłodzić w pokoju, żeby grzanie ruszyło.", "0x22C1" to "Poprawka, gdy czujnik pokazuje inaczej niż termometr.",
    "0x2142" to "Pogodowy: woda wg krzywej. Ręczny: stała temperatura wody.", "0x2146" to "Temperatura wody w grzejnikach w trybie ręcznym.",
    "0x22C5" to "Punkt krzywej: woda w grzejnikach, gdy na dworze jest −20°.", "0x400C" to "Punkt krzywej: woda w grzejnikach, gdy na dworze jest −10°.", "0x22C9" to "Punkt krzywej: woda w grzejnikach, gdy na dworze jest 0°.", "0x22CD" to "Punkt krzywej: woda w grzejnikach, gdy na dworze jest +10°.",
    "0x2315" to "Obieg sam przestaje grzać, gdy sterownik rozpozna lato.", "0x22D1" to "Skąd obieg bierze ciepło.", "0x22B1" to "O ile cieplejszą wodę zamawia obieg w kotle, niż sam potrzebuje.",
    "0x22A1" to "Czym sterownik mierzy temperaturę w pokoju. Termostat to tylko styk: grzej albo nie grzej.", "0x22D5" to "Woda w grzejnikach nigdy nie dostanie wyższej zadanej.",
    "0x22D9" to "O ile stopni zmienić wodę za każdy stopień różnicy w pokoju.", "0x22E5" to "O ile chłodniejsza jest woda w trybie Eko i poza planem.", "0x22E9" to "Gdy obieg potrzebuje chłodniejszej wody, pompa nie rusza.",
    "0x22B5" to "Czas pełnego otwarcia siłownika mieszacza. Przepisz go z tabliczki siłownika.", "0x22F1" to "Pompa pracuje bez przerwy, także w Eko.",
    // CWU
    "0x2010" to "Temperatura wody w godzinach komfortu i dla „Zagrzej teraz”.", "0x2012" to "Temperatura wody w trybie Eko i poza planem.", "0x2210" to "Jednorazowo grzeje wodę do temperatury komfortowej.",
    "0x2212" to "O ile musi ostygnąć woda, żeby podgrzewanie ruszyło.", "0x2297" to "We wtorek o 1:00 podgrzewa wodę do temperatury maksymalnej.", "0x300D" to "Gdy grzeje się woda, pompy ogrzewania stają.",
    "0x374B" to "Jak długo pracuje pompa cyrkulacji. Działa w godzinach komfortu, gdy woda ma co najmniej 40°.", "0x374C" to "Przerwa między włączeniami pompy cyrkulacji.",
    "0x2214" to "Skąd zasobnik bierze ciepło.", "0x2216" to "O ile cieplejszą wodę zamawia zasobnik w kotle, niż sam ma mieć.", "0x2218" to "O ile kocioł musi być cieplejszy od zasobnika, żeby ruszyła pompa.", "0x201C" to "Powyżej tej temperatury pompa zawsze staje. Do tej temperatury grzeje ochrona przed legionellą.",
    // bufor
    "0x2114" to "Gdy góra bufora spadnie poniżej, zaczyna się ładowanie.", "0x2115" to "Ładowanie kończy się, gdy dół bufora przekroczy tę temperaturę.", "0x299B" to "O ile cieplejszą wodę zamawia bufor w kotle podczas ładowania.", "0x3170" to "O ile kocioł musi być cieplejszy od dołu bufora, żeby go ładować.",
    // palnik
    "0x2273" to "Dodaje albo odejmuje powietrze przy każdej mocy.", "0x2270" to "Najniższa moc, z jaką pracuje palnik.", "0x2271" to "Najwyższa moc, z jaką pracuje palnik.", "0x2292" to "Ile energii ma kilogram Twojego peletu. Jest na worku. Służy do obliczania mocy w kW.",
    "0x2272" to "Ile peletu podajnik podaje na godzinę. Zważ 10 minut podawania i pomnóż przez 6.", "0x2257" to "Czas podawania w cyklu przy pełnej mocy. Policzysz go w „Tabele nastaw”.", "0x2256" to "Dawka peletu do pierwszego rozpalenia. Druga próba bierze połowę, trzecia jedną trzecią.",
    "0x226A" to "Powyżej tej jasności sterownik uznaje, że jest płomień.", "0x2289" to "Dmuchawa podczas rozpalania.", "0x3704" to "Dmuchawa podczas rozżarzania.", "0x300C" to "Dmuchawa podczas wygaszania.", "0x2290" to "Ile trwa rozżarzanie przed normalną pracą.",
    "0x299A" to "Ile paliwa podawać podczas rozżarzania, w procentach pełnej dawki.", "0x226B" to "Ile minut bez płomienia kończy wygaszanie.", "0x3605" to "Powietrze regulowane wg sondy lambda.", "0x2258" to "Ile razy ruszt się porusza podczas czyszczenia.",
    "0x2999" to "Po tylu godzinach ciągłej pracy palnik sam się wygasza, czyści i rozpala ponownie.", "0x3715" to "Jak długo palnik podtrzymuje żar, zanim się wygasi. 0 wyłącza podtrzymanie.", "0x3716" to "Ile paliwa podawać podczas podtrzymania.", "0x3717" to "Dmuchawa podczas podtrzymania.",
    "0x225A" to "Jak szybko palnik zmienia moc.", "0x3003" to "Jak długo ruszt porusza się podczas pracy. Przy 0 czyści się przed rozpaleniem.", "0x370B" to "Podajnik palnika pracuje tyle procent czasu podajnika zasobnika.", "0x3700" to "Co ile sekund podajnik podaje kolejną porcję.",
    // konfiguracja
    "0x3720" to "Z ilu godzin sterownik liczy średnią temperaturę na dworze.", "0x372A" to "Gdy średnia na dworze osiągnie tę wartość, zaczyna się lato. Kończy się 2° niżej.", "0x3747" to "Poprawka czujnika na dworze.",
    "0x3600" to "Ile peletu mieści pełny zasobnik.", "0x2105" to "Ile osobnych obiegów grzejników lub podłogówki obsługuje kocioł.", "0x2106" to "Zasobnik ciepłej wody podłączony do kotła.", "0x2107" to "Bufor ciepła podłączony do kotła.", "0x2108" to "Kolektory słoneczne podłączone do kotła.",
    "0x404E" to "Kasuje całą pamięć alarmów kotła, także alarmy aktywne.",
    "0x3505" to "Skąd kocioł zna temperaturę na dworze.", "0x350A" to "Czujnik na rurze powrotnej do kotła.", "0x350C" to "Ten kocioł steruje kolejnymi kotłami.",
)
/** Opis wiersza; obiegi 2-4 maja rejestry przesuniete o numer obiegu. */
fun helpFor(pid: String?, listKey: String): String? { if (pid == null) return null; HELP[pid]?.let { return it }; if (!listKey.contains("|OGRZEWANIE|")) return null; val n = listKey.substringBefore('|').removePrefix("0x").toInt(16); return if (n in 2..4) HELP[pidPlus(pid, -(n - 1))] else null }

/** Nazwy z panelu, ktore maja literowke albo skrot, pokazujemy poprawnie; reszta bez zmian. */
private val NAMES = mapOf("0x3502" to "Moduł rozszerzający obiegi", "0x2105" to "Liczba obiegów grzewczych", "0x22A1" to "Czujnik pokojowy", "0x370B" to "Podawanie palnika", "0x3517" to "Opóźnienie zwiększenia mocy", "0x3518" to "Opóźnienie zmniejszenia mocy", "0x22D9" to "Korekta wody od pokoju", "0x22E9" to "Minimalna temperatura dla pompy",
    "0x22C5" to "Woda przy −20°", "0x400C" to "Woda przy −10°", "0x22C9" to "Woda przy 0°", "0x22CD" to "Woda przy +10°", "0x2146" to "Stała temperatura wody", "0x372A" to "Lato zaczyna się od", "0x3508" to "Cisza nocna od", "0x3509" to "Cisza nocna do", "0x3129" to "Ciśnienie najniższe", "0x312A" to "Ciśnienie najwyższe", "0x22A5" to "Czujnik wody w obiegu", "0x22F9" to "Obniżanie dla ochrony powrotu", "0x299D" to "Dmuchawa z czujnikiem obrotów")
fun rowName(pid: String?, label: String, listKey: String = ""): Pair<String, String> { val (n, u) = splitUnit(label); val base = if (listKey.contains("|OGRZEWANIE|") && pid != null) pidPlus(pid, -(listKey.substringBefore('|').removePrefix("0x").toInt(16) - 1)) else pid
    val unit = if (base == "0x3508" || base == "0x3509") ":00" else u; return (NAMES[base] ?: n) to unit }
