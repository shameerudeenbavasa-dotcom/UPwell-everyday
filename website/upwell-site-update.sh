#!/bin/sh
# Keeps the Upwell Everyday website on this server up to date. Run by cron every hour
# (see HOSTING.md). It does two things:
#  1. Copies the newest app installers from the latest GitHub release to
#     /var/www/upwell/downloads/, so the website's download buttons are served from this
#     server instead of GitHub. Installers are only fetched when there is a new version.
#  2. Copies the latest website files from GitHub.
set -eu

REPO="shameerudeenbavasa-dotcom/UPwell-everyday"
SRC=${UPWELL_SRC:-/opt/upwell-src}
WWW=${UPWELL_WWW:-/var/www/upwell}
DL="$WWW/downloads"
FILES="UpwellEveryday-Setup.exe UpwellEveryday-AppleSilicon.dmg UpwellEveryday-Intel.dmg UpwellEveryday.apk"

mkdir -p "$DL"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# 1. Installers
if curl -fsSL -H "Accept: application/vnd.github+json" \
     "https://api.github.com/repos/$REPO/releases/latest" -o "$tmp/release.json"; then
  version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["tag_name"])' "$tmp/release.json")
  have=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$DL/latest.json" 2>/dev/null || true)
  # A new release has its installers added by GitHub over about 15 minutes; wait until all are there.
  complete=$(python3 - "$tmp/release.json" $FILES <<'PY'
import json, sys
names = {a["name"] for a in json.load(open(sys.argv[1])).get("assets", [])}
print("yes" if all(f in names for f in sys.argv[2:]) else "no")
PY
)
  if [ "$version" != "$have" ] && [ "$complete" = yes ]; then
    echo "Downloading the $version installers"
    for f in $FILES; do
      curl -fsSL --retry 3 -o "$tmp/$f" "https://github.com/$REPO/releases/download/$version/$f"
    done
    for f in $FILES; do mv -f "$tmp/$f" "$DL/$f"; done
    python3 - "$tmp/release.json" "$DL" $FILES > "$tmp/latest.json" <<'PY'
import json, os, sys
rel, folder, files = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3:]
print(json.dumps({"version": rel["tag_name"], "published_at": rel.get("published_at"),
                  "files": {f: os.path.getsize(os.path.join(folder, f)) for f in files}}, indent=1))
PY
    mv -f "$tmp/latest.json" "$DL/latest.json"
    chmod 644 "$DL"/*
  fi
else
  echo "Couldn't reach GitHub for the latest release; keeping the installers already here."
fi
[ -f "$DL/latest.json" ] || echo "No installers on this server yet; the download buttons use GitHub until then."

# 2. Website files (the downloads folder is kept)
git -C "$SRC" pull -q --ff-only
rsync -a --delete --exclude /downloads/ "$SRC/website/site/" "$WWW/"
