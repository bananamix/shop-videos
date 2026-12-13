#!/bin/bash
# Rollout-Probe (13.12.2026): alle Artikel im Rahmen-Stil rendern, nur in Prüfordnern bei adm-cab (~/sv-probe).
# Nichts wird veröffentlicht: kein Upload, kein n8n. Am Ende liegen Prüfbögen mit je 6 Standbildern je Artikel in pruef-alle/.
# Start (nach "sudo -v"):  nohup nice -n 10 bash scripts/rollout-probe.sh > ~/sv-probe/alle.log 2>&1 &
# Voraussetzung: Image shop-video-renderer:<commit> gebaut (Checkout ~/zusatzbilder-lauf/repo).
# Nachlauf (14.12.2026): NUR_NEU=1 überspringt Zusatzbilder und Motivwahl (zusatz-alle und motivwahl-alle bleiben), baut Medienordner,
# Eingang, Video und Prüfbögen neu und sichert die alten Ordner als videos-alle-vorher-<Uhrzeit> und pruef-alle-vorher-<Uhrzeit>.
# ZUSATZ_NEU=<slug,slug>: nur mit NUR_NEU; bewertet die Zusatzfotos dieser Artikel neu (nach Änderung von ohne_zusatz) und
# trägt sie in zusatz-alle/zusatzbilder.json ein (Kontaktbogen: zusatz-neu/bogen/).
# NUR_BOEGEN=1 erzeugt nur die Prüfbögen aus videos-alle/ neu (braucht gültiges sudo, vorher sudo -v).
# videos-alle/ trägt die Dateinamen wie im Shop (beginnen mit der SKU); videos-alle/slugs.tsv ordnet Datei und Artikel zu.
# TON=<Pfad der Aufnahme unter ~/eingang-medien/onedrive-originale> legt für Artikel ohne eigenen Ton ton.m4a an (renderer.medien --ton).
cd ~/sv-probe || exit 1
( while true; do sudo -n true 2>/dev/null; sleep 50; done ) & KA=$!
trap 'kill $KA 2>/dev/null' EXIT
C=$(git -C ~/zusatzbilder-lauf/repo rev-parse --short=7 HEAD)
S=$(python3 -c "import json,os;d=json.load(open(os.path.expanduser('~/zuordnung-lauf3/liste3.json')));print(','.join(sorted(d['artikel'])))")
boegen() {
echo "$(date +%T) == Prüfbögen =="
sudo -n true 2>/dev/null || { echo "sudo: Passwort nötig, erst sudo -v ausführen"; exit 1; }
rm -rf pruef-alle; mkdir -p pruef-alle/fr && chmod -R a+rwX pruef-alle
for v in videos-alle/*.mp4; do
  f=$(basename $v .mp4); s=$(awk -F'\t' -v f="$f.mp4" '$1==f{print $2}' videos-alle/slugs.tsv 2>/dev/null); s=${s:-$f}
  mkdir -p pruef-alle/fr/$s; chmod a+rwx pruef-alle/fr/$s
  sudo docker run --rm --network none -u 1000:1000 --entrypoint ffmpeg -v ~/sv-probe/videos-alle:/v:ro -v ~/sv-probe/pruef-alle/fr/$s:/o shop-video-renderer:$C \
    -y -loglevel error -i /v/$f.mp4 -vf "fps=1/3.75,scale=240:-1" /o/%d.jpg
done
~/zusatzbilder-lauf/venv/bin/python - <<'PY'
import glob, os, yaml
from PIL import Image, ImageDraw, ImageFont
h = os.path.expanduser("~/sv-probe")
slugs = sorted(os.listdir(f"{h}/pruef-alle/fr"))
datei = {}
try:
    for z in open(f"{h}/videos-alle/slugs.tsv"):
        a, b = z.rstrip("\n").split("\t")
        datei[b] = a.removesuffix("-machine-embroidery-design.mp4")
except OSError:
    pass
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
k, kopf, je = 240, 34, 10
for teil in range(0, len(slugs), je):
    gruppe = slugs[teil:teil + je]
    bogen = Image.new("RGB", (6 * k, len(gruppe) * (k + kopf)), "white")
    d = ImageDraw.Draw(bogen)
    for r, s in enumerate(gruppe):
        y = r * (k + kopf)
        try:
            y0 = yaml.safe_load(open(f"{h}/medien-alle/{s}/stick.yml")) or {}
        except Exception:
            y0 = {}
        video = "Video" if os.path.exists(f"{h}/medien-alle/{s}/video.mp4") else "Kamerafahrt"
        zus = len(glob.glob(f"{h}/medien-alle/{s}/zusatz/*"))
        d.text((6, y + 4), f"{teil + r + 1}  {datei.get(s, s)}   Drehung {y0.get('drehen')}  {video}  Zusatz {zus}", fill="black", font=f)
        for i, p in enumerate(sorted(glob.glob(f"{h}/pruef-alle/fr/{s}/*.jpg"))[:6]):
            b = Image.open(p).convert("RGB"); b.thumbnail((k - 2, k - 2))
            bogen.paste(b, (i * k + 1, y + kopf))
    bogen.save(f"{h}/pruef-alle/bogen-{teil // je + 1:02d}.jpg", quality=80)
print("Bögen:", len(range(0, len(slugs), je)))
PY
}
[ -n "$NUR_BOEGEN" ] && { cd ~/sv-probe && boegen; echo "$(date +%T) == BÖGEN FERTIG =="; exit 0; }
echo "$(date +%T) Start, Image $C, $(echo $S | tr ',' '\n' | wc -l) Artikel"
if [ -n "$NUR_NEU" ]; then
  [ -d zusatz-alle ] && [ -d motivwahl-alle ] || { echo "NUR_NEU: zusatz-alle und motivwahl-alle fehlen"; exit 1; }
  Z=$(date +%H%M)
  [ -d videos-alle ] && mv videos-alle videos-alle-vorher-$Z
  [ -d pruef-alle ] && mv pruef-alle pruef-alle-vorher-$Z
  rm -rf auftraege-alle medien-alle jobs-alle
  mkdir -p auftraege-alle medien-alle jobs-alle/eingang videos-alle pruef-alle
else
  rm -rf auftraege-alle zusatz-alle motivwahl-alle medien-alle jobs-alle videos-alle pruef-alle
  mkdir -p auftraege-alle motivwahl-alle medien-alle jobs-alle/eingang videos-alle pruef-alle
fi
TONOPT=""
if [ -n "$TON" ]; then
  [ -f ~/eingang-medien/onedrive-originale/"$TON" ] || { echo "TON: Datei nicht gefunden: $TON"; exit 1; }
  TONOPT="--ton /orig/$TON"
  echo "Nähmaschinenton aus: $TON"
fi
for s in ${S//,/ }; do
  # Grundform je Artikel aus stil/elvesideas/artikel_grundformen.yml (Vorschlag 13.12.2026), Rückfall: rahmen; ein Eintrag im Auftrag gilt danach
  echo "grundform: $(sed -n "s/^$s: //p" ~/zusatzbilder-lauf/repo/stil/elvesideas/artikel_grundformen.yml | head -1 | grep . || echo rahmen)" > auftraege-alle/$s.yml
  if [ -f ~/zusatzbilder-lauf/repo/auftraege/elvesideas/$s.yml ]; then cat ~/zusatzbilder-lauf/repo/auftraege/elvesideas/$s.yml >> auftraege-alle/$s.yml; fi
done
chmod -R a+rwX auftraege-alle motivwahl-alle medien-alle jobs-alle
if [ -z "$NUR_NEU" ]; then
echo "$(date +%T) == Zusatzbilder (Fortschritt: zusatz-alle.log) =="
(cd ~/zusatzbilder-lauf/repo && nice -n 10 ../venv/bin/python -m renderer.zusatzbilder ~/zuordnung-lauf3/liste3.json ~/eingang-medien/onedrive-originale ~/zuordnung-lauf3/artikel --ausgabe ~/sv-probe/zusatz-alle --cache ~/zusatzbilder-lauf/shopbilder --auftraege auftraege/elvesideas --nur "$S" 2>&1 | grep --line-buffered -v RuntimeWarning > ~/sv-probe/zusatz-alle.log)
tail -3 zusatz-alle.log
chmod -R a+rwX zusatz-alle
echo "$(date +%T) == Motivwahl =="
sudo docker run --rm --network none -u 1000:1000 --cpus 3 \
  -v ~/eingang-medien/onedrive-originale:/orig:ro -v ~/zuordnung-lauf3:/zo:ro \
  -v ~/sv-probe/auftraege-alle:/auf:ro -v ~/sv-probe/motivwahl-alle:/aus shop-video-renderer:$C \
  python3 -m renderer.motivwahl /zo/liste3.json /orig --ausgabe /aus --auftraege /auf --nur $S 2>&1 | tail -5
fi
if [ -n "$NUR_NEU" ] && [ -n "$ZUSATZ_NEU" ]; then
echo "$(date +%T) == Zusatzbilder neu: $ZUSATZ_NEU =="
rm -rf zusatz-neu
(cd ~/zusatzbilder-lauf/repo && nice -n 10 ../venv/bin/python -m renderer.zusatzbilder ~/zuordnung-lauf3/liste3.json ~/eingang-medien/onedrive-originale ~/zuordnung-lauf3/artikel --ausgabe ~/sv-probe/zusatz-neu --cache ~/zusatzbilder-lauf/shopbilder --auftraege auftraege/elvesideas --nur "$ZUSATZ_NEU" 2>&1 | grep --line-buffered -v RuntimeWarning | tail -5)
python3 - <<'PY'
import json, os
h = os.path.expanduser("~/sv-probe")
alt = json.load(open(f"{h}/zusatz-alle/zusatzbilder.json", encoding="utf-8"))
neu = json.load(open(f"{h}/zusatz-neu/zusatzbilder.json", encoding="utf-8"))
alt.update(neu)
json.dump(alt, open(f"{h}/zusatz-alle/zusatzbilder.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for slug, v in neu.items():
    print(f"Zusatz {slug}: {v.get('zusatz', v.get('fehler'))}")
PY
chmod -R a+rwX zusatz-alle zusatz-neu
fi
echo "$(date +%T) == Medienordner =="
sudo docker run --rm --network none -u 1000:1000 --cpus 3 \
  -v ~/eingang-medien/onedrive-originale:/orig:ro -v ~/zuordnung-lauf3:/zo:ro \
  -v ~/sv-probe/motivwahl-alle:/mw:ro -v ~/sv-probe/zusatz-alle:/zu:ro \
  -v ~/sv-probe/auftraege-alle:/auf:ro -v ~/sv-probe/medien-alle:/medien shop-video-renderer:$C \
  python3 -m renderer.medien /zo/liste3.json /orig --ziel /medien --nur $S \
  --motivwahl /mw/motivwahl.json --zusatz /zu/zusatzbilder.json --auftraege /auf $TONOPT 2>&1 | tee medien-alle.log | tail -3
echo "Medienordner: $(ls medien-alle | wc -l)"
echo "$(date +%T) == Eingang =="
for s in ${S//,/ }; do
  [ -d medien-alle/$s ] || { echo "ohne Medienordner: $s"; continue; }
  [ -d ~/zusatzbilder-lauf/shopbilder/$s ] || { echo "ohne Shopbilder: $s"; continue; }
  mkdir -p jobs-alle/eingang/$s/bilder
  cp ~/zuordnung-lauf3/artikel/$s/produkt.json jobs-alle/eingang/$s/
  n=0; for f in $(ls ~/zusatzbilder-lauf/shopbilder/$s/); do
    n=$((n+1)); id=${f%%.*}; cp ~/zusatzbilder-lauf/shopbilder/$s/$f jobs-alle/eingang/$s/bilder/$(printf '%02d' $n)-$id.jpg
  done
  touch jobs-alle/eingang/$s/bereit
done
chmod -R a+rwX jobs-alle
echo "Im Eingang: $(ls jobs-alle/eingang | wc -l)"
echo "$(date +%T) == Rendern =="
sudo docker run --rm --network none -u 1000:1000 --cpus 3 -v ~/sv-probe/jobs-alle:/jobs -v ~/sv-probe/medien-alle:/medien:ro shop-video-renderer:$C \
  python3 -m renderer.dienst /jobs --medien /medien --einmal 2>&1 | tail -150 > render-alle.log
echo "fertig: $(ls jobs-alle/fertig 2>/dev/null | wc -l), fehler: $(ls jobs-alle/fehler 2>/dev/null | wc -l)"
# Dateiname wie im Shop (beginnt mit der SKU); slugs.tsv ordnet Datei und Artikel zu
find jobs-alle/fertig -name '*.mp4' -exec sh -c 'cp "$1" videos-alle/ && printf "%s\t%s\n" "$(basename "$1")" "$(basename $(dirname "$1"))" >> videos-alle/slugs.tsv' _ {} \;
boegen
echo "$(date +%T) == ALLES FERTIG =="
