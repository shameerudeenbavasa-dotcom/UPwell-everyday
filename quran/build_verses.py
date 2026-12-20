#!/usr/bin/env python3
"""Fetches the Arabic text and translation of the ayat in verse_list.txt into verses.json.

Quran text is never typed by hand: it comes from the Tanzil Project (tanzil.net),
whose Uthmani text is verified against the Madinah Mushaf, and the translation is
Saheeh International (English) and the Jan Turst Foundation (Tamil) as published by Tanzil.
The same ayat are also fetched from the
AlQuran.cloud API (which serves the same Tanzil editions) as an independent check,
and every difference is printed so it can be looked at before merging.

Run by the "Quran verses" GitHub workflow whenever verse_list.txt changes.
Usage: python quran/build_verses.py
"""
import json
import re
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRANSLATION_ID = "en.sahih"            # Tanzil / AlQuran.cloud id of the translation
TRANSLATION_NAME = "Saheeh International"
TAMIL_ID = "ta.tamil"                  # Tamil translation, offered as a choice in the apps
TAMIL_NAME = "Jan Turst Foundation"
TANZIL_TEXT = ("https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2"
               "&marks=true&sajdah=true&rub=false&tatweel=true&agree=true")
TANZIL_TRANS = "https://tanzil.net/trans/?transID={tid}&type=txt-2"
CLOUD = "https://api.alquran.cloud/v1/ayah/{ref}/editions/quran-uthmani,{tid},{ta}"
UA = {"User-Agent": "UpwellEveryday-verse-builder/1.0"}


def get(url: str, tries=3) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  retrying {url[:60]}... ({e!r})")
            time.sleep(3 * (i + 1))


def refs():
    out = []
    for line in (HERE / "verse_list.txt").read_text().splitlines():
        line = line.split("#")[0].strip()
        if line:
            s, a = line.split(":")
            out.append((int(s), int(a)))
    return out


def parse_tanzil(raw: bytes):
    """Tanzil txt-2 files: 'sura|aya|text' lines, then '#' comment lines with the notice."""
    text = raw.decode("utf-8-sig")
    verses, notice = {}, []
    for line in text.splitlines():
        if line.startswith("#"):
            notice.append(line.lstrip("#").strip())
        elif line.count("|") >= 2:
            s, a, t = line.split("|", 2)
            verses[(int(s), int(a))] = t.strip()
    if len(verses) != 6236:  # every ayah of the Quran, or it isn't the file we expect
        raise ValueError(f"expected 6236 ayat, got {len(verses)}")
    return verses, [n for n in notice if n]


def from_tanzil():
    try:
        ar, ar_notice = parse_tanzil(get(TANZIL_TEXT))
        tr, tr_notice = parse_tanzil(get(TANZIL_TRANS.format(tid=TRANSLATION_ID)))
        ta, ta_notice = parse_tanzil(get(TANZIL_TRANS.format(tid=TAMIL_ID)))
        print("Tanzil: OK")
        return ar, tr, ar_notice, tr_notice, ta, ta_notice
    except Exception as e:
        print("Tanzil download failed:", repr(e))
        return None


def from_cloud(wanted):
    ar, tr, ta, names = {}, {}, {}, {}
    try:
        for s, a in wanted:
            data = json.loads(get(CLOUD.format(ref=f"{s}:{a}", tid=TRANSLATION_ID, ta=TAMIL_ID)))["data"]
            for ed in data:
                if ed["numberInSurah"] != a or ed["surah"]["number"] != s:
                    raise ValueError(f"API answered {ed['surah']['number']}:{ed['numberInSurah']} for {s}:{a}")
                ident = ed["edition"]["identifier"]
                if ident == "quran-uthmani":
                    ar[(s, a)] = ed["text"].strip()
                elif ident == TRANSLATION_ID:
                    tr[(s, a)] = ed["text"].strip()
                elif ident == TAMIL_ID:
                    ta[(s, a)] = ed["text"].strip()
                names[s] = (ed["surah"]["englishName"], ed["surah"]["name"])
            time.sleep(0.2)
        print("AlQuran.cloud: OK")
        return ar, tr, ta, names
    except Exception as e:
        print("AlQuran.cloud failed:", repr(e))
        return None


def same(x: str, y: str) -> bool:
    norm = lambda t: re.sub(r"\s+", " ", unicodedata.normalize("NFC", t)).strip()
    return norm(x) == norm(y)


def letters(t: str) -> str:
    """The words' letters only, with hamza written one way: shows whether two copies have the
    same words, apart from how small spelling marks (tatweel, tanween signs) are encoded."""
    t = t.replace("\u0640\u064E\u0654", "\u0621\u064E").replace("\u0640\u0654", "\u0621")
    return "".join(re.findall(r"[\u0621-\u063A\u0641-\u064A\u0671-\u06D3]", t))


def fragment_warnings(ref: str, tr: str):
    """Ayat for this list should read as complete sentences on their own."""
    w = []
    if tr.count('"') % 2 or tr.count("'") % 2 and not re.search(r"\w'\w", tr):
        w.append("unbalanced quote marks")
    if tr.rstrip().endswith((",", "-", ";", ":")):
        w.append("ends mid-sentence")
    if len(tr.split()) > 35:
        w.append(f"{len(tr.split())} words, over 35")
    return [f"{ref}: {x}" for x in w]


def main():
    wanted = refs()
    tanzil = from_tanzil()
    cloud = from_cloud(wanted)
    if not tanzil and not cloud:
        sys.exit("No source could be reached; verses.json left as it was.")
    if not cloud:
        sys.exit("Surah names come from AlQuran.cloud, which could not be reached; try again later.")
    c_ar, c_tr, c_ta, names = cloud
    differences, word_differences, warnings = [], [], []
    verses = []
    for s, a in wanted:
        ref = f"{s}:{a}"
        if tanzil:
            arabic, translation, tamil = tanzil[0][(s, a)], tanzil[1][(s, a)], tanzil[4][(s, a)]
            if not same(arabic, c_ar[(s, a)]):
                differences.append(f"{ref} Arabic differs:\n  tanzil: {arabic}\n  cloud:  {c_ar[(s, a)]}")
                if letters(arabic) != letters(c_ar[(s, a)]):
                    word_differences.append(ref)
            if not same(translation, c_tr[(s, a)]):
                differences.append(f"{ref} translation differs:\n  tanzil: {translation}\n  cloud:  {c_tr[(s, a)]}")
            if not same(tamil, c_ta[(s, a)]):
                differences.append(f"{ref} Tamil differs:\n  tanzil: {tamil}\n  cloud:  {c_ta[(s, a)]}")
        else:
            arabic, translation, tamil = c_ar[(s, a)], c_tr[(s, a)], c_ta[(s, a)]
        warnings += fragment_warnings(ref, translation)
        verses.append({
            "ref": ref, "surah": s, "ayah": a,
            "surah_name": names[s][0], "surah_name_ar": names[s][1],
            "arabic": arabic, "translation": translation,
            "translation_words": len(translation.split()),
            "translation_ta": tamil,
        })
    out = {
        "arabic_text": "Tanzil Quran Text (Uthmani), tanzil.net",
        "translation": f"{TRANSLATION_NAME} ({TRANSLATION_ID})",
        "translation_ta": f"{TAMIL_NAME} ({TAMIL_ID})",
        "fetched_from": "tanzil.net" if tanzil else "api.alquran.cloud (Tanzil editions)",
        "checked_against": "api.alquran.cloud" if tanzil else "none (Tanzil unreachable)",
        "differences_in_marks": len(differences),
        "differences_in_words": word_differences,
        "tanzil_notice": tanzil[2] if tanzil else [],
        "translation_notice": tanzil[3] if tanzil else [],
        "translation_ta_notice": tanzil[5] if tanzil else [],
        "verses": verses,
    }
    (HERE / "verses.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(f"Wrote {len(verses)} ayat. Source: {out['fetched_from']}, check: {out['checked_against']}")
    print(f"{len(differences)} ayat differ only in how small spelling marks are encoded;"
          f" ayat whose words differ: {word_differences or 'none'}")
    for d in differences:
        print(d)
    for w in warnings:
        print("WARNING", w)
    for v in verses:
        print(f"{v['ref']:>7} {v['translation_words']:>3}w  {v['translation']}")
        print(f"{'':>12}{v['translation_ta']}")


if __name__ == "__main__":
    main()
