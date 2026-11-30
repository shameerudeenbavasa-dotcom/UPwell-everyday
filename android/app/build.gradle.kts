plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.upwelleveryday.app"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.upwelleveryday.app"
        minSdk = 26
        targetSdk = 35
        versionCode = (System.getenv("VERSION_CODE") ?: "1").toInt()
        versionName = System.getenv("VERSION_NAME") ?: "1.0"
    }
    // Signing key comes from GitHub secrets (ANDROID_KEYSTORE_BASE64 / ANDROID_KEYSTORE_PASSWORD).
    // Without them the APK is signed with a temporary debug key.
    val ksFile = file("upwell.keystore")
    val ksPass = System.getenv("ANDROID_KEYSTORE_PASSWORD")
    signingConfigs {
        if (ksFile.exists() && !ksPass.isNullOrEmpty()) {
            create("shared") {
                storeFile = ksFile
                storePassword = ksPass
                keyAlias = "upwell"
                keyPassword = ksPass
            }
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("shared") ?: signingConfigs.getByName("debug")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    implementation("androidx.work:work-runtime:2.9.1")
}
