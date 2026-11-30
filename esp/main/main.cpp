#include "auth.hpp"
#include "ble.hpp"
#include "bus.hpp"
#include "net.hpp"
#include "ota.hpp"
#include "web.hpp"
#include "nvs_flash.h"
#include "nvs.h"
#include "esp_log.h"
extern "C" void app_main() {
  esp_err_t e = nvs_flash_init(); if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) { nvs_flash_erase(); nvs_flash_init(); }
  {   // Aktualizacja OTA ze starego firmware PelletCAN v1: jego dane w NVS (przestrzen "tpc": Wi-Fi, haslo, tokeny) NIE sa przenoszone - czysty start, parowanie od nowa (BLE / AP)
    nvs_handle_t h; if (nvs_open("tpc", NVS_READONLY, &h) == ESP_OK) { nvs_close(h); ESP_LOGW("main", "wykryto dane starego firmware v1 - czyszcze NVS (czysty start)"); nvs_flash_erase(); nvs_flash_init(); }
  }
  ota::update_check_start();
  ota::boot_checks();                                   // rollback slotu UI + zadanie "zdrowego startu" (FW oznaczony poprawnym po 30 s, gdy HTTP i CAN dzialaja)
  net::start(); ble::start();
  bool can = bus::start(); bool http = web::start();
  ota::note_healthy_condition(http, can);
  ESP_LOGI("main", "start: CAN=%d HTTP=%d skonfigurowane=%d (tryb domyslny: tylko odczyt)", can, http, auth::configured());
}
