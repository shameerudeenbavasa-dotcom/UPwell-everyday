<p align="center"><img src="icons/icon.png" width="160" alt="Upwell Everyday icon"></p>

# Upwell Everyday

A new 4K (3840×2160) wallpaper on your desktop and phone every day, for macOS, Windows, Android and iPhone.
When you set it up, choose what it shows:

- **Motivational quotes**, or
- **Quran: one ayah a day.** A short, simple ayah in Arabic with its English translation and the surah and ayah number, so you read one ayah every day. The Arabic is the [Tanzil](https://tanzil.net) Uthmani text. Choose the translation: English (Saheeh International) or Tamil (Jan Turst Foundation); see [quran/README.md](quran/README.md).

You can change it later: on Android tap **Choose quotes or Quran ayah** in the app, on Windows use the Start menu item **Choose quotes or Quran ayah**, on a Mac open the app from Applications, and on iPhone change the link in the shortcut.

- Every 7 days it downloads a fresh set of 7 photos from [Unsplash](https://unsplash.com) and adds a quote to each, with a small photographer credit in the corner.
- It changes the wallpaper every morning at 07:00 and each time you log in.
- It cycles through 35 built-in quotes without repeating until all have been used. The Quran category cycles through 72 hand-picked ayat the same way, one a day.
- From version 1.3.0, the Mac and Windows apps update themselves: once a day they check the latest GitHub release and install it in the background (it takes effect on the next run).
- From version 1.4.0, the Android app updates itself too. Allow "Install unknown apps" for Upwell when asked; the first update needs one tap on **Update**, later ones install silently on Android 12 and newer.

## Signing in

From version 1.7.0 the apps ask people to sign in once, with Google or any email address, before the
first wallpaper, so you know who uses Upwell Everyday. See [SIGN-IN.md](SIGN-IN.md) for how it works
and how to set up Firebase.

## Download

Get the latest installers from the [Releases page](https://github.com/shameerudeenbavasa-dotcom/UPwell-everyday/releases/latest):

- **Windows:** `UpwellEveryday-Setup.exe`. Double-click it; no Python needed. If SmartScreen appears, click **More info → Run anyway**.
- **macOS:** `UpwellEveryday-AppleSilicon.dmg` (M1/M2/M3/M4 Macs) or `UpwellEveryday-Intel.dmg` (older Intel Macs). Not sure which? Apple menu → **About This Mac**: "Chip: Apple…" means Apple Silicon, "Processor: Intel…" means Intel.
  1. Open the DMG and drag **Upwell Everyday** into **Applications**.
  2. The first time, right-click the app in Applications and choose **Open**, then **Open** again (it isn't signed by an Apple-registered developer).
  3. Allow it to control **System Events** when asked. Today's wallpaper appears, and it updates every morning by itself.
  4. To remove it, drag the app to the Trash (it stops running once the app is gone).

- **Android:** `UpwellEveryday.apk`. Open it on your phone and allow "Install unknown apps" for your browser or Files app when asked. Open **Upwell Everyday** once; it sets today's wallpaper and then changes it every morning by itself.
- **iPhone:** no app needed. Follow the 2-minute Shortcuts setup in [phone/IPHONE.md](phone/IPHONE.md).

Phone wallpapers (2160×4680) are made by GitHub Actions three days ahead, in one folder per day
(India date), on the `daily` branch: for example
`https://raw.githubusercontent.com/shameerudeenbavasa-dotcom/UPwell-everyday/daily/2026-12-15/today.jpg`
(quotes) and `.../daily/2026-12-15/quran.jpg` (Quran ayah). The apps and the iPhone shortcut pick
today's folder themselves, so the wallpaper changes at midnight even when GitHub runs the job late.
Today's files are also copied to the top level (`.../daily/today.jpg` and so on) for older app
versions. The Mac and Windows apps download the Quran wallpaper as `quran-desktop.jpg`, because
the Arabic text needs fonts that are set up there.

### Unsplash access key
Photos come from the [Unsplash API](https://unsplash.com/developers), which needs an access key
(create an app at unsplash.com/oauth/applications and copy its **Access Key**).

- **Releases and phone wallpapers:** add it as the repository secret `UNSPLASH_ACCESS_KEY`. The build bakes it into the installers, and the daily phone workflow uses it.
- **Running from source:** set the `UNSPLASH_ACCESS_KEY` environment variable, or put the key in `unsplash_key.txt` in the data folder (`~/Library/Application Support/UpwellEveryday` on macOS, `%APPDATA%\UpwellEveryday` on Windows).

Without a key, or if Unsplash is unreachable or over its rate limit, it falls back to [Picsum](https://picsum.photos).

## Install from source

### macOS
Needs Python 3 (included with macOS Command Line Tools).
```bash
cd mac
./install_mac.sh
```
On first run, allow the prompt to control **System Events**; that is how the wallpaper is set.

### Windows
Needs Python 3 from [python.org](https://www.python.org/downloads/) (tick "Add to PATH").
Open the `windows` folder and double-click `install_windows.bat`.

## Use
- Get a new set of 7 wallpapers now: run `upwell_everyday.py --refresh` with the installed Python.
- Choose quotes or Quran ayah again: run `upwell_everyday.py --choose`, or set it directly with `--category quran` (English translation), `--category quran-ta` (Tamil translation) or `--category quotes`.
- Files live in `~/Library/Application Support/UpwellEveryday` (macOS) or `%APPDATA%\UpwellEveryday` (Windows).

## Uninstall
Run `mac/uninstall_mac.sh` or `windows/uninstall_windows.bat`.

## Website
The product website is in [`website/site`](website/site), a static page with the features, sample wallpapers and download buttons that always point to the latest release. [`website/HOSTING.md`](website/HOSTING.md) has the steps to host it with Nginx and a DuckDNS address.
