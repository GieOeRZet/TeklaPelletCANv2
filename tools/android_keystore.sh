#!/usr/bin/env bash
# Jednorazowe utworzenie klucza podpisu APK i wpisanie go do sekretow repozytorium (uruchom u siebie, np. na Debianie).
# Wymaga: keytool (JDK) oraz `gh auth login` z prawem do sekretow repo (albo wklej wartosci recznie: Settings > Secrets and variables > Actions).
# KLUCZ (plik .jks + haslo) ZACHOWAJ W BEZPIECZNYM MIEJSCU (menedzer hasel / kopia offline): utrata = brak aktualizacji "na wierzch", konieczne odinstalowanie aplikacji. NIGDY nie wkladaj do repo.
set -euo pipefail
REPO="${1:-GieOeRZet/TeklaPelletCANv2}"
OUT="${2:-$HOME/tekla-release.jks}"
[ -e "$OUT" ] && { echo "$OUT juz istnieje - nie nadpisuje"; exit 1; }
PASS="$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 24)"
keytool -genkeypair -v -keystore "$OUT" -alias tekla -keyalg RSA -keysize 2048 -validity 10000 -storepass "$PASS" -keypass "$PASS" -dname "CN=TeklaPellet, O=TeklaPelletCANv2"
echo; echo "Plik klucza: $OUT"; echo "Haslo klucza (zapisz!): $PASS"
if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
  base64 -w0 "$OUT" | gh secret set ANDROID_KEYSTORE_B64 --repo "$REPO"
  printf '%s' "$PASS" | gh secret set ANDROID_KEYSTORE_PASS --repo "$REPO"
  echo "Sekrety ANDROID_KEYSTORE_B64 i ANDROID_KEYSTORE_PASS ustawione w $REPO."
else
  echo "Brak gh - dodaj recznie sekrety: ANDROID_KEYSTORE_PASS = haslo powyzej; ANDROID_KEYSTORE_B64 = wynik: base64 -w0 $OUT"
fi
