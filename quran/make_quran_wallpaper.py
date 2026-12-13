#!/usr/bin/env python3
"""Makes today's Quran wallpapers for Upwell Everyday: one short ayah a day.

Each wallpaper shows the ayah in Arabic (Tanzil Uthmani text), its English translation
(Saheeh International) and the surah and ayah number, over a nature photo.

Run daily by GitHub Actions on Ubuntu, with the Amiri Quran font (fonts-hosny-amiri) and
Pango's pango-view (pango1.0-tools) to lay out the Arabic: Pillow's own text drawing puts the
vowel marks too high above the letters. Writes into the output folder:
  quran.jpg          2160x4680 phone (Android app)
  quran-iphone.jpg   1290x2796 (iPhone Shortcut)
  quran-desktop.jpg  3840x2160 (Mac and Windows apps)
  quran.txt          date, Arabic, translation, reference, credit (one per line)

Usage: python quran/make_quran_wallpaper.py OUT_DIR [YYYY-MM-DD]
"""
import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mac"))
from upwell_everyday import photo_bytes  # noqa: E402

TIMEZONE = "Asia/Kolkata"
SOURCE_CREDIT = "Quran text: Tanzil.net · Translation: Saheeh International"
ARABIC_LETTER = re.compile(r"[ء-يٮ-ۓەۺ-ۿ]")


def load_verses():
    return json.loads((ROOT / "quran" / "verses.json").read_text())["verses"]


def verse_for(day: dt.date, verses):
    """One ayah per day; the whole list is shuffled once per cycle, so none repeats within it."""
    block, idx = divmod(day.toordinal(), len(verses))
    order = list(range(len(verses)))
    random.Random(f"quran-{block}").shuffle(order)
    return verses[order[idx]]


def arabic_text(text: str) -> str:
    """The ayah as written, with a no-break space before each pause mark that stands alone in
    the text, so a line never starts with a pause mark."""
    out = ""
    for tok in text.split():
        if out and not ARABIC_LETTER.search(tok):
            out += "\u00a0" + tok
        else:
            out += (" " if out else "") + tok
    return out


def pango(text: str, font: str, size: int, width: int, color: str, rtl=False) -> Image.Image:
    """Text laid out by Pango (pango-view), which places Arabic vowel marks correctly.
    Returns a transparent image cropped to the text."""
    with tempfile.TemporaryDirectory() as tmp:
        src, png = Path(tmp) / "text.txt", Path(tmp) / "text.png"
        src.write_text(text, encoding="utf-8")
        cmd = ["pango-view", "-q", "--pixels", f"--font={font} {size}", f"--width={int(width)}",
               "--wrap=word", "--align=center", "--margin=40", "--background=transparent",
               f"--foreground={color}", f"--output={png}", str(src)]
        if rtl:
            cmd.insert(1, "--rtl")
        env = {**os.environ, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}
        subprocess.run(cmd, check=True, env=env)
        img = Image.open(png).convert("RGBA")
        img.load()
    return img.crop(img.getbbox())


def block(text, font, size, width, color, rtl=False):
    """Like pango(), but narrows the width while the line count stays the same, so lines are even."""
    img = pango(text, font, size, width, color, rtl)
    w = width
    while w > width * 0.55:
        trial = pango(text, font, size, w * 0.93, color, rtl)
        if trial.height > img.height + size * 0.3:
            break
        img, w = trial, w * 0.93
    return img


def paste_with_shadow(img: Image.Image, piece: Image.Image, x: int, y: int, spread: int):
    alpha = piece.getchannel("A")
    shadow = alpha.filter(ImageFilter.MaxFilter(spread * 2 + 1)).filter(ImageFilter.GaussianBlur(spread))
    shadow = shadow.point(lambda a: int(a * 0.85))
    img.paste((0, 0, 0), (x, y), shadow)
    img.paste(piece, (x, y), alpha)


def blocks(v, spec, scale):
    ar = block(arabic_text(v["arabic"]), "Amiri Quran", int(spec["ar"] * scale), spec["width"],
               "#FFFFFF", rtl=True)
    tr = block(v["translation"], "Amiri", int(spec["tr"] * scale), spec["width"], "#F5F5F5")
    ref = pango(f"Surah {v['surah_name']} {v['surah']}:{v['ayah']}", "Amiri Bold",
                int(spec["ref"] * scale), spec["width"], "#EBD296")
    return ar, tr, ref, int(spec["gap"] * scale)


def render(photo: Image.Image, v, spec, credit: str) -> Image.Image:
    W, H = photo.size
    top, bottom = int(H * spec["top"]), int(H * spec["bottom"])
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).rectangle([0, top, W, bottom], fill=175)
    band = band.filter(ImageFilter.GaussianBlur(spec["blur"]))
    img = Image.composite(Image.new("RGB", (W, H)), photo, band)

    scale = 1.0
    while True:  # shrink a little for the longer ayat until everything fits the band
        ar, tr, ref, gap = blocks(v, spec, scale)
        height = ar.height + gap * 1.3 + tr.height + gap + ref.height
        if height <= (bottom - top) * 0.85 or scale < 0.5:
            break
        scale *= 0.93

    y = int((top + bottom) / 2 - height / 2)
    for piece, after in ((ar, int(gap * 1.3)), (tr, gap), (ref, 0)):
        paste_with_shadow(img, piece, (W - piece.width) // 2, y, spec["shadow"])
        y += piece.height + after

    # Small credits in the bottom-right corner: the Quran sources, and the photographer.
    yb = H - spec["margin"]
    for text in [t for t in (credit, SOURCE_CREDIT) if t]:
        piece = pango(text, "Amiri", spec["credit"], W, "#E6E6E6")
        yb -= piece.height
        paste_with_shadow(img, piece, W - spec["margin"] - piece.width, yb, 2)
        yb -= spec["credit"] // 3
    return img


PHONE = dict(top=0.33, bottom=0.80, blur=200, width=1820, ar=118, tr=78, ref=62, gap=80,
             credit=42, margin=70, shadow=5)
DESKTOP = dict(top=0.16, bottom=0.86, blur=220, width=3000, ar=108, tr=72, ref=58, gap=60,
               credit=38, margin=60, shadow=5)


def photo(seed: str, w: int, h: int):
    data, credit = photo_bytes(seed, w, h, timeout=90)
    img = Image.open(BytesIO(data)).convert("RGB")
    return (img if img.size == (w, h) else img.resize((w, h), Image.LANCZOS)), credit


def main(out_dir="out", day=None):
    if not shutil.which("pango-view") or "Amiri Quran" not in subprocess.run(
            ["fc-list"], capture_output=True, text=True).stdout:
        sys.exit("Needs pango-view and the Amiri fonts. On Ubuntu:"
                 " sudo apt-get install pango1.0-tools fonts-hosny-amiri")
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
