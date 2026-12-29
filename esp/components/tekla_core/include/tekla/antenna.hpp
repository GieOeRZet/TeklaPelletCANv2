// Wybor anteny Wi-Fi (wbudowana / zewnetrzna U.FL): proba z samoczynnym powrotem i zapas na brak sieci.
// Czysta logika: wolana co sekunde z zewnetrznym czasem, testowana na hoscie; GPIO, NVS i Wi-Fi sa w esp/main/net.cpp.
#pragma once
#include <cstdint>
namespace tekla {
enum AntResult : uint8_t { ANT_NONE, ANT_OK, ANT_NO_LINK, ANT_WEAKER };
inline const char* ant_result_name(AntResult r) { return r == ANT_OK ? "ok" : r == ANT_NO_LINK ? "no_link" : r == ANT_WEAKER ? "weaker" : "none"; }
struct AntAction { bool set = false, save = false; };   // set = przelacz GPIO na active(); save = zapisz saved() w NVS
class AntennaCtl {
 public:
  static constexpr int kSettleS = 10, kSamples = 10, kTrialS = 45;   // proba: 10 s na ustalenie, 10 kolejnych sekund polaczenia, calosc do 45 s
  static constexpr int kWeakerDb = 5;                                 // zewnetrzna slabsza o wiecej niz 5 dB (typowo: nic nie jest podpiete) = powrot
  static constexpr int kDownS = 120, kInternalS = 60, kRetryS = 300;   // brak sieci: 120 s na zewnetrznej, 60 s na wbudowanej i od nowa; po powrocie na wbudowanej jedna ponowna proba zewnetrznej
  void begin(bool external) { saved_ = active_ = external; }
  bool saved() const { return saved_; }
  bool active() const { return active_; }
  bool trial() const { return trial_; }
  bool fallback() const { return !trial_ && saved_ && !active_; }     // zapisana zewnetrzna, a pracuje wbudowana
  AntResult result() const { return result_; }
  int before() const { return before_; }                             // dBm (0 = nieznany)
  int after() const { return after_; }
  bool request(bool external) {                                      // false = proba juz trwa
    if (trial_) return false; req_ = true; want_ = external; return true;
  }
  AntAction tick(bool up, int rssi) {
    AntAction a; if (up && rssi < 0 && !trial_) avg_ = avg_ ? (avg_ * 7 + rssi * 16) / 8 : rssi * 16;   // srednia kroczaca (x16) na biezacej antenie
    if (trial_) return trial_tick(up, rssi);
    if (req_) { req_ = false; retried_ = false; return start(want_); }
    if (!saved_) return a;                                          // wbudowana: nic nie robimy, takze przy braku sieci
    if (!up) { stable_ = 0; if (++down_ >= (active_ ? kDownS : kInternalS)) { down_ = 0; active_ = !active_; avg_ = 0; retried_ = false; a.set = true; } return a; }
    down_ = 0;
    if (!active_ && !retried_ && ++stable_ >= kRetryS) { retried_ = true; return start(true); }
    return a;
  }
 private:
  AntAction start(bool ext) {
    AntAction a; prev_ = active_; before_ = avg_ / 16; after_ = 0; stable_ = down_ = 0;
    if (ext == active_) { result_ = ANT_OK; after_ = before_; a.save = saved_ != ext; saved_ = ext; return a; }
    trial_ = true; t_ = n_ = sum_ = 0; result_ = ANT_NONE; active_ = ext; a.set = true; return a;
  }
  AntAction trial_tick(bool up, int rssi) {
    AntAction a; t_++;
    if (!up || rssi >= 0) n_ = sum_ = 0; else if (t_ > kSettleS) { n_++; sum_ += rssi; }
    if (n_ >= kSamples) {
      after_ = sum_ / n_; if (active_ && before_ && after_ < before_ - kWeakerDb) return revert(ANT_WEAKER);
      trial_ = false; result_ = ANT_OK; avg_ = after_ * 16; a.save = saved_ != active_; saved_ = active_; return a;
    }
    return t_ >= kTrialS ? revert(ANT_NO_LINK) : a;
  }
  AntAction revert(AntResult r) { AntAction a; trial_ = false; result_ = r; active_ = prev_; avg_ = before_ * 16; stable_ = down_ = 0; a.set = true; return a; }   // zapisany wybor bez zmian
  bool saved_ = false, active_ = false, trial_ = false, req_ = false, want_ = false, prev_ = false, retried_ = false;
  AntResult result_ = ANT_NONE; int before_ = 0, after_ = 0, avg_ = 0, t_ = 0, n_ = 0, sum_ = 0, down_ = 0, stable_ = 0;
};
}  // namespace tekla
