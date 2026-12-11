package com.upwelleveryday.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.net.Uri
import android.os.Build
import android.provider.Settings
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.time.LocalDate

/**
 * Self-update from GitHub releases. Once a day it compares the latest release with the installed
 * version; if newer it downloads UpwellEveryday.apk and installs it with PackageInstaller.
 * The first update after a manual install asks the user to tap "Update"; once the app is its own
 * installer (Android 12+), later updates install silently.
 */
object Updater {
    private const val LATEST =
        "https://api.github.com/repos/shameerudeenbavasa-dotcom/UPwell-everyday/releases/latest"
    private const val APK = "UpwellEveryday.apk"
    private const val CHANNEL = "updates"
    private const val NOTE_ID = 7
    const val ACTION_RESULT = "com.upwelleveryday.app.INSTALL_RESULT"

    /** Set while MainActivity is on screen, so an install prompt can open straight away. */
    @Volatile var foreground = false

    fun check(ctx: Context, force: Boolean = false) {
        val prefs = ctx.getSharedPreferences("upwell", Context.MODE_PRIVATE)
        val today = LocalDate.now().toString()
        if (!force && prefs.getString("updateChecked", null) == today) return
        prefs.edit().putString("updateChecked", today).apply()

        val info = JSONObject(fetch(LATEST).toString(Charsets.UTF_8))
        val latest = info.getString("tag_name").removePrefix("v")
        val current = installedVersion(ctx)
        if (!isNewer(latest, current)) return
        var url: String? = null
        val assets = info.getJSONArray("assets")
        for (i in 0 until assets.length()) {
            val a = assets.getJSONObject(i)
            if (a.getString("name") == APK) url = a.getString("browser_download_url")
        }
        if (url == null) return

        if (!ctx.packageManager.canRequestPackageInstalls()) {
            // The user has to allow "Install unknown apps" for Upwell once.
            val settings = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:${ctx.packageName}"))
            notify(ctx, "Upwell Everyday $latest is ready",
                "Tap, then allow \"Install unknown apps\" so Upwell can update itself.", settings)
            return
        }
        val file = File(ctx.cacheDir, APK)
        file.writeBytes(fetch(url))
        install(ctx, file)
    }

    private fun install(ctx: Context, apk: File) {
        val installer = ctx.packageManager.packageInstaller
        val params = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL)
        params.setAppPackageName(ctx.packageName)
        if (Build.VERSION.SDK_INT >= 31) {
            params.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED)
        }
        val id = installer.createSession(params)
        installer.openSession(id).use { session ->
            session.openWrite("base.apk", 0, apk.length()).use { out ->
                apk.inputStream().use { it.copyTo(out) }
                session.fsync(out)
            }
            val result = Intent(ctx, UpdateReceiver::class.java).setAction(ACTION_RESULT)
            val flags = PendingIntent.FLAG_UPDATE_CURRENT or
                (if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0)
            session.commit(PendingIntent.getBroadcast(ctx, id, result, flags).intentSender)
        }
    }

    fun installedVersion(ctx: Context): String =
        ctx.packageManager.getPackageInfo(ctx.packageName, 0).versionName ?: "0"

    fun isNewer(latest: String, current: String): Boolean {
        fun parts(v: String) = Regex("\\d+").findAll(v).map { it.value.toInt() }.toList()
        val a = parts(latest); val b = parts(current)
        for (i in 0 until maxOf(a.size, b.size)) {
            val x = a.getOrElse(i) { 0 }; val y = b.getOrElse(i) { 0 }
            if (x != y) return x > y
        }
        return false
    }

    fun notify(ctx: Context, title: String, text: String, tap: Intent) {
        val nm = ctx.getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(CHANNEL, "App updates", NotificationManager.IMPORTANCE_DEFAULT))
        val pi = PendingIntent.getActivity(ctx, 0, tap.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val note = Notification.Builder(ctx, CHANNEL)
            .setSmallIcon(android.R.drawable.stat_sys_download_done)
            .setContentTitle(title).setContentText(text)
            .setStyle(Notification.BigTextStyle().bigText(text))
            .setContentIntent(pi).setAutoCancel(true).build()
        try { nm.notify(NOTE_ID, note) } catch (e: SecurityException) { /* notifications not allowed */ }
    }

    private fun fetch(url: String): ByteArray {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 30_000; c.readTimeout = 120_000
        c.setRequestProperty("User-Agent", "UpwellEveryday-Android")
        c.setRequestProperty("Accept", "application/vnd.github+json")
        try {
            if (c.responseCode != 200) throw RuntimeException("HTTP ${c.responseCode}")
            return c.inputStream.use { it.readBytes() }
        } finally { c.disconnect() }
    }
}

/** Receives the install result; asks the user to confirm when Android requires it. */
class UpdateReceiver : BroadcastReceiver() {
    override fun onReceive(ctx: Context, intent: Intent) {
        when (intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)) {
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                @Suppress("DEPRECATION")
                val confirm = (if (Build.VERSION.SDK_INT >= 33)
                    intent.getParcelableExtra(Intent.EXTRA_INTENT, Intent::class.java)
                else intent.getParcelableExtra(Intent.EXTRA_INTENT)) ?: return
                if (Updater.foreground) {
                    ctx.startActivity(confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                } else {
                    Updater.notify(ctx, "Upwell Everyday update ready", "Tap to install the new version.", confirm)
                }
            }
            else -> Unit
        }
    }
}
