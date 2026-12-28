# Aplikacja nie uzywa refleksji ani serializacji po nazwach klas (JSON czytany recznie przez org.json), wiec wystarcza reguly domyslne i reguly z bibliotek.
# Tylko usuwanie nieuzywanego kodu i optymalizacja, BEZ zmiany nazw: zapis awarii (CrashLog) zostaje czytelny bez pliku mapping.txt.
-dontobfuscate
-keepattributes SourceFile,LineNumberTable
-dontwarn org.conscrypt.**
-dontwarn org.bouncycastle.**
-dontwarn org.openjsse.**
