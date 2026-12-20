# Upwell Everyday on iPhone

Apple doesn't let apps change the wallpaper on their own, so on iPhone Upwell Everyday uses the built-in **Shortcuts** app. Set it up once (about 2 minutes) and your wallpaper changes every morning.

First choose what your wallpaper shows. The wallpapers are made a few days ahead, one folder per day, so the shortcut puts today's date into the link:

- **Motivational quote:** the file is `iphone.jpg`
- **Quran ayah** (one short ayah a day, in Arabic with its English translation): the file is `quran-iphone.jpg`
- **Quran ayah with Tamil translation** (தமிழ், Jan Turst Foundation): the file is `quran-ta-iphone.jpg`

To switch later, edit the shortcut and change the file name at the end of its **Text** action.

## 1. Make the shortcut
1. Open **Shortcuts** and tap **+** (top right) to make a new shortcut.
2. Tap the name at the top and call it **Upwell Everyday**.
3. Search for the action **Format Date** and add it. Tap **Date** in it and choose **Current Date**. Tap the arrow, set **Date Format** to **Custom**, and type `yyyy-MM-dd` as the format string.
4. Search for the action **Text** and add it. Paste this into it:
   ```
   https://raw.githubusercontent.com/shameerudeenbavasa-dotcom/UPwell-everyday/daily/
   ```
   then, straight after the last `/`, tap **Formatted Date** above the keyboard, and finish with `/quran-iphone.jpg` (or `/quran-ta-iphone.jpg` for Tamil, or `/iphone.jpg` for quotes). It reads like `.../daily/Formatted Date/quran-iphone.jpg`.
5. Search for **Get Contents of URL** and add it. It uses the Text automatically.
6. Search for **Set Wallpaper Photo** (iOS 17 and later; on older iOS it's **Set Wallpaper**) and add it.
   - Tap the arrow on the action and choose **Lock Screen and Home Screen** (or just one if you prefer).
   - Turn **off** "Show Preview" so it runs without asking.
   - Turn **off** "Crop to Subject" if you see it.
7. Tap **Done**, then tap the shortcut once to test it. Allow it to access the website when asked.

Already made the shortcut with the old fixed link (`.../daily/quran-iphone.jpg`)? It still works, but on days when GitHub runs late it shows yesterday's wallpaper until the evening. Steps 3 and 4 fix that.

## 2. Run it every morning
1. In Shortcuts, go to the **Automation** tab and tap **+** (or **New Automation**).
2. Choose **Time of Day**, set **7:00 AM**, **Daily**.
3. Choose **Run Immediately** (not "Run After Confirmation") and turn off **Notify When Run** if you want it silent.
4. Tap **Next**, pick your **Upwell Everyday** shortcut, and tap **Done**.

That's it: a fresh 4K quote wallpaper appears at 7:00 every day.

## Tips
- Set Wallpaper changes the **current** wallpaper in Settings → Wallpaper. If you have several lock screens, it changes the one in use.
- If your lock-screen clock covers part of a photo, that's expected: the quote is placed below the clock area.
