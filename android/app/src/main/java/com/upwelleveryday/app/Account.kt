package com.upwelleveryday.app

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.net.Uri
import java.util.UUID

/**
 * Signing in is required. The app opens the website's sign-in page (Google or any email) in the
 * browser; when the person has signed in, the page sends them back to the app through
 * upwell://signed-in?uid=...&email=...&name=...&state=..., and the account is saved here.
 * The state value is a one-off random code, so only the sign-in this app started is accepted.
 */
object Account {
    private const val SIGNIN_URL = "https://upwelltoday.duckdns.org/signin.html"
    private const val RETURN = "upwell://signed-in"

    private fun prefs(ctx: Context) = ctx.getSharedPreferences("upwell", Context.MODE_PRIVATE)

    fun isSignedIn(ctx: Context): Boolean = prefs(ctx).getString("userId", null) != null

    fun label(ctx: Context): String? =
        prefs(ctx).getString("userEmail", null)?.ifBlank { null } ?: prefs(ctx).getString("userName", null)

    /** Opens the sign-in page in the browser. */
    fun start(activity: Activity) {
        val state = UUID.randomUUID().toString()
        prefs(activity).edit().putString("signinState", state).apply()
        val url = Uri.parse(SIGNIN_URL).buildUpon()
            .appendQueryParameter("return", RETURN)
            .appendQueryParameter("state", state)
            .appendQueryParameter("app", "android")
            .build()
        activity.startActivity(Intent(Intent.ACTION_VIEW, url))
    }

    /** Saves the account if [uri] is the sign-in page sending the person back. Returns true if so. */
    fun handle(ctx: Context, uri: Uri?): Boolean {
        if (uri == null || uri.scheme != "upwell" || uri.host != "signed-in") return false
        val expected = prefs(ctx).getString("signinState", null) ?: return false
        val uid = uri.getQueryParameter("uid")
        if (uid.isNullOrBlank() || uri.getQueryParameter("state") != expected) return false
        prefs(ctx).edit()
            .putString("userId", uid)
            .putString("userEmail", uri.getQueryParameter("email") ?: "")
            .putString("userName", uri.getQueryParameter("name") ?: "")
            .remove("signinState")
            .apply()
        return true
    }
}
