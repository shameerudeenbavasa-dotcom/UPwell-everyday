package com.upwelleveryday.app

import android.app.WallpaperManager
import android.content.Context
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.Constraints
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.time.Duration
import java.time.LocalDate
import java.time.LocalDateTime
import java.util.concurrent.TimeUnit

object Wallpaper {
    private const val BASE =
        "https://raw.githubusercontent.com/shameerudeenbavasa-dotcom/UPwell-everyday/daily"
    private const val WORK = "upwell-daily"

    const val QUOTES = "quotes"
    const val QURAN = "quran"

    /** The category chosen at setup, or null if not chosen yet (then quotes are shown). */
    fun category(ctx: Context): String? =
        ctx.getSharedPreferences("upwell", Context.MODE_PRIVATE).getString("category", null)

    fun setCategory(ctx: Context, category: String) {
        ctx.getSharedPreferences("upwell", Context.MODE_PRIVATE).edit()
            .putString("category", category).remove("lastDate").apply()
    }

    /** Downloads today's wallpaper and sets it on the home and lock screens. Returns its text. */
    fun apply(ctx: Context): String {
        val stamp = System.currentTimeMillis()
        val quran = category(ctx) == QURAN
        val name = if (quran) "quran" else "today"
        // Today's folder (made days ahead), or the top-level files if that folder isn't there.
        val day = "$BASE/${LocalDate.now()}"
        val (info, image) = try {
            fetch("$day/$name.txt?t=$stamp") to fetch("$day/$name.jpg?t=$stamp")
        } catch (e: Exception) {
            fetch("$BASE/$name.txt?t=$stamp") to fetch("$BASE/$name.jpg?t=$stamp")
        }
        val lines = info.toString(Charsets.UTF_8).lines()
        val file = File(ctx.cacheDir, "today.jpg")
        file.writeBytes(image)
        file.inputStream().use {
            WallpaperManager.getInstance(ctx).setStream(
                it, null, true, WallpaperManager.FLAG_SYSTEM or WallpaperManager.FLAG_LOCK
            )
        }
        // quran.txt: date, Arabic, translation, surah and ayah; today.txt: date, quote, author
        val quote = if (quran)
            "${lines.getOrElse(1) { "" }}\n\n${lines.getOrElse(2) { "" }}\n— ${lines.getOrElse(3) { "" }}"
        else "${lines.getOrElse(1) { "" }}\n— ${lines.getOrElse(2) { "" }}"
        ctx.getSharedPreferences("upwell", Context.MODE_PRIVATE).edit()
            .putString("lastDate", LocalDate.now().toString())
            .putString("lastQuote", quote).apply()
        return quote
    }

    private fun fetch(url: String): ByteArray {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 30_000; c.readTimeout = 60_000
        c.setRequestProperty("Cache-Control", "no-cache")
        try {
            if (c.responseCode != 200) throw RuntimeException("HTTP ${c.responseCode}")
            return c.inputStream.use { it.readBytes() }
        } finally { c.disconnect() }
    }

    /** Every day at about 07:00 (Android may shift it a little to save battery). */
    fun schedule(ctx: Context) {
        val now = LocalDateTime.now()
        var next = now.toLocalDate().atTime(7, 0)
        if (!next.isAfter(now)) next = next.plusDays(1)
        val request = PeriodicWorkRequestBuilder<DailyWorker>(1, TimeUnit.DAYS)
            .setInitialDelay(Duration.between(now, next).toMinutes(), TimeUnit.MINUTES)
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
            .build()
        WorkManager.getInstance(ctx)
            .enqueueUniquePeriodicWork(WORK, ExistingPeriodicWorkPolicy.KEEP, request)
    }
}

class DailyWorker(ctx: Context, params: WorkerParameters) : Worker(ctx, params) {
    override fun doWork(): Result {
        try { Updater.check(applicationContext) } catch (e: Exception) { /* try again tomorrow */ }
        return try {
            Wallpaper.apply(applicationContext); Result.success()
        } catch (e: Exception) {
            if (runAttemptCount < 3) Result.retry() else Result.failure()
        }
    }
}
