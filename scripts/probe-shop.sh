#!/bin/bash
# Probe für einen Shop (zuerst elfenidee, 14.12.2026): wenige Artikel im Galerie-Video rendern, nur in Prüfordnern bei adm-cab.
# Nichts wird veröffentlicht: kein Upload, kein n8n. Zweig von scripts/rollout-probe.sh, aber mit Shop-Parameter und eigenem Ordner.
# Aufruf (nach "sudo -v", aus dem Checkout):  bash scripts/probe-shop.sh <shop> <slug,slug,…>
# Lange Läufe in tmux starten (übersteht einen Abbruch der SSH-Verbindung), z. B.:
#   tmux new -s lauf "bash scripts/probe-shop.sh … 2>&1 | tee ~/probe-shop.sh.log; read"   (dort sudo-Passwort eingeben, Strg+B D zum Verlassen)
# Voraussetzungen:
#   - Image shop-video-renderer:<commit des Checkouts> gebaut
#   - Zuordnung vorhanden: ~/zuordnung-<shop>-neu/liste.json und ~/zuordnung-<shop>-neu/artikel/<slug>/produkt.json (renderer.zuordnung)
# NUR_NEU=1: Zusatzbilder und Motivwahl aus dem letzten Lauf behalten (spart rund 15 Minuten), nur Medienordner, Eingang und Rendern neu.
# REEL=1: zusätzlich das Pinterest-Reel 9:16 rendern (Pinterest nur für diesen Lauf aktiv, über eine Kopie von
#   pinterest/<shop>.yml mit "aktiv: true"; Artikel unter "ohne:" bekommen kein Reel). Nichts wird gepostet: Reel, Poster
#   und pin.json bleiben in jobs/fertig/ des Prüfordners.
# Ergebnis: ~/sv-probe-<shop>/videos/<datei>.mp4 und slugs.tsv; Standbilder (6 je Video) in standbilder/<slug>/.
SHOP=$1; S=$2
[ -n "$SHOP" ] && [ -n "$S" ] || { echo "Aufruf: bash scripts/probe-shop.sh <shop> <slug,slug,…>"; exit 1; }
REPO=$(cd "$(dirname "$0")/.." && pwd)
C=$(git -C "$REPO" rev-parse --short=7 HEAD)
ZO=~/zuordnung-$SHOP-neu
P=${PROBE_DIR:-~/sv-probe-$SHOP}    # PROBE_DIR=<ordner>: eigener Ordner, z. B. um einzelne Artikel neu zu rechnen
ORIG=~/eingang-medien/onedrive-originale
[ -f "$ZO/liste.json" ] || { echo "fehlt: $ZO/liste.json"; exit 1; }
sudo docker image inspect shop-video-renderer:$C >/dev/null 2>&1 || { echo "Image shop-video-renderer:$C fehlt (docker build)"; exit 1; }
sudo -n true 2>/dev/null || { echo "sudo: Passwort nötig, erst sudo -v ausführen"; exit 1; }
# sudo gilt nur für das Terminal, in dem "sudo -v" lief: reißt die SSH-Verbindung ab, scheitert jeder weitere
# docker-Schritt mit "A terminal is required" (15.12.2026). Deshalb vor jedem Schritt prüfen und sauber abbrechen.
sudo_da() { sudo -n true 2>/dev/null || { echo "$(date +%T) ABBRUCH: sudo-Freigabe weg (SSH-Verbindung abgerissen?). In tmux neu starten, siehe Kopf."; exit 1; }; }
( while true; do sudo -n true 2>/dev/null; sleep 50; done ) & KA=$!
trap 'kill $KA 2>/dev/null' EXIT
mkdir -p "$P" && cd "$P" || exit 1
if [ -n "$NUR_NEU" ]; then
  [ -d zusatz ] && [ -d motivwahl ] || { echo "NUR_NEU: zusatz und motivwahl fehlen"; exit 1; }
  rm -rf auftraege medien jobs videos standbilder
else
  rm -rf auftraege zusatz motivwahl medien jobs videos standbilder
fi
mkdir -p auftraege motivwahl medien jobs/eingang videos standbilder
echo "$(date +%T) Start $SHOP, Image $C, $(echo $S | tr ',' '\n' | wc -l) Artikel"
for s in ${S//,/ }; do
  # Grundform: stil/<shop>/artikel_grundformen.yml, sonst rahmen; ein Auftrag (auftraege/<shop>/<slug>.yml) gilt danach
  echo "grundform: $(sed -n "s/^$s: //p" "$REPO/stil/$SHOP/artikel_grundformen.yml" 2>/dev/null | head -1 | grep . || echo rahmen)" > auftraege/$s.yml
  [ -f "$REPO/auftraege/$SHOP/$s.yml" ] && cat "$REPO/auftraege/$SHOP/$s.yml" >> auftraege/$s.yml
done
chmod -R a+rwX auftraege motivwahl medien jobs videos
if [ -z "$NUR_NEU" ]; then
echo "$(date +%T) == Zusatzbilder =="
(cd "$REPO" && nice -n 10 ~/zusatzbilder-lauf/venv/bin/python -m renderer.zusatzbilder "$ZO/liste.json" "$ORIG" "$ZO/artikel" --ausgabe "$P/zusatz" --cache "$P/shopbilder" --auftraege "auftraege/$SHOP" --nur "$S" 2>&1 | grep --line-buffered -v RuntimeWarning > "$P/zusatz.log")
tail -3 zusatz.log; chmod -R a+rwX zusatz
echo "$(date +%T) == Motivwahl =="
sudo_da
sudo docker run --rm --network none -u 1000:1000 --cpus 3 \
  -v "$ORIG":/orig:ro -v "$ZO":/zo:ro -v "$P/auftraege":/auf:ro -v "$P/motivwahl":/aus shop-video-renderer:$C \
  python3 -m renderer.motivwahl /zo/liste.json /orig --ausgabe /aus --auftraege /auf --nur $S 2>&1 | tail -5
fi
echo "$(date +%T) == Bewertungen (öffentliche Store API) =="
python3 - "$REPO/stil/$SHOP/stil.yml" "$P/bewertungen.json" <<'PY'
import json, re, sys, urllib.request
dom = re.search(r"^domain:\s*(\S+)", open(sys.argv[1], encoding="utf-8").read(), re.M).group(1)
alle, n, seiten = [], 1, 1
while n <= seiten:
    url = f"https://{dom}/wp-json/wc/store/v1/products/reviews?per_page=100&page={n}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "probe-shop"}), timeout=60) as r:
        seiten = int(r.headers.get("X-WP-TotalPages") or 1)
        alle += json.load(r)
    n += 1
json.dump(alle, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
print(len(alle), "Bewertungen")
PY
chmod a+r "$P/bewertungen.json"
echo "$(date +%T) == Medienordner =="
STRENG=""; [ "$SHOP" = elfenidee ] && STRENG=--namen-streng      # ZIP mit fremdem Namen: Fehler statt falscher Animation
# Nähmaschinenton für Artikel ohne eigenes Video, wie bei elvesideas (Clemens, 14.12.2026); TON=<datei> für eine andere Aufnahme
TON=${TON:-$REPO/ton/probe-02.mp3}
[ -f "$TON" ] || { echo "Ton fehlt: $TON"; exit 1; }
sudo_da
sudo docker run --rm --network none -u 1000:1000 --cpus 3 \
  -v "$ORIG":/orig:ro -v "$ZO":/zo:ro -v "$P/motivwahl":/mw:ro -v "$P/zusatz":/zu:ro \
  -v "$P/auftraege":/auf:ro -v "$P/medien":/medien -v "$P/bewertungen.json":/bew.json:ro -v "$TON":/ton.mp3:ro shop-video-renderer:$C \
  python3 -m renderer.medien /zo/liste.json /orig --ziel /medien --nur $S \
  --motivwahl /mw/motivwahl.json --zusatz /zu/zusatzbilder.json --auftraege /auf \
  --bewertungen /bew.json --artikel /zo/artikel --ton /ton.mp3 $STRENG 2>&1 | tee medien.log | grep -E "FEHLER|Hinweis|weggelassen" || true
echo "Medienordner: $(ls medien | wc -l)"
echo "$(date +%T) == Eingang =="
for s in ${S//,/ }; do
  [ -d medien/$s ] || { echo "ohne Medienordner: $s"; continue; }
  [ -d shopbilder/$s ] || { echo "ohne Shopbilder: $s"; continue; }
  mkdir -p jobs/eingang/$s/bilder
  # SKU der Varianten ergänzen (Store API: variations[] ohne sku), damit der Dateiname mit der Nummer beginnt
  python3 - "$ZO/artikel/$s/produkt.json" "$ZO/varianten.json" jobs/eingang/$s/produkt.json <<'PY'
import json, sys
p = json.load(open(sys.argv[1], encoding="utf-8"))
try:
    v = json.load(open(sys.argv[2], encoding="utf-8"))
except OSError:
    v = []
sku = {x["id"]: str(x.get("sku") or "") for x in v if x.get("parent") == p["id"]}
for e in p.get("variations") or []:
    if not e.get("sku") and sku.get(e["id"]):
        e["sku"] = sku[e["id"]]
json.dump(p, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False)
PY
  n=0; for f in $(ls shopbilder/$s/); do
    n=$((n+1)); id=${f%%.*}; cp shopbilder/$s/$f jobs/eingang/$s/bilder/$(printf '%02d' $n)-$id.jpg
  done
  touch jobs/eingang/$s/bereit
done
chmod -R a+rwX jobs
echo "Im Eingang: $(ls jobs/eingang | wc -l)"
echo "$(date +%T) == Rendern (Shop $SHOP) =="
PIN=()
if [ -n "$REEL" ]; then
  sed 's/^aktiv: false/aktiv: true/' "$REPO/pinterest/$SHOP.yml" > pinterest-$SHOP.yml
  grep -q '^aktiv: true' pinterest-$SHOP.yml || { echo "REEL: pinterest/$SHOP.yml ohne Zeile 'aktiv:'"; exit 1; }
  chmod a+r pinterest-$SHOP.yml; PIN=(-v "$P/pinterest-$SHOP.yml":/app/pinterest/$SHOP.yml:ro); echo "mit Reel 9:16 (Pinterest)"
fi
sudo_da
sudo docker run --rm --network none -u 1000:1000 --cpus 3 -v "$P/jobs":/jobs -v "$P/medien":/medien:ro "${PIN[@]}" shop-video-renderer:$C \
  python3 -m renderer.dienst /jobs --shop $SHOP --medien /medien --einmal 2>&1 | tail -150 > render.log
echo "fertig: $(ls jobs/fertig 2>/dev/null | wc -l), fehler: $(ls jobs/fehler 2>/dev/null | wc -l)"
find jobs/fertig -name '*.mp4' -exec sh -c 'cp "$1" videos/ && printf "%s\t%s\n" "$(basename "$1")" "$(basename $(dirname "$1"))" >> videos/slugs.tsv' _ {} \;
for v in videos/*.mp4; do
  [ -f "$v" ] || continue
  f=$(basename "$v" .mp4); s=$(awk -F'\t' -v f="$f.mp4" '$1==f{print $2}' videos/slugs.tsv); s=${s:-$f}
  mkdir -p standbilder/$s; chmod a+rwx standbilder/$s
  sudo_da
  sudo docker run --rm --network none -u 1000:1000 --entrypoint ffmpeg -v "$P/videos":/v:ro -v "$P/standbilder/$s":/o shop-video-renderer:$C \
    -y -loglevel error -i /v/$f.mp4 -vf "fps=1/3.75,scale=480:-1" /o/%d.jpg
done
echo "$(date +%T) == FERTIG: Videos in $P/videos, Standbilder in $P/standbilder =="
