# Quran category: one ayah a day

When you choose **Quran** at setup, the wallpaper shows one short ayah each day: the Arabic text,
its translation in English or Tamil (your choice), and the surah and ayah number.

## Where the text comes from

- **Arabic:** [Tanzil Quran Text](https://tanzil.net) (Uthmani, version 1.1). In Tanzil's words, the
  text is "carefully produced, highly verified and continuously monitored by a group of
  specialists"; it is used by many Quran apps and websites. Licence: Creative Commons Attribution 3.0, on the condition that the
  text is copied without any change, the source (Tanzil Project) is named, and tanzil.net is linked.
  The full Tanzil notice is kept in `verses.json` (`tanzil_notice`).
- **Translation:** Saheeh International (English), as published by Tanzil (`en.sahih`). It is a
  clear, modern translation that is widely used and offered on Quran.com. Tanzil shares its
  translations for non-commercial use; anyone who sells an app using it should ask the publisher
  for permission first.
- **Tamil translation:** Jan Turst Foundation, as published by Tanzil (`ta.tamil`), stored as
  `translation_ta` in `verses.json` and checked against AlQuran.cloud the same way. It is set in
  Noto Serif Tamil. The same non-commercial terms apply.
- **Check:** the same ayat are also fetched from AlQuran.cloud, which serves the same Tanzil
  editions, and compared. The words and the translation match exactly; the only differences are
  in how a few small spelling marks are encoded (Tanzil 1.1 against an older copy).

No Quran text in this project is typed by hand. `verse_list.txt` only lists surah:ayah numbers,
and the **Quran verses** GitHub workflow runs `build_verses.py` to fetch the text into
`verses.json` whenever the list changes.

## How the ayat were picked

`verse_list.txt` holds 72 ayat that are short (35 words or fewer in English), simple and complete
on their own: no rulings, nothing that starts or ends mid-sentence, and nothing that only makes
sense with the ayat around it. They are about remembrance of Allah, patience, prayer, gratitude,
mercy, forgiveness and good character. The builder warns about any ayah that looks like a fragment.

Each day (India time) the next ayah of a shuffled cycle is shown, so none repeats until all 72
have been shown.

## Wallpapers

`make_quran_wallpaper.py` runs in GitHub Actions (on Ubuntu, with the Amiri Quran font and
Pango to lay out the Arabic with its vowel marks) for each of the next three days that isn't made
yet, and publishes to a dated folder on the `daily` branch (for example `daily/2026-12-15/`):
`quran.jpg` (Android), `quran-iphone.jpg` (iPhone) and `quran-desktop.jpg` (Mac and Windows),
plus `quran.txt` with the text. The Tamil set uses the same photos: `quran-ta.jpg`,
`quran-ta-iphone.jpg`, `quran-ta-desktop.jpg` and `quran-ta.txt`.
