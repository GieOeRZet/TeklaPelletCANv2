plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
// Wersja z pliku versions/android w korzeniu repo (osobna linia wersji aplikacji; firmware i HA maja wlasne pliki w versions/)
val tpcVersion = file("../../versions/android").readText().trim()
val tpcParts = tpcVersion.substringBefore("-").split(".").map { it.toIntOrNull() ?: 0 } + listOf(0, 0, 0)
android {
    namespace = "pl.tekla.pellet"
    compileSdk = 35
    defaultConfig {
        applicationId = "pl.tekla.pellet"
        minSdk = 26
        targetSdk = 34
        versionCode = tpcParts[0] * 10000 + tpcParts[1] * 100 + tpcParts[2]
        versionName = tpcVersion
    }
    // Podpis wydania: klucz z sekretow CI (TPC_KEYSTORE/TPC_KS_PASS); ten sam klucz przy kazdym wydaniu = aktualizacja APK "na wierzch" dziala
    val ksPath = System.getenv("TPC_KEYSTORE")
    if (ksPath != null) signingConfigs { create("rel") { storeFile = file(ksPath); storePassword = System.getenv("TPC_KS_PASS"); keyAlias = System.getenv("TPC_KS_ALIAS") ?: "tekla"; keyPassword = System.getenv("TPC_KS_PASS") } }
    buildTypes { release { isMinifyEnabled = true; isShrinkResources = true; proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard.pro"); if (ksPath != null) signingConfig = signingConfigs.getByName("rel") } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures { compose = true; buildConfig = true }
    packaging { resources { excludes += "/META-INF/{AL2.0,LGPL2.1}" } }
}
dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.09.03"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    // Real backdrop blur / frosted-glass source capture for the dashboard surfaces.
    implementation("dev.chrisbanes.haze:haze:1.5.4")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.9.2")
    implementation("androidx.biometric:biometric:1.1.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.1")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
}
