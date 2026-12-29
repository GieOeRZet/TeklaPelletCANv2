#pragma once
#include <cstddef>
#include <cstdint>
namespace net {
struct IpCfg { bool dhcp = true; uint32_t ip = 0, mask = 0, gw = 0, dns1 = 0, dns2 = 0; };   // adresy w porzadku "a.b.c.d" = a<<24|...
void start();                                       // Wi-Fi STA (zapisane dane) albo AP pierwszej konfiguracji; mDNS z ID i TXT; zadanie awaryjnego AP
bool connected();
int64_t down_s();                                    // sekundy bez Wi-Fi (0 gdy polaczono)
int64_t up_s();                                      // sekundy od uzyskania IP (0 gdy brak)
bool wifi_save(const char* ssid, const char* pass);  // zapis danych Wi-Fi do NVS (pierwsza konfiguracja)
enum SetupState : uint8_t { SETUP_IDLE, SETUP_TRYING, SETUP_OK, SETUP_FAILED };
constexpr int kSetupTryS = 40, kSetupShowS = 300;    // limit proby; jak dlugo po sukcesie AP jeszcze dziala, zeby strona pokazala adres
bool setup_try(const char* ssid, const char* pass, const char* password, const char* recovery);   // pierwsza konfiguracja z proba polaczenia (asynchronicznie, AP dziala dalej); zapis dopiero po uzyskaniu IP; dane musza byc sprawdzone; false = zajete
SetupState setup_state(const char** why);            // why (SETUP_FAILED): password | no_network | no_ip | no_link | save
size_t scan_json(char* out, size_t cap);
void current_ssid(char* out, size_t cap);
bool wifi_apply(const char* ssid, const char* pass); // asynchronicznie: laczy z nowa siecia; bez IP w 40 s wraca do poprzedniej; zapis NVS dopiero po sukcesie
void ip_get(IpCfg* saved, IpCfg* current, bool* pending);
bool ip_apply(const IpCfg& c);                       // asynchronicznie; po zmianie klient musi w 60 s wywolac ip_confirm z nowego adresu, inaczej powrot do poprzednich ustawien
void ip_confirm();
struct AntStatus { bool saved, active, trial, fallback; const char* result; int before, after; };   // true = zewnetrzna U.FL
void antenna_get(AntStatus* s);
bool antenna_apply(bool external);                   // asynchronicznie: proba do 45 s, zapis dopiero po sukcesie, inaczej powrot; false = zajete
void refresh_identity();                             // nazwa urzadzenia i TXT mDNS po zmianie nazwy
}
