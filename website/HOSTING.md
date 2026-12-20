# Hosting the Upwell Everyday website

The website is the static page in [`site/`](site): `index.html`, `style.css`, `app.js` and `img/`.
It needs no build step and no backend. The download buttons are served from `downloads/` on the
same server, which the update script in step 4 fills with the newest release's installers
(until it has, they fall back to the GitHub release), and the
"Today's wallpapers" section loads the images from the `daily` branch, so the page
never needs editing when a new version or a new day comes.

These steps put it on the Oracle Cloud server (Ubuntu, user `ubuntu`, Nginx already
installed) at a free DuckDNS address. The examples use **`upwelleveryday.duckdns.org`**;
if you pick another name, use it everywhere below and in `nginx-upwell.conf`.

An Oracle server has a public IPv4 address, so everyone can open the site, on any
network, unlike a home connection that only allows IPv6.

## 1. Make the DuckDNS name

1. Sign in at https://www.duckdns.org with the account you use for your other DuckDNS names.
2. Under **sub domain**, type `upwelleveryday` and press **add domain**.
3. In the **current ip** box for it, put the server's public IPv4 address
   (the same one your other Oracle site uses) and press **update ip**.
4. Copy your **token** from the top of the page for step 3.

## 2. Connect to the server

```bash
ssh -i ~/.ssh/wcc_oracle ubuntu@<the server's public IP>
```

## 3. Keep the DuckDNS address up to date

First see whether the server already updates DuckDNS for another name:

```bash
crontab -l | grep -i duck
```

- **If a line shows a script (for example `~/duckdns/duck.sh`)**, open that script with
  `nano` and add the new name to its `domains=` list, separated by a comma,
  for example `domains=wcclivestream,upwelleveryday`. Save, then run the script once.
- **If nothing shows**, make a new one. Put your token in place of `YOUR_TOKEN`:

```bash
mkdir -p ~/duckdns
cat > ~/duckdns/duck.sh <<'EOF'
#!/bin/sh
echo url="https://www.duckdns.org/update?domains=upwelleveryday&token=YOUR_TOKEN&ip=" | curl -s -o ~/duckdns/duck.log -K -
EOF
chmod 700 ~/duckdns/duck.sh
~/duckdns/duck.sh && cat ~/duckdns/duck.log; echo
( crontab -l 2>/dev/null; echo '*/5 * * * * ~/duckdns/duck.sh >/dev/null 2>&1' ) | crontab -
```

The log should say `OK`. Check the name points at this server (both lines should match):

```bash
getent ahostsv4 upwelleveryday.duckdns.org | head -1
curl -4 -s https://api.ipify.org; echo
```

## 4. Put the website files on the server

```bash
sudo apt-get update && sudo apt-get install -y git rsync
sudo git clone --depth 1 https://github.com/shameerudeenbavasa-dotcom/UPwell-everyday.git /opt/upwell-src
sudo mkdir -p /var/www/upwell
sudo rsync -a --delete /opt/upwell-src/website/site/ /var/www/upwell/
```

Then install the update script and run it every hour. It copies the newest app installers
from the latest GitHub release into `/var/www/upwell/downloads/` (only when there is a new
version), so the download buttons are served from this server, and picks up website changes:

```bash
sudo install -m 755 /opt/upwell-src/website/upwell-site-update.sh /usr/local/bin/upwell-site-update
echo '17 * * * * root /usr/local/bin/upwell-site-update >/var/log/upwell-site-update.log 2>&1' | sudo tee /etc/cron.d/upwell-site >/dev/null
sudo /usr/local/bin/upwell-site-update
ls -lh /var/www/upwell/downloads
```

## 5. Add the Nginx site

```bash
sudo cp /opt/upwell-src/website/nginx-upwell.conf /etc/nginx/sites-available/upwell
sudo ln -s /etc/nginx/sites-available/upwell /etc/nginx/sites-enabled/upwell
sudo nginx -t && sudo systemctl reload nginx
```

`nginx -t` must say `syntax is ok` and `test is successful` before the reload.
The new site only answers for its own name, so your other sites on this server are not affected.

## 6. Make sure ports 80 and 443 are open

If another website on this server already opens over `https://`, they are open and you can skip this.
Otherwise both of these are needed:

- **Oracle Cloud console:** Networking → Virtual cloud networks → your VCN → Security Lists →
  Default Security List → **Add Ingress Rules**: source `0.0.0.0/0`, TCP, destination port `80`;
  and a second one for `443`.
- **The server's own firewall** (Oracle's Ubuntu images block these by default):

```bash
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo netfilter-persistent save
```

## 7. Turn on HTTPS

```bash
sudo apt-get install -y certbot python3-certbot-nginx   # skip if certbot is already there
sudo certbot --nginx -d upwelleveryday.duckdns.org --redirect
sudo certbot renew --dry-run
```

Certbot gets a free Let's Encrypt certificate, adds HTTPS to the Nginx site, and renews it by itself.

## 8. Check it

Open https://upwelleveryday.duckdns.org on your phone and on a computer. You should see the
version number in the Download section and today's wallpapers in the phone frames.

## Things to know

- **Oracle free trial:** after the trial ends, only "Always Free" resources keep running. In the
  Oracle console, open the instance and check that its shape is marked **Always Free-eligible**
  (VM.Standard.A1.Flex within the free limits, or VM.Standard.E2.1.Micro). If it isn't, the website
  stops when the trial ends, along with anything else on that server.
- **Updating the site:** merge the change into `main` on GitHub. The hourly job in step 4 copies it
  to the server, or run `sudo /usr/local/bin/upwell-site-update` to do it at once.
- **Downloads:** nothing to change on the server for a new release. Within an hour of all its
  installers appearing on GitHub, the hourly job copies them to `/var/www/upwell/downloads/`.
