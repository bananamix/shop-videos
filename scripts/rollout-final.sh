#!/bin/bash
# Rollout, Schritt 2 (14.12.2026): Medienordner aller 107 Artikel im Endzustand nach ~/sv-final/medien (bei adm-cab).
# Mit Nähmaschinenton (ton/probe-02.mp3 aus dem Checkout), Bewertungs-Zitaten (Store API, öffentlich) und den Aufträgen von
# gnome-set-with-4-designs und wollys-sewing-machine. Motivwahl und Zusatzbilder: Probelauf (~/sv-probe) plus Nachtrag (~/sv-nachtrag).
# Nichts wird veröffentlicht. Danach eine Stichprobe (STICHPROBE=<slug,slug>) mit Prüfbögen in ~/sv-final/bogen.
# Voraussetzung: Checkout ~/zusatzbilder-lauf/repo auf dem Merge-Commit, Image shop-video-renderer:<commit> gebaut, sudo -v.
set -e
( while true; do sudo -n true 2>/dev/null; sleep 50; done ) & KA=$!
trap 'kill $KA 2>/dev/null' EXIT
R=~/zusatzbilder-lauf/repo
F=~/sv-final
STICHPROBE=${STICHPROBE:-birds-in-love,king-of-barbecue,happy-flowers,freshly-hatched-chick,gnome-set-with-4-designs,wollys-sewing-machine}
C=$(git -C $R rev-parse --short=7 HEAD)
sudo docker image inspect shop-video-renderer:$C >/dev/null || { echo "Image shop-video-renderer:$C fehlt"; exit 1; }
[ -f $R/ton/probe-02.mp3 ] || { echo "ton/probe-02.mp3 fehlt im Checkout"; exit 1; }
echo "$(date +%T) Image $C"
S=$(python3 -c "import json,os;d=json.load(open(os.path.expanduser('~/zuordnung-lauf3/liste3.json')));print(','.join(sorted(set(d['artikel'])|{'wollys-sewing-machine'})))")
echo "Artikel: $(echo $S | tr ',' '\n' | wc -l)"
rm -rf $F/auftraege $F/medien $F/jobs $F/bogen $F/bewertungen.json $F/motivwahl.json $F/zusatzbilder.json
mkdir -p $F/auftraege $F/medien $F/jobs/eingang $F/bogen
echo "== 1. Bewertungen aus der Store API =="
python3 - <<'PY'
import json, os, urllib.request
h = os.path.expanduser("~/sv-final"); alle = []; seite = 1
while True:
    r = urllib.request.Request(f"https://elvesideas.com/wp-json/wc/store/v1/products/reviews?per_page=100&page={seite}", headers={"User-Agent": "Mozilla/5.0"})
    teil = json.load(urllib.request.urlopen(r, timeout=60)); alle += teil
    if len(teil) < 100: break
    seite += 1
json.dump(alle, open(f"{h}/bewertungen.json", "w", encoding="utf-8"), ensure_ascii=False)
print(len(alle), "Bewertungen")
PY
echo "== 2. Motivwahl und Zusatzbilder zusammenführen =="
python3 - <<'PY'
import json, os
h = os.path.expanduser("~")
for neu, alt, name in (("sv-nachtrag/motivwahl/motivwahl.json", "sv-probe/motivwahl-alle/motivwahl.json", "motivwahl.json"),
                       ("sv-nachtrag/zusatz/zusatzbilder.json", "sv-probe/zusatz-alle/zusatzbilder.json", "zusatzbilder.json")):
    d = json.load(open(f"{h}/{alt}", encoding="utf-8")); d.update(json.load(open(f"{h}/{neu}", encoding="utf-8")))
    json.dump(d, open(f"{h}/sv-final/{name}", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(name, len(d), "Artikel")
PY
for s in ${S//,/ }; do
  echo "grundform: $(sed -n "s/^$s: //p" $R/stil/elvesideas/artikel_grundformen.yml | head -1 | grep . || echo rahmen)" > $F/auftraege/$s.yml
  if [ -f $R/auftraege/elvesideas/$s.yml ]; then cat $R/auftraege/elvesideas/$s.yml >> $F/auftraege/$s.yml; fi
done
chmod -R a+rwX $F
echo "== 3. Medienordner (mit Ton und Bewertungen) =="
sudo docker run --rm --network none -u 1000:1000 --cpus 3 \
  -v ~/eingang-medien/onedrive-originale:/orig:ro -v ~/zuordnung-lauf3:/zo:ro -v $F:/f:ro -v $R/ton:/ton:ro -v $F/medien:/medien shop-video-renderer:$C \
  python3 -m renderer.medien /zo/liste3.json /orig --ziel /medien --nur $S \
  --motivwahl /f/motivwahl.json --zusatz /f/zusatzbilder.json --auftraege /f/auftraege \
  --bewertungen /f/bewertungen.json --artikel /zo/artikel --ton /ton/probe-02.mp3 2>&1 | tee $F/medien.log | tail -3
echo "Medienordner: $(ls $F/medien | wc -l) (erwartet 107), Fehler: $(grep -c '^FEHLER' $F/medien.log || true)"
echo "mit Video: $(ls $F/medien/*/video.mp4 2>/dev/null | wc -l), mit Ton aus ton2: $(ls $F/medien/*/ton.m4a 2>/dev/null | wc -l), mit Bewertung: $(ls $F/medien/*/bewertung.yml 2>/dev/null | wc -l)"
ls $F/medien/*/bewertung.yml 2>/dev/null | sed 's#.*/medien/##; s#/bewertung.yml##'
echo "== 4. Stichprobe rendern: $STICHPROBE =="
for s in ${STICHPROBE//,/ }; do
  [ -d $F/medien/$s ] || { echo "ohne Medienordner: $s"; continue; }
  mkdir -p $F/jobs/eingang/$s/bilder
  cp ~/zuordnung-lauf3/artikel/$s/produkt.json $F/jobs/eingang/$s/
  n=0; for f in $(ls ~/zusatzbilder-lauf/shopbilder/$s/); do n=$((n+1)); id=${f%%.*}; cp ~/zusatzbilder-lauf/shopbilder/$s/$f $F/jobs/eingang/$s/bilder/$(printf '%02d' $n)-$id.jpg; done
  touch $F/jobs/eingang/$s/bereit
done
chmod -R a+rwX $F
sudo docker run --rm --network none -u 1000:1000 --cpus 3 -v $F/jobs:/jobs -v $F/medien:/medien:ro shop-video-renderer:$C python3 -m renderer.dienst /jobs --medien /medien --einmal 2>&1 | tail -8
echo "fertig: $(ls $F/jobs/fertig 2>/dev/null | wc -l), fehler: $(ls $F/jobs/fehler 2>/dev/null | wc -l)"
for s in $(ls $F/jobs/fertig 2>/dev/null); do
  v=$(ls $F/jobs/fertig/$s/*.mp4 | head -1)
  sudo docker run --rm --network none -u 1000:1000 --entrypoint ffmpeg -v $F/jobs/fertig/$s:/v:ro -v $F/bogen:/o shop-video-renderer:$C -y -loglevel error -i /v/$(basename $v) -vf "fps=1/2.5,scale=200:-1,tile=9x1" -frames:v 1 /o/$s.jpg
done
ls -l $F/bogen
echo "$(date +%T) FERTIG"
