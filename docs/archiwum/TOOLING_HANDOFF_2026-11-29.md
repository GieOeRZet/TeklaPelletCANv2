# TOOLING HANDOFF — narzędzia i sposób pracy agenta — 2026-11-29

Ten dokument opisuje narzędzia używane przy autonomicznej pracy nad TeklaPelletCANv2. Jest uzupełnieniem docs/HANDOFF_2026-11-29_ANDROID_HOME.md.

## 1. Środowisko agenta
- GitHub: odczyt plików, wyszukiwanie, tworzenie/aktualizacja/usuwanie plików, commity, workflow/run/status/artifacts.
- container: shell, inspekcja plików, procesy, otwieranie obrazów.
- python: prywatna analiza danych/obrazów/plików.
- python_user_visible: generowanie plików i wyników przeznaczonych dla użytkownika.
- web: aktualne informacje i źródła zewnętrzne.

Repozytorium GitHub jest trwałym źródłem stanu projektu. Nie należy zakładać trwałego lokalnego checkoutu między chatami.

## 2. Najważniejsze narzędzia reverse engineering
- tools/re_scan.py — BL edges, literały, object-relative operations, PID/parameter references.
- tools/vtable_scan.py — kandydaci vtable/pointer tables.
- tools/runtime_trace_analyzer.py — CALL/RETURN/READ/WRITE/INDIRECT_CALL i korelacja runtime.
- tools/pointer_flow_scan.py — Thumb-2 pointer flow.
- tools/bl_xref.py — BL/B.W cross-reference.
- tools/disasm_thumb.py — Thumb-2 disassembly.
- tools/provider_interface_scan.py — evidence-first provider/interface inspection.
- tools/resolver_tables.py — resolver tables.
- tools/menu_matrix_scan.py — MenuTree.
- tools/iar_data_extract.py — IAR LZ77/.data.
- tools/ui_dispatch_scan.py — UI dispatch/trampolines.

## 3. Emulator i runtime
- tools/emu_startup.py — startup firmware w Unicorn/Cortex-M4.
- tools/cortexm_rtos.py — preferowany emulator systemowy: Cortex-M exceptions, SVC, SysTick, PendSV, IRQ, FreeRTOS scheduler.
- tools/stm32_dma2d.py — model DMA2D.
- tools/stm32_can.py — model CAN2 i injection.
- tools/stm32_i2c.py — model I2C.
- tools/poller_trace.py, tools/can_rx_inject.py, tools/can_boot_trace.py — CAN/runtime harnesses.

## 4. UI firmware
- tools/ui_session.py — boot, wait, tap, swipe, shot, can, set_param, checkpoint.
- tools/ui_explore.py — eksploracja ekranów.
- tools/render_screen.py — LTDC buffer -> PNG.
- tools/touch_screen.py — FT5x06/touch session.
- tools/panel_lists.py — listy parametrów paneli.
- tools/ui_model.py — widget/presenter/PID graph.
- tools/action_graph.py — widget/tap -> handler -> effects.
- tools/export_bitmaps.py — eksport bitmap.
- tools/resource_coverage.py — coverage zasobów UI.
- tools/settings_tall.py — zszywanie długich ekranów ustawień.

## 5. Android i screenshoty
- tools/android_shots.sh — instalacja APK, czyszczenie stanu, uruchamianie ekranów, screencap, crash log.
- .github/workflows/ci.yml — host-tests + idf-build + android-build + android-shots.
- android-shots korzysta z APK wyprodukowanego przez android-build.
- przed screenshotami wykonywane jest adb shell pm clear pl.tekla.pellet, dzięki czemu DEMO jest deterministyczne.
- screenshot z emulatora jest dowodem; render AI jest tylko inspiracją.

## 6. Baseline
- Ostatni zaakceptowany baseline: CI run #251.
- Screenshot artifact: 15299980253.
- Home: 1080x2400.
- Baseline commit: a6caaf37847aa59269207f756f1a01023bd3ffa5.

## 7. Preferowany autonomiczny workflow
czytaj repo -> zmień mały fragment -> commit -> CI -> pobierz PNG -> obejrzyj PNG -> porównaj z referencją -> popraw -> ponów.

Nie zatrzymywać pracy po samym commicie. Każda istotna korekta UI musi być sprawdzona na rzeczywistym emulatorze.

## 8. Dokumenty startowe Android
1. docs/HANDOFF_2026-11-29_ANDROID_HOME.md
2. docs/AGENT_CONTINUITY.md
3. docs/STATUS.md
4. docs/ANDROID_MODERN_GLASS.md
5. docs/ANDROID_MODERN_GLASS_WORKLOG.md
6. docs/ANDROID_PRODUCTIVE_GATE.md
7. android/app/src/main/java/pl/tekla/pellet/GlassHome.kt
8. tools/android_shots.sh
9. .github/workflows/ci.yml

## 9. Dokumenty startowe reverse engineering
1. analiza/NewEstyma/00_AGENT_START_HERE.md
2. analiza/NewEstyma/01_PROJECT_STATE.md
3. analiza/NewEstyma/02_WORKFLOW.md
4. analiza/NewEstyma/03_TOOLING.md
5. analiza/NewEstyma/04_FIRMWARE_MANIFEST.md
6. analiza/NewEstyma/05_PLAN_1TO1.md
7. analiza/NewEstyma/COORDINATION.md

## 10. Reguły emulatora
- RUNTIME base = 0x08010000.
- PROJECT base = 0x08000000.
- Nie stosować przesunięcia adresów po cichu.
- Raporty rozróżniają RAW / PROJECT / RUNTIME.
- Zachowywać wyniki negatywne jako OPEN/REJECTED zamiast zgadywać.

## 11. Testy narzędzi
Projekt posiada regresję m.in. dla re_scan, provider_interface_scan, menu_matrix_scan, iar_data_extract, pointer_flow_scan, ui_dispatch_scan, runtime_param_table, resolver_tables, render_screen, can_boot_trace, ui_model i action_graph.

## 12. Status
TOOLING HANDOFF COMPLETE — 2026-11-29.
Nowy agent powinien móc odtworzyć sposób pracy bez dostępu do poprzedniego chatu, korzystając z repo, dokumentacji i CI.

## 13. Android Home — obowiązkowy handoff po Run #363

Przed pracą nad Android Home agent ma przeczytać:
1. `docs/AGENT_HANDOFF_2026-11-29_RUN363.md`
2. `docs/ANDROID_HOME_CANONICAL_2026-11-29.md`
3. `docs/HANDOFF_2026-11-29_ANDROID_HOME.md`
4. `docs/AGENT_CONTINUITY.md`
5. `docs/ANDROID_MODERN_GLASS_WORKLOG.md`
6. `docs/ANDROID_MODERN_GLASS.md`

### Aktualny kod

Najważniejsze:
- `GlassHome.kt` — `GlassHome`, `GlassBoilerCard`, `GlassHomeModuleGrid`, `GlassModuleTile`, `GlassTileTemplate`, `GlassSurface`, `glassModules`, output glyphs, header logo, bottom bar.
- `App.kt` — Haze source i Home background, routing/scaffold.
- `ModernGlassTheme.kt` — palette.
- `tools/android_shots.sh` — screenshot gate.
- `.github/workflows/ci.yml` — build/emulator workflow.

### Run #363 evidence

- workflow: `46308670801`
- source commit: `707ee0b262e56469143c2701df54de1ae0d3e3ee`
- screenshot artifact: `15328862988`
- APK artifact: `15328937256`
- screenshot: `docs/zrzuty_android/home_run.png`

### Minimal continuation procedure

```
fetch current branch
read handoff + current source
make one focused change
commit
wait for CI
download android-screenshots
open real home PNG
compare to owner reference
fix if necessary
update worklog/status
```

A successful Gradle build alone is insufficient.

### Evidence classification

- CI PASS = build/tests in GitHub Actions.
- EMULATED/CONFIRMED = real Android emulator PNG inspected.
- MOCK = mock server.
- TESTED = physical hardware only when actually connected/tested.
- OPEN = not yet verified.

Do not label Run #363 as a physical phone/boiler test.