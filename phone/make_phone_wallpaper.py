#!/usr/bin/env python3
"""Makes today's phone wallpaper (portrait 2160x4680, 4K-wide) for Upwell Everyday.

Run daily by GitHub Actions; the result is published at
https://raw.githubusercontent.com/<owner>/<repo>/daily/today.jpg
which the Android app and the iPhone Shortcut download each morning.
"""
import datetime as dt
import random
import sys
import textwrap
import urllib.request
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mac"))
from upwell_everyday import QUOTES, font, ssl_context  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

W, H = 2160, 4680           # 19.5:9, fits modern iPhones and Android phones
TIMEZONE = "Asia/Kolkata"   # the "today" the wallpaper is made for


def photo(seed):
    url = f"https://picsum.photos/seed/{seed}/{W}/{H}.jpg"
    req = urllib.request.Request(url, headers={"User-Agent": "UpwellEveryday/1.0"})
    with urllib.request.urlopen(req, timeout=90, context=ssl_context()) as r:
        img = Image.open(BytesIO(r.read())).convert("RGB")
    return img if img.size == (W, H) else img.resize((W, H), Image.LANCZOS)


def render(img, quote, author):
    # Quote sits just below the middle: clear of the lock-screen clock and the dock.
    top, bottom = int(H * 0.40), int(H * 0.70)
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).rectangle([0, top, W, bottom], fill=160)
    band = band.filter(ImageFilter.GaussianBlur(200))
    img = Image.composite(Image.new("RGB", (W, H)), img, band)
    d = ImageDraw.Draw(img)
    qf, af = font(150), font(84, bold=True)
    lines = textwrap.wrap(f"“{quote}”", width=19)
    lh = 200
    y = (top + bottom) // 2 - (len(lines) * lh) // 2 - 50
    for line in lines:
        d.text(((W - d.textlength(line, font=qf)) / 2, y), line, font=qf, fill="white",
               stroke_width=3, stroke_fill="black")
        y += lh
    a = f"— {author}"
    d.text(((W - d.textlength(a, font=af)) / 2, y + 50), a, font=af, fill=(235, 210, 150),
           stroke_width=2, stroke_fill="black")
    return img


def main(out_dir="out"):
    today = dt.datetime.now(ZoneInfo(TIMEZONE)).date()
    if len(sys.argv) > 2:
        today = dt.date.fromisoformat(sys.argv[2])
    # Same quote cycle idea as desktop: shuffle the list once per 5-week block, one quote per day.
    block, idx = divmod(today.toordinal(), len(QUOTES))
    order = list(range(len(QUOTES)))
    random.Random(block).shuffle(order)
    quote, author = QUOTES[order[idx]]
    img = render(photo(f"upwell-phone-{today.isoformat()}"), quote, author)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    img.save(out / "today.jpg", quality=90, optimize=True)  # baseline JPEG: iOS shows progressive ones as white
    # iPhone-native size (iPhone 14/15/16 Pro Max class); smaller files set reliably via Shortcuts.
    img.resize((1290, 2796), Image.LANCZOS).save(out / "iphone.jpg", quality=92, optimize=True)
    (out / "today.txt").write_text(f"{today.isoformat()}\n{quote}\n{author}\n")
    print(today, "-", quote, "-", author)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out")
