// Pierwsza konfiguracja przez strone WWW z proba polaczenia: dlaczego Wi-Fi nie dalo adresu IP.
// Czysta logika (kody powodow rozlaczenia z esp_wifi_types), testowana na hoscie; laczenie i zapis sa w esp/main/net.cpp.
#pragma once
#include <cstdint>
namespace tekla {
class SetupWatch {
 public:
  static constexpr int kAuthFails = 3;                                // tyle odrzuconych hasel z rzedu konczy probe bez czekania do konca limitu
  void begin() { auth_ = 0; last_ = 0; linked_ = false; }
  void on_linked() { linked_ = true; auth_ = 0; }                     // polaczono z siecia (jeszcze bez adresu)
  void on_disconnect(int reason) { last_ = reason; if (is_auth(reason)) auth_++; else auth_ = 0; }
  bool give_up() const { return auth_ >= kAuthFails; }
  const char* reason() const { return linked_ ? "no_ip" : is_auth(last_) ? "password" : is_missing(last_) ? "no_network" : "no_link"; }
  static bool is_auth(int r) { return r == 14 || r == 15 || r == 202 || r == 204; }        // MIC_FAILURE, 4WAY_HANDSHAKE_TIMEOUT, AUTH_FAIL, HANDSHAKE_TIMEOUT
  static bool is_missing(int r) { return r == 201 || (r >= 210 && r <= 212); }               // NO_AP_FOUND i odmiany (zabezpieczenia, prog sygnalu)
 private:
  volatile int auth_ = 0, last_ = 0; volatile bool linked_ = false;   // zapis z petli zdarzen, odczyt z zadania proby
};
}  // namespace tekla
