#!/usr/bin/env python3
"""Upwell Everyday — 4K wallpapers with motivational quotes (macOS + Windows).

Every week it downloads 7 new 3840x2160 photos (from Unsplash),
overlays a motivational quote on each, and sets today's one as your desktop wallpaper.

Usage:
  python upwell_everyday.py            # set today's wallpaper (fetches a new week if needed)
  python upwell_everyday.py --refresh  # force download of a fresh 7-day batch now
"""
import datetime as dt
import io
import json
import os
import platform
import random
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import textwrap
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 3840, 2160
HOME = Path.home()
DATA = (Path(os.environ.get("APPDATA", HOME)) / "UpwellEveryday") if os.name == "nt" \
    else HOME / "Library" / "Application Support" / "UpwellEveryday"
WEEK_DIR = DATA / "week"
STATE = DATA / "state.json"

QUOTES = [
    ("The secret of getting ahead is getting started.", "Mark Twain"),
    ("It does not matter how slowly you go as long as you do not stop.", "Confucius"),
    ("Well done is better than well said.", "Benjamin Franklin"),
    ("What you do today can improve all your tomorrows.", "Ralph Marston"),
    ("Act as if what you do makes a difference. It does.", "William James"),
    ("Believe you can and you're halfway there.", "Theodore Roosevelt"),
    ("Do what you can, with what you have, where you are.", "Theodore Roosevelt"),
    ("Quality is not an act, it is a habit.", "Aristotle"),
    ("The journey of a thousand miles begins with one step.", "Lao Tzu"),
    ("Energy and persistence conquer all things.", "Benjamin Franklin"),
    ("Nothing will work unless you do.", "Maya Angelou"),
    ("Great things are done by a series of small things brought together.", "Vincent van Gogh"),
    ("Start where you are. Use what you have. Do what you can.", "Arthur Ashe"),
    ("Our greatest glory is not in never falling, but in rising every time we fall.", "Confucius"),
    ("You miss 100% of the shots you don't take.", "Wayne Gretzky"),
    ("The best way to predict the future is to create it.", "Peter Drucker"),
    ("Dream big and dare to fail.", "Norman Vaughan"),
    ("Small deeds done are better than great deeds planned.", "Peter Marshall"),
    ("If you're going through hell, keep going.", "Winston Churchill"),
    ("Success is the sum of small efforts, repeated day in and day out.", "Robert Collier"),
    ("Do one thing every day that scares you.", "Eleanor Roosevelt"),
    ("Happiness is not by chance, but by choice.", "Jim Rohn"),
    ("Discipline is the bridge between goals and accomplishment.", "Jim Rohn"),
    ("It always seems impossible until it's done.", "Nelson Mandela"),
    ("Keep your face always toward the sunshine.", "Walt Whitman"),
    ("Everything you've ever wanted is on the other side of fear.", "George Addair"),
    ("Hardships often prepare ordinary people for an extraordinary destiny.", "C.S. Lewis"),
    ("You are never too old to set another goal or to dream a new dream.", "C.S. Lewis"),
    ("Courage is grace under pressure.", "Ernest Hemingway"),
    ("With the new day comes new strength and new thoughts.", "Eleanor Roosevelt"),
    ("Perseverance is not a long race; it is many short races one after the other.", "Walter Elliot"),
    ("Opportunities don't happen. You create them.", "Chris Grosser"),
    ("Turn your wounds into wisdom.", "Oprah Winfrey"),
    ("The harder I work, the luckier I get.", "Samuel Goldwyn"),
    ("Don't watch the clock; do what it does. Keep going.", "Sam Levenson"),
]


def load_state():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {}


def font(size, bold=False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
        "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "C:/Windows/Fonts/georgiab.ttf" if bold else "C:/Windows/Fonts/georgiai.ttf",
        "C:/Windows/Fonts/georgia.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "C:/Windows/Fonts/segoeui.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default(size)


def ssl_context():
    try:
        import certifi  # bundled CA certificates (needed inside the packaged app)
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


UNSPLASH_QUERY = "nature,landscape,mountains,ocean,sky"
UA = {"User-Agent": "UpwellEveryday/1.0"}


def unsplash_key() -> str:
    """Access key from $UNSPLASH_ACCESS_KEY, then <data dir>/unsplash_key.txt, then the build."""
    key = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()
    if not key:
        try:
            key = (DATA / "unsplash_key.txt").read_text().strip()
        except OSError:
            pass
    if not key:
        try:
            from _unsplash_key import KEY  # written by the release build from a repo secret
            key = KEY.strip()
        except ImportError:
            pass
    return key


def fetch(url: str, headers=None, timeout=60) -> bytes:
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout, context=ssl_context()) as r:
        return r.read()


def unsplash_photo(w: int, h: int, key: str, timeout=60):
    """A random Unsplash photo cropped to exactly w x h. Returns (jpeg bytes, credit text)."""
    auth = {"Authorization": f"Client-ID {key}", "Accept-Version": "v1"}
    orientation = "portrait" if h > w else "landscape"
    q = urllib.parse.urlencode({"orientation": orientation, "query": UNSPLASH_QUERY,
                                "content_filter": "high"})
    info = json.loads(fetch(f"https://api.unsplash.com/photos/random?{q}", auth, timeout))
    raw = info["urls"]["raw"]
    sep = "&" if "?" in raw else "?"
    data = fetch(f"{raw}{sep}w={w}&h={h}&fit=crop&crop=entropy&fm=jpg&q=90", timeout=timeout)
    try:  # Unsplash API guidelines: report each download
        fetch(info["links"]["download_location"], auth, timeout)
    except Exception:
        pass
    return data, f"Photo by {info['user']['name']} on Unsplash"


def photo_bytes(seed: str, w: int, h: int, timeout=60):
    """Unsplash when an access key is set; Picsum otherwise, or if Unsplash fails."""
    key = unsplash_key()
    if key:
        try:
            return unsplash_photo(w, h, key, timeout)
        except Exception as e:
            print("Unsplash failed, using Picsum instead:", repr(e))
    else:
        print("No Unsplash access key set, using Picsum.")
    return fetch(f"https://picsum.photos/seed/{seed}/{w}/{h}.jpg", timeout=timeout), ""


def download_photo(seed: str):
    data, credit = photo_bytes(seed, W, H)
    img = Image.open(io.BytesIO(data)).convert("RGB")
    if img.size != (W, H):
        img = img.resize((W, H), Image.LANCZOS)
    return img, credit


def draw_credit(img: Image.Image, credit: str, size: int, margin: int):
    if not credit:
        return
    draw = ImageDraw.Draw(img)
    f = font(size)
    tw = draw.textlength(credit, font=f)
    draw.text((img.width - tw - margin, img.height - size - margin), credit, font=f,
              fill=(230, 230, 230), stroke_width=1, stroke_fill=(0, 0, 0))


def render(img: Image.Image, quote: str, author: str) -> Image.Image:
    # Darken a soft band in the centre so text is readable on any photo.
    overlay = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(overlay)
    d.rectangle([0, int(H * 0.30), W, int(H * 0.72)], fill=150)
    overlay = overlay.filter(ImageFilter.GaussianBlur(220))
    img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, overlay)

    draw = ImageDraw.Draw(img)
    qf, af = font(132), font(72, bold=True)
    lines = textwrap.wrap(f"\u201c{quote}\u201d", width=34)
    line_h = 175
    y = H // 2 - (len(lines) * line_h) // 2 - 60
    for line in lines:
        tw = draw.textlength(line, font=qf)
        draw.text(((W - tw) / 2, y), line, font=qf, fill=(255, 255, 255),
                  stroke_width=3, stroke_fill=(0, 0, 0))
        y += line_h
    a = f"\u2014 {author}"
    aw = draw.textlength(a, font=af)
    draw.text(((W - aw) / 2, y + 50), a, font=af, fill=(235, 210, 150),
              stroke_width=2, stroke_fill=(0, 0, 0))
    return img


def build_week(start: dt.date):
    # Build in a separate folder, so a failed download leaves the current week untouched.
    new_dir = DATA / "week.new"
    shutil.rmtree(new_dir, ignore_errors=True)
    new_dir.mkdir(parents=True)
    state = load_state()
    used = set(state.get("used_quotes", []))
    pool = [q for q in QUOTES if q[0] not in used]
    if len(pool) < 7:  # all used: start a new cycle
        used, pool = set(), QUOTES[:]
    picks = random.sample(pool, 7)
    for i, (q, a) in enumerate(picks):
        day = start + dt.timedelta(days=i)
        seed = f"{day.isoformat()}-{random.randint(0, 10**9)}"
        print(f"Downloading 4K photo for {day} ...")
        photo, credit = download_photo(seed)
        img = render(photo, q, a)
        draw_credit(img, credit, 40, 60)
        img.save(new_dir / f"{day.isoformat()}.jpg", quality=93)
    WEEK_DIR.mkdir(parents=True, exist_ok=True)
    for old in WEEK_DIR.glob("*.jpg"):
        old.unlink()
    for new in new_dir.glob("*.jpg"):
        new.replace(WEEK_DIR / new.name)
    shutil.rmtree(new_dir, ignore_errors=True)
    state["week_start"] = start.isoformat()
    state["used_quotes"] = sorted(used | {q for q, _ in picks})
    STATE.write_text(json.dumps(state, indent=2))


def saved_wallpaper(today: dt.date):
    """Used when a new week can't be downloaded: today's saved wallpaper, else one from the last
    week (a different one each day), or None if nothing is saved."""
    target = WEEK_DIR / f"{today.isoformat()}.jpg"
    if target.exists():
        return target
    saved = sorted(WEEK_DIR.glob("20*.jpg"))
    return saved[today.toordinal() % len(saved)] if saved else None


def set_wallpaper(path: Path):
    path = str(path.resolve())
    if platform.system() == "Darwin":
        script = f'tell application "System Events" to tell every desktop to set picture to POSIX file "{path}"'
        subprocess.run(["osascript", "-e", script], check=False)
    elif platform.system() == "Windows":
        import ctypes
        ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 3)  # SPI_SETDESKWALLPAPER
    else:
        print("Unsupported OS; wallpaper saved at", path)


REPO = "shameerudeenbavasa-dotcom/UPwell-everyday"


def app_version() -> str:
    try:
        from _version import VERSION  # written by the release build from the git tag
        return VERSION
    except ImportError:
        return "0.0.0"


def version_tuple(v: str):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def update_asset_name():
    if platform.system() == "Darwin":
        return "UpwellEveryday-AppleSilicon.dmg" if platform.machine() == "arm64" \
            else "UpwellEveryday-Intel.dmg"
    if platform.system() == "Windows":
        return "UpwellEveryday-Setup.exe"
    return None


def install_update_mac(url: str):
    exe = Path(sys.executable).resolve()
    app = next(p for p in exe.parents if p.suffix == ".app")
    tmp = Path(tempfile.mkdtemp(prefix="upwell-update-"))
    try:
        dmg, mnt = tmp / "update.dmg", tmp / "mnt"
        dmg.write_bytes(fetch(url, timeout=600))
        subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", str(mnt), str(dmg)],
                       check=True, capture_output=True)
        new = app.with_name(app.stem + ".new.app")
        shutil.rmtree(new, ignore_errors=True)
        try:
            subprocess.run(["ditto", str(mnt / "Upwell Everyday.app"), str(new)], check=True)
        finally:
            subprocess.run(["hdiutil", "detach", "-force", str(mnt)], capture_output=True)
        old = app.with_name(app.stem + ".old.app")
        shutil.rmtree(old, ignore_errors=True)
        app.rename(old)
        new.rename(app)
        shutil.rmtree(old, ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def install_update_windows(url: str):
    setup = Path(tempfile.mkdtemp(prefix="upwell-update-")) / "UpwellEveryday-Setup.exe"
    setup.write_bytes(fetch(url, timeout=600))
    # Per-user installer, so no admin prompt. It runs after this process exits and replaces the exe.
    subprocess.Popen([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"],
                     creationflags=0x00000008 | 0x00000200, close_fds=True)  # DETACHED_PROCESS | NEW_GROUP


def check_for_update(force=False):
    """Installed app only: once a day, install a newer GitHub release. Takes effect on the next run."""
    current = app_version()
    if not force and (not getattr(sys, "frozen", False) or current == "0.0.0"):
        return
    state = load_state()
    today = dt.date.today().isoformat()
    if not force and state.get("update_checked") == today:
        return
    DATA.mkdir(parents=True, exist_ok=True)
    state["update_checked"] = today
    STATE.write_text(json.dumps(state, indent=2))
    info = json.loads(fetch(f"https://api.github.com/repos/{REPO}/releases/latest",
                            {"Accept": "application/vnd.github+json"}, 30))
    latest = info["tag_name"].lstrip("v")
    if version_tuple(latest) <= version_tuple(current):
        print(f"Up to date ({current}).")
        return
    assets = {a["name"]: a["browser_download_url"] for a in info.get("assets", [])}
    url = assets.get(update_asset_name() or "")
    if not url:
        print(f"Version {latest} is out, but has no installer for this computer.")
        return
    print(f"Updating {current} -> {latest} ...")
    if platform.system() == "Darwin":
        install_update_mac(url)
    else:
        install_update_windows(url)
    print(f"Updated to {latest}.")


AGENT_LABEL = "com.upwelleveryday.wallpaper"


def install_agent():
    """When running as Upwell Everyday.app, schedule itself daily at 07:00 and at login."""
    if not getattr(sys, "frozen", False) or platform.system() != "Darwin":
        return
    exe = sys.executable
    plist = HOME / "Library" / "LaunchAgents" / f"{AGENT_LABEL}.plist"
    body = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{AGENT_LABEL}</string>
  <key>ProgramArguments</key><array><string>{exe}</string><string>--scheduled</string></array>
  <key>RunAtLoad</key><true/>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>7</integer><key>Minute</key><integer>0</integer></dict>
</dict></plist>
"""
    if plist.exists() and plist.read_text() == body:
        return
    plist.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["launchctl", "unload", str(plist)], capture_output=True)
    plist.write_text(body)
    # Load without RunAtLoad firing a second copy right now is fine: the run is quick and idempotent.
    subprocess.run(["launchctl", "load", str(plist)], capture_output=True)


def uninstall_agent():
    plist = HOME / "Library" / "LaunchAgents" / f"{AGENT_LABEL}.plist"
    subprocess.run(["launchctl", "unload", str(plist)], capture_output=True)
    plist.unlink(missing_ok=True)


def notify(msg):
    if platform.system() == "Darwin" and "--scheduled" not in sys.argv:
        subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "Upwell Everyday"'],
                       capture_output=True)


DAILY = "https://raw.githubusercontent.com/shameerudeenbavasa-dotcom/UPwell-everyday/daily"
CATEGORIES = ("quotes", "quran", "quran-ta")  # quran-ta: Quran ayah with Tamil translation
QUESTION = ("What should your daily wallpaper show?\n\n"
            "Quran ayah: one short verse of the Quran each day, in Arabic with its translation "
            "in English (Saheeh International) or Tamil (Jan Turst Foundation), from Tanzil.net.\n\n"
            "Motivational quote: a quote from a well-known person.")
LANGUAGE_QUESTION = ("Which translation should the Quran ayah show under the Arabic?\n\n"
                     "English: Saheeh International\n"
                     "Tamil (\u0ba4\u0bae\u0bbf\u0bb4\u0bcd): Jan Turst Foundation")


def ask_category(current: str):
    """Asks which category to show. Returns "quotes", "quran" (English translation),
    "quran-ta" (Tamil translation), or None if not answered."""
    if platform.system() == "Darwin":
        q = QUESTION.replace('"', '\\"')
        labels = {"quotes": "Motivational quote", "quran": "Quran ayah: English",
                  "quran-ta": "Quran ayah: Tamil"}
        buttons = ", ".join(f'"{label}"' for label in labels.values())
        default = labels.get(current, labels["quotes"])
        script = (f'display dialog "{q}" with title "Upwell Everyday" '
                  f'buttons {{{buttons}}} default button "{default}" giving up after 600')
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        if "gave up:true" in r.stdout or "button returned:" not in r.stdout:
            return None
        for key, label in labels.items():
            if f"button returned:{label}" in r.stdout:
                return key
        return None
    if platform.system() == "Windows":
        import ctypes

        def ask(text, default_no):
            flags = 0x04 | 0x20 | 0x40000 | 0x10000  # YESNO | ICONQUESTION | TOPMOST | SETFOREGROUND
            if default_no:
                flags |= 0x100  # DEFBUTTON2: "No" is the default
            try:  # closes itself after 10 minutes, so a scheduled run is never stuck waiting
                return ctypes.windll.user32.MessageBoxTimeoutW(0, text, "Upwell Everyday", flags, 0, 600_000)
            except AttributeError:
                return ctypes.windll.user32.MessageBoxW(0, text, "Upwell Everyday", flags)

        text = QUESTION.replace("Quran ayah:", "Yes = Quran ayah:").replace(
            "Motivational quote:", "No = Motivational quote:")
        r = ask(text, current == "quotes")
        if r == 7:
            return "quotes"
        if r != 6:
            return None
        text = LANGUAGE_QUESTION.replace("English:", "Yes = English:").replace("Tamil (", "No = Tamil (")
        r = ask(text, current == "quran-ta")
        return {6: "quran", 7: "quran-ta"}.get(r)
    return None


def get_category(ask_now: bool) -> str:
    """The chosen category: asked on first run, with --choose, or set with --category quran|quotes."""
    DATA.mkdir(parents=True, exist_ok=True)
    state = load_state()
    current = state.get("category")
    if "--category" in sys.argv:
        i = sys.argv.index("--category")
        wanted = sys.argv[i + 1] if i + 1 < len(sys.argv) else ""
        if wanted in CATEGORIES:
            current = wanted
    elif current is None or ask_now or "--choose" in sys.argv:
        answer = ask_category(current or "quotes")
        if answer:
            current = answer
        elif current is None:
            current = "quotes"  # not answered: keep quotes, and don't ask again on every run
    if current != state.get("category"):
        state["category"] = current
        STATE.write_text(json.dumps(state, indent=2))
    return current


def quran_wallpaper(category="quran"):
    """Today's Quran ayah wallpaper, made days ahead by GitHub Actions. Keeps the last one offline.
    "quran-ta" is the Tamil translation; if it isn't published yet, the English one is used."""
    path = DATA / "quran.jpg"
    stamp = int(dt.datetime.now().timestamp())
    today = dt.date.today().isoformat()
    names = ["quran-ta-desktop", "quran-desktop"] if category == "quran-ta" else ["quran-desktop"]
    # Today's folder (made days ahead), or the top-level file if that folder isn't there.
    urls = [u for n in names for u in (f"{DAILY}/{today}/{n}.jpg?t={stamp}", f"{DAILY}/{n}.jpg?t={stamp}")]
    for url in urls:
        try:
            data = fetch(url, {"Cache-Control": "no-cache"})
            Image.open(io.BytesIO(data)).verify()
            path.write_bytes(data)
            break
        except Exception as e:
            print("Couldn't download today's Quran wallpaper:", repr(e))
    return path if path.exists() else None


SIGNIN_URL = "https://upwelltoday.duckdns.org/signin.html"


def signed_in_user():
    """The account saved after signing in, or None."""
    return load_state().get("user")


def sign_in(timeout=600):
    """Signing in is required. Opens the website's sign-in page (Google or any email) in the browser
    and waits, up to 10 minutes, for it to send the account back to a one-off address on this
    computer (http://127.0.0.1:<port>/done). Saves and returns the account, or None."""
    import http.server
    import secrets
    import time
    import webbrowser

    state_token = secrets.token_urlsafe(16)
    result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(url.query)
            if url.path == "/done" and q.get("uid") and q.get("state", [""])[0] == state_token:
                result.update(uid=q["uid"][0], email=q.get("email", [""])[0], name=q.get("name", [""])[0])
                code, body = 200, ("<!DOCTYPE html><meta charset=utf-8><title>Upwell Everyday</title>"
                                   "<body style='font-family:system-ui;text-align:center;padding:60px'>"
                                   "<h2>You're signed in to Upwell Everyday</h2>"
                                   "<p>You can close this tab. Your wallpaper is on its way.</p>")
            else:
                code, body = 404, "Not found"
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    server.timeout = 5
    url = SIGNIN_URL + "?" + urllib.parse.urlencode({
        "return": f"http://127.0.0.1:{server.server_port}/done", "state": state_token,
        "app": platform.system().lower()})
    print("Opening the sign-in page:", SIGNIN_URL)
    webbrowser.open(url)
    deadline = time.time() + timeout
    try:
        while not result and time.time() < deadline:
            server.handle_request()
    finally:
        server.server_close()
    if not result:
        return None
    DATA.mkdir(parents=True, exist_ok=True)
    state = load_state()
    state["user"] = {**result, "signed_in": dt.datetime.now().isoformat(timespec="seconds")}
    STATE.write_text(json.dumps(state, indent=2))
    print("Signed in as", result.get("email") or result.get("name"))
    return state["user"]


def sign_out():
    state = load_state()
    state.pop("user", None)
    STATE.write_text(json.dumps(state, indent=2))
    print("Signed out.")


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    if getattr(sys, "frozen", False):
        log = open(DATA / "log.txt", "a", buffering=1)
        sys.stdout = sys.stderr = log
        print(f"--- {dt.datetime.now():%Y-%m-%d %H:%M} {sys.argv[1:]}")
    if "--uninstall" in sys.argv:
        uninstall_agent()
        return
    install_agent()
    if "--sign-out" in sys.argv:
        sign_out()
        return
    try:
        update_wallpaper()
    finally:  # even if the wallpaper failed, so a broken release can still be replaced by a fixed one
        try:
            check_for_update()
        except Exception as e:
            print("Update check failed:", repr(e))


def update_wallpaper():
    if not signed_in_user():
        notify("Sign in to Upwell Everyday to get your daily wallpaper.")
        if not sign_in():
            print("Not signed in, so the wallpaper wasn't changed. It will ask again next time.")
            notify("Sign in to Upwell Everyday to get your daily wallpaper.")
            return
    category = get_category(ask_now=getattr(sys, "frozen", False) and "--scheduled" not in sys.argv)
    target = quran_wallpaper(category) if category in ("quran", "quran-ta") else None
    if target is None:  # quotes, or no Quran wallpaper downloaded yet
        today = dt.date.today()
        state = load_state()
        start = dt.date.fromisoformat(state["week_start"]) if "week_start" in state else None
        target = WEEK_DIR / f"{today.isoformat()}.jpg"
        if "--refresh" in sys.argv or start is None or (today - start).days >= 7 or not target.exists():
            try:
                build_week(today)
            except Exception as e:
                target = saved_wallpaper(today)
                if target is None:
                    raise
                print("Couldn't download new wallpapers, using a saved one:", repr(e))
    # Copy to a new filename every run: macOS ignores a picture path it has already shown.
    out = DATA / f"current-{dt.datetime.now():%Y-%m-%d-%H%M%S}.jpg"
    for old in DATA.glob("current-*.jpg"):
        if old != out:
            old.unlink()
    out.write_bytes(target.read_bytes())
    set_wallpaper(out)
    print("Wallpaper set:", out)
    notify("Today's wallpaper is set. A new one arrives every morning.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("Error:", repr(e))
        notify("Couldn't update the wallpaper. Details are in the log file.")
        raise
