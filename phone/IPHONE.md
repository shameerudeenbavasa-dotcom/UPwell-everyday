# Upwell Everyday on iPhone

Apple doesn't let apps change the wallpaper on their own, so on iPhone Upwell Everyday uses the built-in **Shortcuts** app. Set it up once (about 2 minutes) and your wallpaper changes every morning.

First choose what your wallpaper shows. Today's wallpaper always lives at one of these links:

- **Motivational quote:**
  ```
  https://raw.githubusercontent.com/shameerudeenbavasa-dotcom/UPwell-everyday/daily/iphone.jpg
  ```
- **Quran ayah** (one short ayah a day, in Arabic with its English translation):
  ```
  https://raw.githubusercontent.com/shameerudeenbavasa-dotcom/UPwell-everyday/daily/quran-iphone.jpg
  ```

To switch later, edit the shortcut and paste the other link into its **Text** action.

## 1. Make the shortcut
1. Open **Shortcuts** and tap **+** (top right) to make a new shortcut.
2. Tap the name at the top and call it **Upwell Everyday**.
3. Search for the action **Text**, add it, and paste the link you chose above into it.
4. Search for **Get Contents of URL** and add it. It uses the Text automatically.
5. Search for **Set Wallpaper Photo** (iOS 17 and later; on older iOS it's **Set Wallpaper**) and add it.
   - Tap the arrow on the action and choose **Lock Screen and Home Screen** (or just one if you prefer).
   - Turn **off** "Show Preview" so it runs without asking.
   - Turn **off** "Crop to Subject" if you see it.
6. Tap **Done**, then tap the shortcut once to test it. Allow it to access the website when asked.

## 2. Run it every morning
1. In Shortcuts, go to the **Automation** tab and tap **+** (or **New Automation**).
2. Choose **Time of Day**, set **7:00 AM**, **Daily**.
3. Choose **Run Immediately** (not "Run After Confirmation") and turn off **Notify When Run** if you want it silent.
4. Tap **Next**, pick your **Upwell Everyday** shortcut, and tap **Done**.

That's it: a fresh 4K quote wallpaper appears at 7:00 every day.

## Tips
- Set Wallpaper changes the **current** wallpaper in Settings → Wallpaper. If you have several lock screens, it changes the one in use.
- If your lock-screen clock covers part of a photo, that's expected: the quote is placed below the clock area.
