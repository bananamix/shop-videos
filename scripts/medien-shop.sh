#!/bin/bash
# Medienordner für ALLE Artikel eines Shops (zuerst elfenidee, 15.12.2026), als Vorbereitung für den Dienst.
# Wie scripts/probe-shop.sh, aber für alle Artikel mit Originalen und ohne Rendern. Nichts wird veröffentlicht,
# kein Dienst und kein n8n werden angefasst; alles bleibt in ~/sv-medien-<shop> bei adm-cab.
# Aufruf (nach "sudo -v", aus dem Checkout):  IMAGE=shop-video-renderer:<tag> nohup bash scripts/medien-shop.sh <shop> > ~/medien-<shop>.log 2>&1 &
# Lange Läufe in tmux starten (übersteht einen Abbruch der SSH-Verbindung), z. B.:
#   tmux new -s lauf "bash scripts/medien-shop.sh … 2>&1 | tee ~/medien-shop.sh.log; read"   (dort sudo-Passwort eingeben, Strg+B D zum Verlassen)
# Voraussetzungen wie probe-shop.sh: ~/zuordnung-<shop>-neu/liste.json und artikel/<slug>/produkt.json, venv ~/zusatzbilder-lauf/venv.
# NUR_NEU=1: Zusatzbilder und Motivwahl aus dem letzten Lauf behalten, nur Auftraege, Bewertungen und Medienordner neu.
#   Fehlt die Motivwahl (Lauf nach den Zusatzbildern abgebrochen), wird nur sie nachgeholt (15.12.2026).
# Ergebnis: ~/sv-medien-<shop>/medien/<slug>/ (für /opt/stack/shop-video…/medien), medien.log, bericht.txt
SHOP=$1
[ -n "$SHOP" ] || { echo "Aufruf: bash scripts/medien-shop.sh <shop>"; exit 1; }
REPO=$(cd "$(dirname "$0")/.." && pwd)
C=$(git -C "$REPO" rev-parse --short=7 HEAD)
IMAGE=${IMAGE:-shop-video-renderer:$C}
ZO=~/zuordnung-$SHOP-neu
P=~/sv-medien-$SHOP
ORIG=~/eingang-medien/onedrive-originale
[ -f "$ZO/liste.json" ] || { echo "fehlt: $ZO/liste.json"; exit 1; }
sudo docker image inspect "$IMAGE" >/dev/null 2>&1 || { echo "Image $IMAGE fehlt"; exit 1; }
sudo -n true 2>/dev/null || { echo "sudo: Passwort nötig, erst sudo -v ausführen"; exit 1; }
# sudo gilt nur für das Terminal, in dem "sudo -v" lief: reißt die SSH-Verbindung ab, scheitert jeder weitere
# docker-Schritt mit "A terminal is required" (15.12.2026). Deshalb vor jedem Schritt prüfen und sauber abbrechen.
sudo_da() { sudo -n true 2>/dev/null || { echo "$(date +%T) ABBRUCH: sudo-Freigabe weg (SSH-Verbindung abgerissen?). In tmux neu starten, siehe Kopf."; exit 1; }; }
( while true; do sudo -n true 2>/dev/null; sleep 50; done ) & KA=$!
trap 'kill $KA 2>/dev/null' EXIT
mkdir -p "$P" && cd "$P" || exit 1
# Alle Artikel mit Originalen, die öffentlich im Shop stehen (produkt.json aus der Store API; private fehlen dort)
S=$(python3 - "$ZO" <<'PY'
import json, os, sys
zo = sys.argv[1]
liste = json.load(open(f"{zo}/liste.json", encoding="utf-8"))
print(",".join(sorted(s for s in liste["artikel"] if os.path.isfile(f"{zo}/artikel/{s}/produkt.json"))))
PY
)
N=$(echo "$S" | tr ',' '\n' | grep -c .)
echo "$(date +%T) Start $SHOP, Image $IMAGE, $N Artikel"
if [ -n "$NUR_NEU" ]; then
  [ -f zusatz/zusatzbilder.json ] || { echo "NUR_NEU: zusatz/zusatzbilder.json fehlt"; exit 1; }
  rm -rf auftraege medien
else
  rm -rf auftraege zusatz motivwahl medien
fi
mkdir -p auftraege motivwahl medien
for s in ${S//,/ }; do
  echo "grundform: $(sed -n "s/^$s: //p" "$REPO/stil/$SHOP/artikel_grundformen.yml" 2>/dev/null | head -1 | grep . || echo rahmen)" > auftraege/$s.yml
  [ -f "$REPO/auftraege/$SHOP/$s.yml" ] && cat "$REPO/auftraege/$SHOP/$s.yml" >> auftraege/$s.yml
done
chmod -R a+rwX auftraege motivwahl medien
if [ -z "$NUR_NEU" ]; then
  echo "$(date +%T) == Zusatzbilder (dauert am längsten) =="
  (cd "$REPO" && nice -n 10 ~/zusatzbilder-lauf/venv/bin/python -m renderer.zusatzbilder "$ZO/liste.json" "$ORIG" "$ZO/artikel" --ausgabe "$P/zusatz" --cache "$P/shopbilder" --auftraege "$P/auftraege" --nur "$S" --ohne-bogen 2>&1 | grep --line-buffered -v RuntimeWarning > "$P/zusatz.log")
  tail -3 zusatz.log; chmod -R a+rwX zusatz
fi
if [ -z "$NUR_NEU" ] || [ ! -f motivwahl/motivwahl.json ]; then
  echo "$(date +%T) == Motivwahl =="
  sudo_da
  sudo docker run --rm --network none -u 1000:1000 --cpus 3 \
    -v "$ORIG":/orig:ro -v "$ZO":/zo:ro -v "$P/auftraege":/auf:ro -v "$P/motivwahl":/aus "$IMAGE" \
    python3 -m renderer.motivwahl /zo/liste.json /orig --ausgabe /aus --auftraege /auf --nur "$S" --ohne-bogen > motivwahl.log 2>&1
  tail -3 motivwahl.log
fi
echo "$(date +%T) == Bewertungen (öffentliche Store API) =="
python3 - "$REPO/stil/$SHOP/stil.yml" "$P/bewertungen.json" <<'PY'
import json, re, sys, urllib.request
dom = re.search(r"^domain:\s*(\S+)", open(sys.argv[1], encoding="utf-8").read(), re.M).group(1)
alle, n, seiten = [], 1, 1
while n <= seiten:
    url = f"https://{dom}/wp-json/wc/store/v1/products/reviews?per_page=100&page={n}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "medien-shop"}), timeout=60) as r:
        seiten = int(r.headers.get("X-WP-TotalPages") or 1)
        alle += json.load(r)
    n += 1
json.dump(alle, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
print(len(alle), "Bewertungen")
PY
chmod a+r "$P/bewertungen.json"
echo "$(date +%T) == Medienordner =="
STRENG=""; [ "$SHOP" = elfenidee ] && STRENG=--namen-streng      # ZIP mit fremdem Namen: Fehler statt falscher Animation
TON=${TON:-$REPO/ton/probe-02.mp3}
[ -f "$TON" ] || { echo "Ton fehlt: $TON"; exit 1; }
sudo_da
sudo docker run --rm --network none -u 1000:1000 --cpus 3 \
  -v "$ORIG":/orig:ro -v "$ZO":/zo:ro -v "$P/motivwahl":/mw:ro -v "$P/zusatz":/zu:ro \
  -v "$P/auftraege":/auf:ro -v "$P/medien":/medien -v "$P/bewertungen.json":/bew.json:ro -v "$TON":/ton.mp3:ro "$IMAGE" \
  python3 -m renderer.medien /zo/liste.json /orig --ziel /medien --nur "$S" \
  --motivwahl /mw/motivwahl.json --zusatz /zu/zusatzbilder.json --auftraege /auf \
  --bewertungen /bew.json --artikel /zo/artikel --ton /ton.mp3 $STRENG > medien.log 2>&1
{
  echo "Shop $SHOP, Image $IMAGE, $(date '+%d.%m.%Y %T') UTC"
  echo "Artikel: $N, Medienordner: $(ls medien | wc -l)"
  echo "mit Stickdatei: $(ls medien/*/stick.yml 2>/dev/null | wc -l), mit Video: $(ls medien/*/video.mp4 2>/dev/null | wc -l), mit Ton: $(ls medien/*/ton.m4a 2>/dev/null | wc -l), mit Bewertung: $(ls medien/*/bewertung.yml 2>/dev/null | wc -l)"
  echo "Fehler: $(grep -c '^FEHLER' medien.log || true), ausgelassen: $(grep -c 'AUSGELASSEN' medien.log || true)"
  echo "ohne Medienordner:"; for s in ${S//,/ }; do [ -d medien/$s ] || echo "  $s"; done
  echo "Fehler und Auslassungen:"; grep -E '^FEHLER|AUSGELASSEN' medien.log | sed 's/^/  /'
} > bericht.txt
cat bericht.txt | head -40
echo "$(date +%T) == FERTIG: $P/medien, Bericht $P/bericht.txt =="
