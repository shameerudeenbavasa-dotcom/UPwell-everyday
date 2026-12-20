package com.upwelleveryday.app

import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.widget.Button
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import java.time.LocalDate

class MainActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var button: Button
    private lateinit var subtitle: TextView
    private lateinit var chooser: Button
    private lateinit var version: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Account.handle(this, intent?.data)  // back from the sign-in page
        val dp = resources.displayMetrics.density
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding((32 * dp).toInt(), (48 * dp).toInt(), (32 * dp).toInt(), (48 * dp).toInt())
            background = GradientDrawable(
                GradientDrawable.Orientation.TOP_BOTTOM,
                intArrayOf(Color.parseColor("#1B2F6B"), Color.parseColor("#6B4E8C"), Color.parseColor("#E5735A"))
            )
        }
        root.addView(ImageView(this).apply { setImageResource(R.mipmap.ic_launcher) },
            LinearLayout.LayoutParams((120 * dp).toInt(), (120 * dp).toInt()))
        root.addView(text("Upwell Everyday", 28f, true))
        subtitle = text("", 15f, false)
        root.addView(subtitle)
        status = text("", 16f, false).apply { setPadding(0, (32 * dp).toInt(), 0, (32 * dp).toInt()) }
        root.addView(status)
        button = Button(this).apply {
            text = "Set today's wallpaper now"
            setOnClickListener { applyNow() }
        }
        root.addView(button)
        chooser = Button(this).apply {
            text = "Choose quotes or Quran ayah (English or Tamil)"
            setOnClickListener { chooseCategory() }
        }
        root.addView(chooser)
        version = text("", 12f, false)
        root.addView(version)
        setContentView(root)

        Wallpaper.schedule(this)
        if (android.os.Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.POST_NOTIFICATIONS), 1)
        }
        Thread { try { Updater.check(this) } catch (e: Exception) { } }.start()
        if (!Account.isSignedIn(this)) {
            showSignIn()
            return
        }
        version.text = "Version ${Updater.installedVersion(this)} · updates itself\nSigned in as ${Account.label(this) ?: "you"}"
        showSubtitle()
        if (Wallpaper.category(this) == null) {
            chooseCategory()  // first run: ask what the daily wallpaper should show
            return
        }
        val prefs = getSharedPreferences("upwell", Context.MODE_PRIVATE)
        if (prefs.getString("lastDate", null) == LocalDate.now().toString()) {
            status.text = "${label()}\n\n${prefs.getString("lastQuote", "")}"
        } else {
            applyNow()
        }
    }

    private fun label() =
        if (Wallpaper.isQuran(this)) "Today's ayah:" else "Today's quote:"

    private fun showSubtitle() {
        subtitle.text = if (Wallpaper.isQuran(this))
            "A new 4K wallpaper with a short ayah of the Quran and its translation, every morning at 7:00." +
                "\n\nQuran text: Tanzil.net · Translation: " +
                (if (Wallpaper.category(this) == Wallpaper.QURAN_TA) "Jan Turst Foundation (Tamil)"
                 else "Saheeh International")
        else "A new 4K wallpaper with a motivational quote, every morning at 7:00."
    }

    /** Setup choice: motivational quotes, or one short Quran ayah a day with its translation
     *  in English or Tamil. */
    private fun chooseCategory() {
        val options = arrayOf(
            "Motivational quotes",
            "Quran: one short ayah a day, in Arabic with English translation (Saheeh International)",
            "Quran: one short ayah a day, in Arabic with Tamil translation (தமிழ் · Jan Turst Foundation)"
        )
        val keys = arrayOf(Wallpaper.QUOTES, Wallpaper.QURAN, Wallpaper.QURAN_TA)
        val current = keys.indexOf(Wallpaper.category(this) ?: Wallpaper.QUOTES)
        var picked = current
        AlertDialog.Builder(this)
            .setTitle("What should your daily wallpaper show?")
            .setSingleChoiceItems(options, current) { _, which -> picked = which }
            .setPositiveButton("OK") { _, _ ->
                Wallpaper.setCategory(this, keys[picked])
                showSubtitle()
                applyNow()
            }
            .setCancelable(false)
            .show()
    }

    /** Signing in is required before the first wallpaper. */
    private fun showSignIn() {
        subtitle.text = "A new 4K wallpaper with a motivational quote or a Quran ayah, every morning at 7:00."
        status.text = "Sign in once with your Google account or any email to start."
        chooser.visibility = android.view.View.GONE
        version.text = "Version ${Updater.installedVersion(this)}"
        button.text = "Sign in with Google or email"
        button.setOnClickListener { Account.start(this) }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        if (Account.handle(this, intent.data)) recreate()
    }

    override fun onResume() { super.onResume(); Updater.foreground = true }

    override fun onPause() { Updater.foreground = false; super.onPause() }

    private fun text(s: String, size: Float, bold: Boolean) = TextView(this).apply {
        text = s; textSize = size; setTextColor(Color.WHITE); gravity = Gravity.CENTER
        if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
        setPadding(0, 16, 0, 0)
    }

    private fun applyNow() {
        button.isEnabled = false
        status.text = "Downloading today's wallpaper…"
        Thread {
            val msg = try {
                Wallpaper.apply(this).let { "Wallpaper set! ${label()}\n\n$it" }
            } catch (e: Exception) {
                "Couldn't get today's wallpaper (${e.message}). Check your internet and try again."
            }
            runOnUiThread { status.text = msg; button.isEnabled = true }
        }.start()
    }
}
