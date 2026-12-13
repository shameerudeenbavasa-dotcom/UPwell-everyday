#!/usr/bin/env python3
"""Makes today's Quran wallpapers for Upwell Everyday: one short ayah a day.

Each wallpaper shows the ayah in Arabic (Tanzil Uthmani text), its English translation
(Saheeh International) and the surah and ayah number, over a nature photo.

Run daily by GitHub Actions on Ubuntu, which has the Amiri Quran font (fonts-hosny-amiri)
and Arabic text shaping (libraqm). Writes into the output folder:
  quran.jpg          2160x4680 phone (Android app)
  quran-iphone.jpg   1290x2796 (iPhone Shortcut)
  quran-desktop.jpg  3840x2160 (Mac and Windows apps)
  quran.txt          date, Arabic, translation, reference, credit (one per line)

Usage: python quran/make_quran_wallpaper.py OUT_DIR [YYYY-MM-DD]
"""
import datetime as dt
import glob
import json
import random
import re
import sys
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mac"))
from upwell_everyday import photo_bytes  # noqa: E402

TIMEZONE = "Asia/Kolkata"
SOURCE_CREDIT = "Quran text: Tanzil.net · Translation: Saheeh International"
FONT_DIRS = [ROOT / "quran" / "fonts", Path("/usr/share/fonts")]
ARABIC_LETTER = re.compile(r"[ء-يٮ-ۓەۺ-ۿ]")


def find_font(name: str) -> str:
    for d in FONT_DIRS:
        hits = glob.glob(str(d / "**" / name), recursive=True)
        if hits:
            return hits[0]
    raise FileNotFoundError(f"{name} not found; on Ubuntu run: sudo apt-get install fonts-hosny-amiri")


def load_verses():
    return json.loads((ROOT / "quran" / "verses.json").read_text())["verses"]


def verse_for(day: dt.date, verses):
    """One ayah per day; the whole list is shuffled once per cycle, so none repeats within it."""
    block, idx = divmod(day.toordinal(), len(verses))
    order = list(range(len(verses)))
    random.Random(f"quran-{block}").shuffle(order)
    return verses[order[idx]]


def arabic_words(text: str):
    """Words of the ayah, with pause marks (which stand alone in the text) kept on the word before."""
    words = []
    for tok in text.split():
        if words and not ARABIC_LETTER.search(tok):
            words[-1] += " " + tok
        else:
            words.append(tok)
    return words


def wrap(d, words, f, width, rtl):
    kw = {"direction": "rtl", "language": "ar"} if rtl else {}
    lines, cur = [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and d.textlength(trial, font=f, **kw) > width:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def balance(d, words, f, width, rtl):
    """Wrap, then narrow the width while the line count stays the same, so lines look even."""
    lines = wrap(d, words, f, width, rtl)
    w = width
    while w > width * 0.55:
        trial = wrap(d, words, f, w * 0.95, rtl)
        if len(trial) != len(lines):
            break
        lines, w = trial, w * 0.95
    return lines


def layout(d, v, spec, scale):
    ar_f = ImageFont.truetype(find_font("AmiriQuran.ttf"), int(spec["ar"] * scale))
    tr_f = ImageFont.truetype(find_font("Amiri-Regular.ttf"), int(spec["tr"] * scale))
    ref_f = ImageFont.truetype(find_font("Amiri-Bold.ttf"), int(spec["ref"] * scale))
    ar_lines = balance(d, arabic_words(v["arabic"]), ar_f, spec["width"], True)
    tr_lines = balance(d, v["translation"].split(), tr_f, spec["width"], False)
    ar_lh, tr_lh = int(spec["ar"] * scale * 1.85), int(spec["tr"] * scale * 1.35)
    gap = int(spec["gap"] * scale)
    height = len(ar_lines) * ar_lh + gap + len(tr_lines) * tr_lh + gap + int(spec["ref"] * scale * 1.3)
    return ar_f, tr_f, ref_f, ar_lines, tr_lines, ar_lh, tr_lh, gap, height


def render(photo: Image.Image, v, spec, credit: str) -> Image.Image:
    W, H = photo.size
    top, bottom = int(H * spec["top"]), int(H * spec["bottom"])
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).rectangle([0, top, W, bottom], fill=175)
    band = band.filter(ImageFilter.GaussianBlur(spec["blur"]))
    img = Image.composite(Image.new("RGB", (W, H)), photo, band)
    d = ImageDraw.Draw(img)

    scale = 1.0
    while True:  # shrink a little for the longer ayat until everything fits the band
        ar_f, tr_f, ref_f, ar_lines, tr_lines, ar_lh, tr_lh, gap, height = layout(d, v, spec, scale)
        if height <= (bottom - top) * 0.88 or scale < 0.5:
            break
        scale *= 0.93

    cx = W / 2
    y = (top + bottom) / 2 - height / 2
    for line in ar_lines:
        d.text((cx, y + ar_lh / 2), line, font=ar_f, fill="white", anchor="mm",
               direction="rtl", language="ar", stroke_width=3, stroke_fill=(0, 0, 0))
        y += ar_lh
    y += gap
    for line in tr_lines:
        d.text((cx, y + tr_lh / 2), line, font=tr_f, fill=(245, 245, 245), anchor="mm",
               stroke_width=2, stroke_fill=(0, 0, 0))
        y += tr_lh
    y += gap
    ref = f"Surah {v['surah_name']} {v['surah']}:{v['ayah']}"
    d.text((cx, y), ref, font=ref_f, fill=(235, 210, 150), anchor="ma",
           stroke_width=2, stroke_fill=(0, 0, 0))

    # Small credits in the bottom-right corner: the Quran sources, and the photographer.
    cf = ImageFont.truetype(find_font("Amiri-Regular.ttf"), spec["credit"])
    x, yb = W - spec["margin"], H - spec["margin"]
    for text in [t for t in (credit, SOURCE_CREDIT) if t]:
        d.text((x, yb), text, font=cf, fill=(230, 230, 230), anchor="rd",
               stroke_width=1, stroke_fill=(0, 0, 0))
        yb -= int(spec["credit"] * 1.5)
    return img


PHONE = dict(top=0.33, bottom=0.80, blur=200, width=1820, ar=128, tr=80, ref=64, gap=90,
             credit=44, margin=70)
DESKTOP = dict(top=0.16, bottom=0.86, blur=220, width=3000, ar=118, tr=74, ref=60, gap=70,
               credit=40, margin=60)


def photo(seed: str, w: int, h: int):
    data, credit = photo_bytes(seed, w, h, timeout=90)
    img = Image.open(BytesIO(data)).convert("RGB")
    return (img if img.size == (w, h) else img.resize((w, h), Image.LANCZOS)), credit


def main(out_dir="out", day=None):
    if not features.check("raqm"):
        sys.exit("Pillow has no Arabic text shaping (libraqm). On Ubuntu: sudo apt-get install libraqm0")
    today = day or dt.datetime.now(ZoneInfo(TIMEZONE)).date()
    v = verse_for(today, load_verses())
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    pic, credit = photo(f"upwell-quran-phone-{today}", 2160, 4680)
    phone = render(pic, v, PHONE, credit)
    phone.save(out / "quran.jpg", quality=90, optimize=True)  # baseline JPEG for iOS
    phone.resize((1290, 2796), Image.LANCZOS).save(out / "quran-iphone.jpg", quality=92, optimize=True)

    pic, credit = photo(f"upwell-quran-desktop-{today}", 3840, 2160)
    render(pic, v, DESKTOP, credit).save(out / "quran-desktop.jpg", quality=92, optimize=True)

    ref = f"Surah {v['surah_name']} {v['surah']}:{v['ayah']}"
    (out / "quran.txt").write_text(
        f"{today.isoformat()}\n{v['arabic']}\n{v['translation']}\n{ref}\n{SOURCE_CREDIT}\n")
    print(today, "-", ref, "-", v["translation"])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out",
         dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else None)
