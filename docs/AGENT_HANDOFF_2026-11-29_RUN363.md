# AGENT HANDOFF — TeklaPelletCANv2 — Android Home / Modern Glass — Run #363

> **READ THIS FIRST.**
>
> This document is the operational handoff for a new coding agent (including Claude).
> It is written so the agent can continue from GitHub without relying on the previous chat.
> It records the current implementation, product decisions, verification evidence, forbidden regressions,
> exact files, build/screenshot workflow, and the next safe work loop.

## 0. Current checkpoint

- Repository: `GieOeRZet/TeklaPelletCANv2`
- Branch: `ccr-be8a1bcb-5t76j0`
- Visual/implementation checkpoint: **Run #363**
- CI workflow run ID: `46308670801`
- Commit used by Run #363: `707ee0b262e56469143c2701df54de1ae0d3e3ee`
- CI jobs:
  - host-tests: PASS
  - idf-build: PASS
  - android-build: PASS
  - android-shots: PASS
  - publish-beta: SKIPPED
- Android screenshot artifact: `android-screenshots`, artifact ID `15328862988`
- Android debug artifact: `tekla-android-debug`, artifact ID `15328937256`
- Firmware artifact: `tekla-firmware`, artifact ID `15328388879`
- Real emulator screenshot: `docs/zrzuty_android/home_run.png`
- The screenshot was produced by the CI emulator, not by an AI image renderer.
- The APK in `tekla-android-debug` was built from the same commit used for the screenshot.

**Important:** if the branch later contains a CI screenshot commit after this checkpoint, do not confuse that generated documentation/screenshot commit with the source commit above. The source checkpoint for the visual result is `707ee0b...`.

---

# 1. Product goal

TeklaPelletCANv2 is an independent client architecture for an Estyma igneoTouch boiler.

## Roles

```
Estyma boiler
    ⇅ CAN / SDO
ESP32-C6 + MCP2515
    ⇅ REST + WebSocket / Wi-Fi
Android / Home Assistant / other clients
```

Android is a client. It does **not** encode CAN frames and must not invent PID encoding.

The ESP is responsible for:
- CAN/SDO communication,
- validation,
- encoding,
- write/read-back,
- configuration,
- Wi-Fi,
- OTA,
- logs,
- device identity.

Android is responsible for:
- presentation,
- navigation,
- configuration-driven visibility,
- user interaction,
- application-level lock,
- calling the ESP API.

---

# 2. Android architecture

Technology:
- Kotlin
- Jetpack Compose
- Material 3
- native Android
- no WebView for the new UI

Important source files:

| File | Responsibility |
|---|---|
| `android/app/src/main/java/pl/tekla/pellet/App.kt` | app scaffold, routing, background, Haze source, state, navigation |
| `android/app/src/main/java/pl/tekla/pellet/GlassHome.kt` | Home composition, boiler card, module grid, tile template, glass surface, indicators |
| `android/app/src/main/java/pl/tekla/pellet/ModernGlassTheme.kt` | colors/material tokens |
| `android/app/src/main/java/pl/tekla/pellet/Theme.kt` | Compose theme integration |
| `android/app/src/main/java/pl/tekla/pellet/MainActivity.kt` | activity / edge-to-edge |
| `data/device_model.json` | product model / PIDs / modules / configuration |
| `data/menu_rows.json` | original MenuTree and visibility rules |
| `ui/gen/app.json` | generated UI model |
| `tools/android_shots.sh` | deterministic emulator screenshot gate |
| `.github/workflows/ci.yml` | build + emulator verification |

Do not create a second Home implementation. Continue in the existing components.

---

# 3. Home is dynamic — NEVER hard-code it as 2×3

The reference screenshot may show six modules, but **2×3 is only the page capacity**.

The real flow is:

```
device configuration/model
        ↓
visible modules
        ↓
GlassModule list
        ↓
chunked(6)
        ↓
HorizontalPager
        ↓
GlassHomeModuleGrid
        ↓
GlassModuleTile
        ↓
GlassTileTemplate
```

Current implementation:
- `glassModules(ui)` creates the visible module list.
- modules are chunked into pages of six.
- multiple pages use `HorizontalPager`.
- page snapping is native Compose pager behavior.
- page dots exist only when there is more than one page.
- one page = no dots and no pager UI.

**Never replace this with a fixed six-tile Home.**

---

# 4. Geometry is frozen unless the owner explicitly changes it

The user explicitly said:
- do not change geometry,
- do not change layout,
- do not change tile arrangement,
- do not move established elements while doing visual/material work.

Current Home geometry in `GlassHome.kt`:
- boiler card weight: `0.34f`
- module area weight: `0.53f`
- boiler output strip: `46.dp`
- module/page spacing: `8.dp`
- bottom navigation: `74.dp`
- Home content has a reserved bottom field so the navigation bar remains anchored.
- page dots are positioned immediately above the lowered app navigation bar.
- the app navigation bar is deliberately lowered by `40.dp` relative to the prior geometry so its distance to the phone's system navigation area follows the requested visual rhythm.

**Do not casually tune these numbers.** A visual change must first prove that it is not a geometry regression.

---

# 5. Large Kocioł tile

The large Kocioł card is a permanent Home component.

It contains:
- boiler image selected from the model,
- title,
- boiler state,
- actual temperature,
- setpoint,
- burner power,
- fuel consumption,
- dynamic physical output indicators.

The output indicators are **inside** the Kocioł card. There is no separate output panel below it.

The output list comes from:
`ui.m.screens["kociol"]?.bar`

Each output:
- is an icon/glyph,
- is dynamic,
- is not rendered if absent from the model,
- OFF = neutral, simply disabled/dim,
- ON = active accent,
- no fake LED dots,
- no extra circular LED frames,
- no blur/offset on OFF glyphs.

Current OFF implementation is intentionally plain:
`Color.White.copy(alpha = .22f)`

This was a direct owner correction after a previous version made OFF icons shifted/blurred.

---

# 6. Small module tile architecture

All small tiles use one reusable component:

`GlassTileTemplate`

A module supplies:
- id
- title
- glyph
- value PID
- setpoint PID
- optional second PID
- active state
- accent

The template supplies:
- geometry,
- material,
- border/rim,
- shadow/depth,
- icon slot,
- body slot,
- trailing navigation slot,
- active-state treatment.

**Do not create one-off visual templates for CO, CWU, Paliwo, Bufor, Solary, etc.**

This is a core product decision.

---

# 7. Module visibility and current modules

`glassModules(ui)` is configuration-driven.

Important configuration PIDs:
- `0x2105` = number of heating circuits / CO visibility
- `0x2106` = CWU availability
- `0x2107` = Bufor availability
- `0x2108` = Solary availability
- `0x350C` = Kaskada availability
- `0x3525` = Magazyn paliwa availability

For DEMO, `ui.m.demoConfig` is used as the authoritative visibility source while live values remain the value source.

Current module set can include:
- CO1..CO4
- CWU
- Paliwo
- Bufor
- Solary
- Kaskada
- Magazyn paliwa

The reference DEMO composition is not the production contract.

---

# 8. Paliwo

Fuel is a **solid-fuel hopper**, not a liquid tank.

The visual metaphor:
- continuous fill,
- starts at the bottom,
- grows upward,
- no dots.

The actual data comes from:
- `0x3601` fuel quantity
- `0x3600` capacity
- `0x3603` reserve

Do not reintroduce a dotted fuel-level indicator.

---

# 9. Modern Glass / Frosted Glass — exact intent

The tile must look like a **dark, slightly convex piece of frosted/matte glass placed above the background**.

The owner rejected:
- visible painted reflections,
- diagonal sheen,
- bright rectangular color blocks,
- colored rectangles behind icons,
- neon outlines,
- RGB/rainbow tiles,
- heavy gray opaque panels,
- per-module random colors.

The desired material:
- dark translucent body,
- background remains visible through it,
- background is frozen/softened,
- subtle material depth,
- thin material rim,
- restrained shadow,
- slight convexity,
- no obvious reflection layer.

The background exists specifically so the Frosted Glass effect can be evaluated.

---

# 10. Current background and branding

The current Home background is loaded by `App.kt` from the Android raw resource named:

`R.raw.modern_glass_background`

It is rendered once across the whole Home as an Image with:
- `ContentScale.Crop`
- full-screen fill.

No extra painted reflection is added by App.kt.

The current header uses the owner-supplied **ERGIE** wordmark implemented as `ErgieLogo()` in `GlassHome.kt`.

Current logo treatment:
- blue ER
- silver GIE
- no flame
- no glow
- no reflection
- no decorative overlay.

The user explicitly rejected the previous incorrect header treatment.

---

# 11. Current palette

Current Modern Glass palette is centralized in `ModernGlassTheme.kt`:

- background: `#09141D`
- surface: `#4737424D` (ARGB)
- surfaceStrong: `#523A4651`
- border: `#389AA6B0`
- text: `#F0F1F2`
- textSecondary: `#B0B6BB`
- textMuted: `#858D93`
- accent: `#1597C2`
- activeGreen: `#8BC34A`
- alarm: `#E85C5C`
- idleLed: `#4A535B`

The current Home accent is **blue**, matching the selected dark blue background family.

The owner explicitly moved away from the earlier orange accent in the current Home version.

Important:
- do not reintroduce orange simply because older documents mention it;
- orange was an earlier phase;
- the current checkpoint uses the blue ERGIE/background palette.

Power behavior:
- ON = green `activeGreen`
- OFF = red `alarm`
- these are intentionally softened colors, not pure `#00FF00` / `#FF0000`.

---

# 12. Active tile effect

Active small tiles must **not** become colored cards.

Current intent:
- same shared tile material for every module,
- same base color family,
- active state is communicated by a subtle light trapped under the glass,
- light is strongest near the lower/right region,
- no large colored rectangle,
- no bright border,
- no RGB effect.

The implementation is in `GlassSurface()` in `GlassHome.kt`.

The active effect currently consists of:
1. diffuse radial color wash,
2. a very thin lower under-glass streak,
3. a very restrained inner active rim.

The active color currently comes from the same blue accent family for modules.

**Do not make CO blue, CWU green, solar yellow, buffer purple, etc.** The owner explicitly rejected the "coloring book" effect. The tile is a reusable visual template.

---

# 13. Glass surface implementation

`GlassSurface()` is the material primitive.

It uses:
- `HazeState`
- `hazeSource`
- `hazeEffect`
- `HazeStyle`
- blur radius `42.dp`
- noise factor `.024f`
- a dark low-alpha Haze tint.

The body then adds a restrained vertical material gradient.

Depth comes from:
- shadow,
- translucent body,
- thin upper/left rim,
- darker lower/right inner rim,
- subtle bottom separation.

There is deliberately **no painted white reflection** and no diagonal reflection band.

### Critical historical regression

A previous implementation used a runtime `.blur()` layer inside the glass surface. In CI this produced a black render.

That implementation was removed.

**Do not reintroduce runtime blur just because it looks good in a local mock.**
If the material implementation changes:
- CI build,
- emulator screenshot,
- inspect real PNG,
- only then accept it.

---

# 14. Trailing circle / arrow

The small tile trailing circle is a navigation affordance: it means the tile can be opened for a deeper screen.

It is **not** a status LED.

Current behavior:
- circle outline is neutral,
- arrow is neutral,
- it is not individually colored by module state.

The arrow is drawn manually and must remain visually centered.

Do not turn this circle into a status indicator.

---

# 15. Header and navigation

Home header:
- system status area,
- centered ERGIE logo,
- connection indicator/text,
- alarm icon on right.

Home bottom navigation:
- fixed glass bar,
- adaptive contents,
- currently can include Pulpit, Kocioł, CO, CWU, Power, Menu,
- maximum six items.

Power:
- reads PID `0x2005`,
- when authorized, writes the inverse value through `DataSource.write()`,
- does not bypass the normal model/API path.

The phone's own navigation bar/system gesture area is not part of the app navigation bar.

---

# 16. MenuTree must survive

The original 21-position MenuTree remains the functional structure.

Modern Glass is presentation, not a replacement for the model.

Menu items:
1. Kocioł
2. Palnik
3. Ogrzewanie 1
4. Ogrzewanie 2
5. Ogrzewanie 3
6. Ogrzewanie 4
7. Ciepła woda
8. Solary
9. Bufor
10. Kaskada
11. Dodatkowy magazyn paliwa
12. Historia alarmów
13. Informacje o programie
14. Konfiguracja
15. Poziom menu (PIN)
16. Język
17. Alarm dźwiękowy
18. Test wyjść
19. Statystyki
20. Sieć
21. Internet

Visibility conditions are defined by the model/menu data, not by visual guesses.

---

# 17. App security vs boiler access

These are separate concepts.

Android application:
- optional app PIN,
- 4–12 digits,
- optional biometric,
- app-level lock.

Boiler access:
- existing model/panel access logic,
- separate from the app lock.

Do not merge these concepts.

ESP firmware is Full for authenticated clients; old global ESP PIN levels were intentionally removed.

---

# 18. API boundary

Android must not invent CAN encoding.

Normal write flow:

```
Android UI
  ↓
DataSource.write(pid,value)
  ↓
ESP API
  ↓
model validation
  ↓
known encoding
  ↓
CAN / SDO
  ↓
read-back
  ↓
confirmed state
  ↓
WebSocket / response
  ↓
Android
```

A write must not be reported as successful when the ESP read-back fails.

API source of truth:
- `docs/API_ESP.md`

Current API version:
- v2

Identity:
- `GET /api/identity`

Pairing:
- `POST /api/pair`

Live data:
- WebSocket

Discovery:
- mDNS `_teklapellet._tcp`

Device identity is stable and must not use IP as the device key.

---

# 19. CI and screenshot gate

The required UI verification loop is:

```
READ
 ↓
small implementation change
 ↓
commit
 ↓
GitHub CI
 ↓
android-build
 ↓
android-shots
 ↓
real emulator PNG
 ↓
inspect PNG
 ↓
compare against owner reference
 ↓
fix if needed
 ↓
repeat
```

Never stop at "it compiles".

### Screenshot script

`tools/android_shots.sh`:
- waits for emulator,
- clears package state,
- installs APK,
- clears state again,
- starts screens,
- waits,
- captures screenshots,
- writes `docs/zrzuty_android/*.png`,
- records AndroidRuntime crash log.

The DEMO is intentionally deterministic after `pm clear`.

### CI workflow

`.github/workflows/ci.yml` contains:
- host-tests
- idf-build
- android-build
- android-shots
- optional beta publishing on `beta`

The Android screenshot job uses:
- Android API 34
- x86_64
- Pixel 6 profile.

---

# 20. Run #363 evidence

Run #363 is the current verified visual checkpoint.

Evidence:
- CI workflow: `46308670801`
- source commit: `707ee0b262e56469143c2701df54de1ae0d3e3ee`
- screenshot artifact: `15328862988`
- APK artifact: `15328937256`
- screenshot: `docs/zrzuty_android/home_run.png`

The screenshot was actually opened/inspected after CI completed.

The resulting APK is the same build lineage as the screenshot.

---

# 21. What is accepted at Run #363

Accepted:
- requested dark blue background is present on Home,
- ERGIE logo is in the header,
- old orange Home accent is replaced by the current blue family,
- active module lighting uses the blue family,
- small tiles share one material/template,
- no colored icon rectangles,
- trailing arrows are neutral navigation affordances,
- OFF output icons are sharp and simply dimmed,
- boiler outputs remain inside the large boiler tile,
- established geometry is preserved,
- glass has physical separation/depth,
- no obvious diagonal painted reflection,
- real emulator screenshot passes CI.

---

# 22. Known limitations / OPEN

Do not pretend these are finished if they are not.

OPEN:
- final visual tuning of the "pazur" / convex glass character;
- exact strength of active under-glass light;
- further quality tuning of icons while keeping the shared template;
- test Home with different module counts and page counts;
- test one-page vs two-page geometry;
- verify all functional screens with the same material language;
- verify live ESP connection on physical hardware;
- verify Android token pairing/multiple devices/mDNS on real hardware/network.

The Home visual system is substantially established, but it is not declared final product design.

---

# 23. Forbidden regressions

Do NOT:
- revert to old orange Home styling,
- add per-module rainbow colors,
- add painted diagonal reflections,
- add colored rectangles behind icons,
- blur/offset OFF output icons,
- add LED dots to output icons,
- add a separate output panel,
- turn the trailing arrow circle into a status LED,
- make Home a fixed 2×3 implementation,
- remove MenuTree,
- move tiles around while tuning the material,
- replace Frosted Glass with opaque gray cards,
- reintroduce runtime blur without CI proof,
- claim success without a real emulator PNG,
- invent PID/CAN encodings,
- call CI/emulator success a physical boiler test.

---

# 24. Safe next task

If the owner says "continue", the agent should:

1. fetch current branch state;
2. read this document plus:
   - `docs/ANDROID_HOME_CANONICAL_2026-11-29.md`
   - `docs/HANDOFF_2026-11-29_ANDROID_HOME.md`
   - `docs/AGENT_CONTINUITY.md`
   - `docs/ANDROID_MODERN_GLASS_WORKLOG.md`
   - `docs/ANDROID_MODERN_GLASS.md`
3. inspect current `GlassHome.kt`, `ModernGlassTheme.kt`, `App.kt`;
4. make one focused visual change only;
5. run/trigger CI;
6. download the screenshot artifact;
7. inspect the real PNG;
8. compare against the owner's latest supplied reference;
9. correct regressions;
10. update the worklog and status;
11. leave the repository in a reproducible state.

If the request is a product-design change rather than a bug, do not silently invent a different design. Implement exactly the requested change.

---

# 25. Required final report format

Every autonomous stage should leave a concise report:

**WYKONANE**
- ...

**ZMIENIONE PLIKI**
- ...

**ZACHOWANE**
- ...

**WERYFIKACJA**
- CI run ...
- emulator PNG ...
- APK ...

**OTWARTE**
- ...

**NASTĘPNY KROK**
- ...

The next agent must be able to continue from GitHub without reading the previous chat.

---

# 26. Source-of-truth hierarchy

When sources conflict, use this order:

1. latest explicit owner instruction,
2. current code + current real emulator screenshot,
3. current canonical Android documentation,
4. product model / menu data,
5. older worklog history,
6. general model assumptions.

Never let an old worklog sentence override a newer owner instruction.

---

# 27. One-line continuation rule

**Do not redesign TeklaPelletCANv2 from scratch. Continue the existing implementation from Run #363, preserve geometry and data/model architecture, and iterate only one visual/functional concern at a time with real emulator evidence.**
