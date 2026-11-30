#pragma once
#include "esp_http_server.h"
namespace ota {
esp_err_t handle_fw(httpd_req_t* r);               // POST /api/ota/fw: zwykly plik .bin (bez podpisu/klucza); zapis do nieaktywnego slotu, boot po kontroli obrazu i nazwy projektu
struct BetaStatus { int state; int pct; char msg[64]; };   // state: 0 bezczynny, 1 sprawdzanie, 2 pobieranie, 3 weryfikacja, 4 gotowe (restart), 5 blad
bool beta_check(char* version, size_t vn, char* err, size_t en, bool stable = false);     // GET <base>/beta.json (stable: <release>/latest.json) -> "version"
bool beta_start(bool stable = false);                                                   // zadanie: pobierz <base>/tekla_pellet_beta.bin (zwykly .bin), skontroluj obraz, zapisz do slotu, restart
BetaStatus beta_status();
int update_cached(char* version, size_t vn, char* err, size_t en);   // wynik tla-kontroli wydania stabilnego (bez blokowania HTTP): 1 = jest wersja, 0 = jeszcze sprawdzam, -1 = blad (err)
void update_check_start();                          // zadanie w tle: sprawdza latest.json po starcie i co 30 min (przy bledzie co 5 min)
bool version_newer(const char* latest, const char* current);        // porownanie X.Y.Z (prefiks v i przyrostek po - ignorowane)
bool beta_set_url(const char* url); void beta_get_url(char* out, size_t cap);
void boot_checks();                                // start zadania "zdrowego startu" (mark_app_valid po 30 s, gdy HTTP i CAN dzialaja; inaczej rollback)
void note_healthy_condition(bool http_up, bool can_init_ok);
}
