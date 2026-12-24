plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}
// Wlasna linia wersji (android_next/version); wydania testowe maja tag nowa-X.Y.Z i nie mieszaja sie z obecna aplikacja (versions/android)
val ver = file("../version").readText().trim()
val vp = ver.split(".").map { it.toInt() }
// Dane RE sa wspolne z obecna aplikacja (jedno zrodlo w repo): kopiowane przy kompilacji, nie dublowane w gicie
val sharedAssets = layout.buildDirectory.dir("shared-assets")
val copyShared = tasks.register<Sync>("copySharedAssets") {
    from("../../ui/gen") { include("app.json", "model.min.json") }
    from("../../data") { include("access_levels.json", "tabele_nastaw.json", "presety_modeli.json") }
    from("../../android/app/src/main/assets") { include("alarm_codes.json") }
    into(sharedAssets)
}
android {
    namespace = "pl.tekla.nowa"
    compileSdk = 35
    defaultConfig { applicationId = "pl.tekla.nowa"; minSdk = 26; targetSdk = 34; versionCode = vp[0] * 10000 + vp[1] * 100 + vp[2]; versionName = ver }
    val ks = System.getenv("TPC_KEYSTORE")
    if (ks != null) signingConfigs { create("rel") { storeFile = file(ks); storePassword = System.getenv("TPC_KS_PASS"); keyAlias = System.getenv("TPC_KS_ALIAS") ?: "tekla"; keyPassword = System.getenv("TPC_KS_PASS") } }
    buildTypes { release { isMinifyEnabled = true; isShrinkResources = true; proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard.pro"); if (ks != null) signingConfig = signingConfigs.getByName("rel") } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17"; freeCompilerArgs += "-opt-in=androidx.compose.foundation.layout.ExperimentalLayoutApi" }
    buildFeatures { compose = true; buildConfig = true }
    sourceSets["main"].assets.srcDir(sharedAssets)
    packaging { resources { excludes += "/META-INF/{AL2.0,LGPL2.1}" } }
    testOptions { unitTests { isIncludeAndroidResources = true; all { it.maxHeapSize = "3g"; it.systemProperty("robolectric.graphicsMode", "NATIVE"); it.systemProperty("robolectric.dependency.repo.url", "https://maven-central.storage-download.googleapis.com/maven2"); it.systemProperty("robolectric.dependency.repo.id", "mirror"); it.systemProperty("shots", System.getenv("SHOTS_DIR") ?: ""); System.getenv("MOCK_URL")?.let { u -> it.systemProperty("mock", u) } } } }
}
tasks.named("preBuild") { dependsOn(copyShared) }
dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.09.03"))
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.activity:activity-compose:1.9.2")
    implementation("androidx.biometric:biometric:1.1.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.1")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.json:json:20240303")
    testImplementation("org.robolectric:robolectric:4.13")
    testImplementation(platform("androidx.compose:compose-bom:2024.09.03"))
    testImplementation("androidx.compose.ui:ui-test-junit4")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
}
