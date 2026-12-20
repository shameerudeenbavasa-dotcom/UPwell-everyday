#!/usr/bin/env bash
# Moves a day's wallpapers from its dated folder (daily/2026-12-17/...) to the top level of the
# daily branch, where older app versions and iPhone shortcuts with the fixed link read them.
#
#   midnight_switch.sh plan             prints day=YYYY-MM-DD and wait=SECONDS: after 6 PM India
#                                       time it is tomorrow and the seconds until just after
#                                       midnight, otherwise today and 0
#   midnight_switch.sh apply DIR DAY    copies DIR/DAY/* to the top level of DIR (a clone of the
#                                       daily branch); prints changed=true or changed=false,
#                                       exits 3 when DIR/DAY doesn't exist yet
#
# NOW (seconds since 1970) can be set to test the plan for another time.
set -euo pipefail

FILES="today.jpg iphone.jpg today.txt quran.jpg quran-iphone.jpg quran-desktop.jpg quran.txt
       quran-ta.jpg quran-ta-iphone.jpg quran-ta-desktop.jpg quran-ta.txt"

case "${1:-}" in
  plan)
    now=${NOW:-$(date +%s)}
    today=$(TZ=Asia/Kolkata date -d "@$now" +%F)
    hour=$(TZ=Asia/Kolkata date -d "@$now" +%-H)
    if [ "$hour" -ge 18 ]; then
      day=$(TZ=Asia/Kolkata date -d "$today +1 day" +%F)
      midnight=$(TZ=Asia/Kolkata date -d "$day 00:00:20" +%s)
      echo "day=$day"
      echo "wait=$((midnight - now))"
    else
      echo "day=$today"
      echo "wait=0"
    fi
    ;;
  apply)
    dir=$2 day=$3
    if [ ! -d "$dir/$day" ]; then
      echo "There is no $day folder on the daily branch yet" >&2
      exit 3
    fi
    changed=false
    for f in $FILES; do
      if [ ! -f "$dir/$day/$f" ]; then
        echo "No $day/$f yet, keeping the current $f" >&2
        continue
      fi
      if ! cmp -s "$dir/$day/$f" "$dir/$f"; then
        cp "$dir/$day/$f" "$dir/$f"
        changed=true
      fi
    done
    echo "changed=$changed"
    ;;
  *)
    echo "usage: $0 plan | apply DIR DAY" >&2
    exit 2
    ;;
esac
