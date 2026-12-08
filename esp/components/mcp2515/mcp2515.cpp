#include "mcp2515.hpp"
#include "driver/spi_master.h"
#include "driver/gpio.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_attr.h"
#include <cstring>
namespace mcp {
static spi_device_handle_t dev; static uint32_t ntx, nrx, nerr;
static tekla::CanStats g_st; static tekla::IntLevelGuard g_guard; static volatile uint32_t g_isr_cnt; static TaskHandle_t volatile g_task; static int g_pin_int = -1; static bool g_int_on; static int64_t g_err_us;
enum : uint8_t { CMD_RESET = 0xC0, CMD_READ = 0x03, CMD_WRITE = 0x02, CMD_RTS0 = 0x81, CMD_BITMOD = 0x05, CMD_RDRX0 = 0x90, CMD_RDRX1 = 0x94, CMD_STATUS = 0xA0 };
enum : uint8_t { CANSTAT = 0x0E, CANCTRL = 0x0F, CNF3 = 0x28, CNF2 = 0x29, CNF1 = 0x2A, CANINTE = 0x2B, CANINTF = 0x2C, EFLG = 0x2D, TEC = 0x1C, REC = 0x1D, TXB0CTRL = 0x30, TXB0SIDH = 0x31, RXB0CTRL = 0x60, RXB1CTRL = 0x70, RXM0 = 0x20, RXM1 = 0x24 };
static void xfer(const uint8_t* tx, uint8_t* rx, size_t n) { spi_transaction_t t{}; t.length = n * 8; t.tx_buffer = tx; t.rx_buffer = rx; spi_device_polling_transmit(dev, &t); }
static void wr(uint8_t reg, uint8_t v) { uint8_t b[3] = {CMD_WRITE, reg, v}; xfer(b, nullptr, 3); }
static uint8_t rd(uint8_t reg) { uint8_t tx[3] = {CMD_READ, reg, 0}, rx[3] = {}; xfer(tx, rx, 3); return rx[2]; }
static void bitmod(uint8_t reg, uint8_t mask, uint8_t v) { uint8_t b[4] = {CMD_BITMOD, reg, mask, v}; xfer(b, nullptr, 4); }
static void IRAM_ATTR isr(void*) {                     // minimalny: tylko licznik i powiadomienie zadania (zadnego SPI/logowania)
  g_isr_cnt = g_isr_cnt + 1; BaseType_t hp = pdFALSE; if (g_task) vTaskNotifyGiveFromISR(g_task, &hp); portYIELD_FROM_ISR(hp);
}
static void set_filter(uint8_t base, uint16_t id) { wr(base, (uint8_t)(id >> 3)); wr(base + 1, (uint8_t)((id & 7) << 5)); wr(base + 2, 0); wr(base + 3, 0); }   // SIDH, SIDL (EXIDE=0: tylko standardowe), EID8, EID0
bool init(const Pins& p, Osc osc, const Options& o) {
  spi_bus_config_t bc{}; bc.sclk_io_num = p.sck; bc.miso_io_num = p.miso; bc.mosi_io_num = p.mosi; bc.quadwp_io_num = -1; bc.quadhd_io_num = -1; bc.max_transfer_sz = 32;
  if (spi_bus_initialize(SPI2_HOST, &bc, SPI_DMA_DISABLED) != ESP_OK) return false;
  spi_device_interface_config_t dc{}; dc.clock_speed_hz = p.spi_hz; dc.mode = 0; dc.spics_io_num = p.cs; dc.queue_size = 2;
  if (spi_bus_add_device(SPI2_HOST, &dc, &dev) != ESP_OK) return false;
  uint8_t r = CMD_RESET; xfer(&r, nullptr, 1); vTaskDelay(pdMS_TO_TICKS(10));
  if ((rd(CANSTAT) & 0xE0) != 0x80) return false;                           // po resecie: tryb konfiguracji
  // 125 kbit/s (wartosci jak w popularnych bibliotekach MCP_CAN): 8 MHz: 01 F1 85, 16 MHz: 03 F0 86 (jak w starym firmware)
  if (osc == Osc::MHz8) { wr(CNF1, 0x01); wr(CNF2, 0xF1); wr(CNF3, 0x85); } else { wr(CNF1, 0x03); wr(CNF2, 0xF0); wr(CNF3, 0x86); }
  if (o.hw_filters) {                                                      // OPCJA (domyslnie wylaczona): RXM=00 + maska 0x7FF + filtry; niewykorzystane filtry powielaja ostatni ID (domyslnie 0 = ramka NMT)
    wr(RXB0CTRL, 0x04); wr(RXB1CTRL, 0x00);                                // RXM=00, BUKT=1 (RXB0 -> RXB1)
    set_filter(RXM0, 0x7FF); set_filter(RXM1, 0x7FF);
    const uint8_t fb[6] = {0x00, 0x04, 0x08, 0x10, 0x14, 0x18}; for (int i = 0; i < 6; i++) set_filter(fb[i], o.filter_id[i < 2 ? i : (i & 1)]);
  } else { wr(RXB0CTRL, 0x64); wr(RXB1CTRL, 0x60); }                       // RXM=11 (bez filtrow), BUKT=1 (RXB0 rollover do RXB1)
  bitmod(CANINTF, 0xFF, 0x00);                                             // czyste flagi przed wlaczeniem przerwan
  g_pin_int = p.irq; g_st = tekla::CanStats{}; g_int_on = false;
  if (o.use_int && p.irq >= 0) {
    gpio_config_t g{}; g.pin_bit_mask = 1ULL << p.irq; g.mode = GPIO_MODE_INPUT; g.pull_up_en = GPIO_PULLUP_ENABLE; g.intr_type = GPIO_INTR_NEGEDGE;   // !INT = wyjscie aktywnie niskie; pull-up gdy nakladka niepodlaczona
    esp_err_t e1 = gpio_config(&g); esp_err_t e2 = gpio_install_isr_service(ESP_INTR_FLAG_IRAM); if (e2 == ESP_ERR_INVALID_STATE) e2 = ESP_OK;
    if (e1 == ESP_OK && e2 == ESP_OK && gpio_isr_handler_add((gpio_num_t)p.irq, isr, nullptr) == ESP_OK) g_int_on = true;
  }
  g_st.int_en = g_int_on; wr(CANINTE, g_int_on ? 0x03 : 0x00);             // RX0IE|RX1IE; bez INT: odczyt przez odpytywanie flag
  wr(CANCTRL, 0x00); vTaskDelay(pdMS_TO_TICKS(5));                         // tryb normalny
  return (rd(CANSTAT) & 0xE0) == 0x00;
}
void abort_tx() {
  if (!(rd(TXB0CTRL) & 0x08)) return;                                      // nic nie czeka
  bitmod(CANCTRL, 0x10, 0x10);                                             // ABAT: zadanie przerwania oczekujacych ramek
  for (int i = 0; i < 8 && (rd(TXB0CTRL) & 0x08); i++) vTaskDelay(1);
  bitmod(TXB0CTRL, 0x08, 0x00); bitmod(CANCTRL, 0x10, 0x00);              // zerowanie TXREQ (gdyby jeszcze wisiala) i ABAT (musi zdjac MCU)
  g_st.tx_abort++;
}
bool send(const tekla::CanFrame& f, uint32_t timeout_ms) {
  int64_t end = esp_timer_get_time() + (int64_t)timeout_ms * 1000;
  while (rd(TXB0CTRL) & 0x08) { if (esp_timer_get_time() > end) { nerr++; abort_tx(); return false; } vTaskDelay(1); }   // TXREQ: poprzednia ramka jeszcze nie poszla
  uint8_t b[2 + 5 + 8] = {CMD_WRITE, TXB0SIDH, (uint8_t)(f.id >> 3), (uint8_t)((f.id & 7) << 5), 0, 0, f.len};
  memcpy(b + 7, f.data, f.len); xfer(b, nullptr, 7 + f.len);
  uint8_t rts = CMD_RTS0; xfer(&rts, nullptr, 1); ntx++; return true;
}
bool recv(tekla::CanFrame* f) {
  uint8_t flag = rd(CANINTF); uint8_t cmd, mask;
  if (flag & 0x01) { cmd = CMD_RDRX0; mask = 0x01; } else if (flag & 0x02) { cmd = CMD_RDRX1; mask = 0x02; } else return false;
  uint8_t tx[1 + 13] = {cmd}, rx[1 + 13] = {}; xfer(tx, rx, 14);                // odczyt bufora zeruje flage RXnIF (instrukcja READ RX BUFFER)
  f->id = (rx[1] << 3) | (rx[2] >> 5); f->len = rx[5] & 0x0F; if (f->len > 8) f->len = 8; memcpy(f->data, rx + 6, f->len);
  (void)mask; nrx++; g_st.rx_frames++; g_guard.on_frame(); return true;
}
bool wait_rx(uint32_t ticks) {
  if (!g_int_on) { vTaskDelay(ticks); return false; }                     // fallback = zachowanie sprzed INT
  g_task = xTaskGetCurrentTaskHandle();                                   // wywolywane zawsze z zadania magistrali
  if (g_guard.immediate(gpio_get_level((gpio_num_t)g_pin_int) == 0)) { ulTaskNotifyTake(pdTRUE, 0); return true; }   // linia nisko = ramka czeka (utracone zbocze)
  if (ulTaskNotifyTake(pdTRUE, ticks ? ticks : 1) > 0) return true;
  g_st.poll_timeouts++; return false;                                     // timeout bez INT: i tak odczytamy CANINTF w recv()
}
void poll_errors() {
  int64_t now = esp_timer_get_time(); if (now - g_err_us < 200000) return; g_err_us = now;
  uint8_t ef = rd(EFLG); g_st.tec = rd(TEC); g_st.rec = rd(REC);
  uint8_t clr = tekla::eflg_account(g_st, ef); if (clr) bitmod(EFLG, clr, 0x00);   // RX0OVR/RX1OVR kasuje tylko MCU
}
tekla::CanStats stats() { tekla::CanStats s = g_st; s.int_cnt = g_isr_cnt; return s; }
uint32_t tx_count() { return ntx; } uint32_t rx_count() { return nrx; } uint32_t err_count() { return nerr; }
}  // namespace mcp
