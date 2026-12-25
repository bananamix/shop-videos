"""Renderer-Dienst für den Server (Phase 4): arbeitet Aufträge im Verzeichnis jobs/ ab.

Aufruf (im Container): python -m renderer.dienst /jobs [--shop elvesideas] [--stapel 30] [--einmal]

Der Dienst hat kein Netz und keine Zugangsdaten. n8n holt Daten und Bilder und lädt die Videos hoch;
beide tauschen nur Dateien in jobs/ aus:

  katalog/katalog.json   n8n: alle Produkte aus der öffentlichen Store API (Liste)
  auftraege.json         Dienst: welche Produkte neu gerendert werden (höchstens --stapel), mit Bild-URLs
  eingang/<slug>/        n8n: produkt.json, bilder/<nn>-<bild-id>.<endung>, zuletzt die leere Datei "bereit"
  fertig/<slug>/         Dienst: Video, Poster, seo.json, ergebnis.json
  fehler/<slug>/         Dienst: ergebnis.json mit Fehlermeldung (nach 14 Tagen gelöscht)
  fertig/<slug>/hochgeladen.json  n8n: nach erfolgreichem Upload und Aufruf des Endpunkts
  stand.json             Dienst: Fingerabdruck je Produkt-ID des zuletzt hochgeladenen Videos

Optional (--medien /medien, schreibgeschützt): je Artikel ein Ordner mit Stickdatei und Zusatzfotos (renderer.medien).
Solche Artikel entstehen im neuen Stil mit Sticksimulation. Mit --nur-medien beauftragt der Abgleich ausschließlich
sie; alle übrigen Artikel bleiben unverändert, auch wenn sich Vorlagen oder Stil seit ihrem Video geändert haben.

Neu gerendert wird ein Produkt, wenn sich sein Fingerabdruck ändert: Name, Texte, Tags, Kategorien,
Attribute, Bild-IDs, Vorlagen und Stil des Shops, auftrag.yml und RENDER_STAND.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import sys
import time
import traceback
from pathlib import Path

import yaml

from .daten import Produkt
from .render import WURZEL, verarbeiten
from .vorlagen import VorlagenFehler

# Erhöhen, wenn sich das Aussehen aller Videos ändern soll (z. B. neuer Schnitt in clip.py).
RENDER_STAND = "2026-12-25"
REEL_STAND = "2026-12-23"   # nur Reel (Pinterest): ändern, wenn alle Reels neu sollen; die Galerie bleibt davon unberührt
FEHLER_AUFBEWAHREN = dt.timedelta(days=14)
EINGANG_AUFBEWAHREN = dt.timedelta(hours=12)  # angelegt, aber nie "bereit" geworden
FORMATE = ("galerie",)  # Reel nur mit aktiver Pinterest- oder Facebook-Einstellung (pinterest/, facebook/<shop>.yml)


# --- Pinterest (Phase 6) ---------------------------------------------------------
def pinterest_einstellung(shop: str) -> dict:
    """pinterest/<shop>.yml: aktiv, standard_board, boards (Kategorie -> Boardname). Leer = aus."""
    f = WURZEL / "pinterest" / f"{shop}.yml"
    return (yaml.safe_load(f.read_text(encoding="utf-8")) or {}) if f.exists() else {}


def pinterest_aktiv(shop: str) -> bool:
    return bool(pinterest_einstellung(shop).get("aktiv"))


def _kategorie_schluessel(name: str) -> str:
    """Vergleichsform: Kleinschreibung, Gedankenstrich wie Bindestrich (Store API liefert „-“, die Kategorieliste „–“)."""
    return " ".join(str(name).replace("\u2013", "-").replace("\u2014", "-").lower().split())


def board_waehlen(kategorien: list[str], einstellung: dict, slug: str = "", tags: list[str] | tuple = ()) -> str:
    """Boardname: zuerst `artikel` (Slug -> Board, einzeln festgelegt), dann die erste Zeile in `boards`, deren Kategorie
    der Artikel hat, sonst standard_board (kann leer sein).

    `boards_aus_tags: true` in pinterest/<shop>.yml: Die Schlüssel in `boards` gelten auch für die Tags des Artikels
    (elvesideas hat nur drei Kategorien, die Themen stehen in den Tags). Ohne die Einstellung zählen nur Kategorien,
    damit sich bei elfenidee kein Board und kein Fingerabdruck ändert.

    Maßgeblich ist die Reihenfolge in pinterest/<shop>.yml (Vorrang, z. B. Weihnachten vor Tiere), nicht die Reihenfolge
    der Kategorien am Artikel: die ist zufällig.
    """
    einzeln = (einstellung.get("artikel") or {}).get(slug) if slug else None
    if einzeln:
        return str(einzeln)
    vorhanden = {_kategorie_schluessel(k) for k in kategorien}
    if einstellung.get("boards_aus_tags"):
        vorhanden |= {_kategorie_schluessel(t) for t in tags}
    for kategorie, board in (einstellung.get("boards") or {}).items():
        if _kategorie_schluessel(kategorie) in vorhanden:
            return str(board)
    return str(einstellung.get("standard_board") or "")


def pin_ausgeschlossen(slug: str, einstellung: dict) -> bool:
    """`ohne:` in pinterest/<shop>.yml: Artikel ohne Pin (z. B. schwacher Umsatz, Größen-Duplikat; Clemens 19.12.2026)."""
    return slug in set(einstellung.get("ohne") or [])


def pinterest_fuer_artikel(daten: dict, einstellung: dict) -> dict | None:
    """Was von der Pinterest-Einstellung in Video und pin.json dieses Artikels eingeht (für den Fingerabdruck).

    Nur der eigene Teil: ein anderes Board oder ein Ausschluss anderer Artikel rendert diesen Artikel nicht neu.
    """
    if not einstellung.get("aktiv"):
        return None
    slug = daten.get("slug", "")
    if pin_ausgeschlossen(slug, einstellung):
        return {"reel": False}
    kategorien = [html.unescape(k.get("name", "")) for k in daten.get("categories", [])]
    tags = [html.unescape(t.get("name", "")) for t in daten.get("tags", [])]
    return {"reel": True, "board": board_waehlen(kategorien, einstellung, slug, tags)}


PIN_TEXTFELDER = ("titel", "beschreibung", "alt_text")


def pin_texte(shop: str) -> dict:
    """pinterest/texte/<shop>.yml: eigene Pin-Texte je Slug (titel, beschreibung, alt_text), Vorrang vor seo.pinterest.

    Nicht im Fingerabdruck: Textänderungen brauchen kein neues Video, `entwuerfe_auffrischen` schreibt sie in die Entwürfe."""
    f = WURZEL / "pinterest" / "texte" / f"{shop}.yml"
    daten = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}) if f.exists() else {}
    return {str(slug): {k: str(v).strip() for k, v in (t or {}).items() if k in PIN_TEXTFELDER and str(v or "").strip()}
            for slug, t in daten.items()}


SAISON_TAG = re.compile(r"^(\d\d-\d\d|ostern[+-]\d{1,3})$")


def _saison_pruefen(name: str, fenster: dict | None, anzeigename: str) -> dict:
    von, bis = str((fenster or {}).get("von", "")), str((fenster or {}).get("bis", ""))
    if not (SAISON_TAG.match(von) and SAISON_TAG.match(bis)):
        raise ValueError(f"saisons: {name}: von/bis als MM-TT oder ostern-TAGE, nicht {von!r}/{bis!r}")
    return {"name": anzeigename, "von": von, "bis": bis}


def saison_fuer_board(board: str, einstellung: dict) -> dict | None:
    """Zeitfenster aus `saisons` in pinterest/<shop>.yml ({von, bis} als MM-TT oder ostern±Tage); None = ganzjährig.

    Gerechnet wird erst in n8n („Pin wählen“, Datum des Posttags); hier nur nachschlagen und prüfen."""
    for name, fenster in (einstellung.get("saisons") or {}).items():
        if board and _kategorie_schluessel(name) == _kategorie_schluessel(board):
            return _saison_pruefen(name, fenster, board)
    return None


def saison_fuer(slug: str, board: str, einstellung: dict) -> dict | None:
    """Saison eines Artikels: zuerst `saison_artikel` (Slug -> {name, von, bis}, z. B. Glücksschwein zu Silvester),
    sonst die Saison seines Boards."""
    eigene = (einstellung.get("saison_artikel") or {}).get(slug)
    if eigene:
        return _saison_pruefen(slug, eigene, str(eigene.get("name") or slug))
    return saison_fuer_board(board, einstellung)


def pin_bauen(seo: dict, produkt: Produkt, einstellung: dict, texte: dict | None = None) -> dict | None:
    """Inhalt von pin.json; None, wenn Reel oder Pin-Texte fehlen. Veröffentlicht wird nichts (n8n nach Freigabe).

    `texte`: Ergebnis von pin_texte(shop); eigene Texte ersetzen die automatischen feldweise."""
    if pin_ausgeschlossen(produkt.slug, einstellung):
        return None
    reel = seo.get("dateien", {}).get("reel", {})
    pin = {**(seo.get("pinterest") or {}), **(texte or {}).get(produkt.slug, {})}
    if not (reel.get("video") and reel.get("poster") and pin.get("titel") and pin.get("link")):
        return None
    board = board_waehlen(produkt.kategorien, einstellung, produkt.slug, produkt.tags)
    return {"slug": produkt.slug, "produkt_id": produkt.id, "titel": pin["titel"], "beschreibung": pin["beschreibung"],
            "alt_text": pin.get("alt_text", ""), "link": pin["link"], "video": reel["video"], "poster": reel["poster"],
            "board": board, "saison": saison_fuer(produkt.slug, board, einstellung)}


# --- Facebook (Phase 7) ----------------------------------------------------------
def facebook_einstellung(shop: str) -> dict:
    """facebook/<shop>.yml: aktiv, ohne (Slugs ohne Post). Leer = aus."""
    f = WURZEL / "facebook" / f"{shop}.yml"
    return (yaml.safe_load(f.read_text(encoding="utf-8")) or {}) if f.exists() else {}


def facebook_aktiv(shop: str) -> bool:
    return bool(facebook_einstellung(shop).get("aktiv"))


def facebook_fuer_artikel(slug: str, einstellung: dict) -> bool:
    return bool(einstellung.get("aktiv")) and slug not in set(einstellung.get("ohne") or [])


def facebook_bauen(seo: dict, produkt: Produkt, einstellung: dict) -> dict | None:
    """Inhalt von post.json; None, wenn Reel oder Caption fehlen. Veröffentlicht wird nichts (n8n nach Freigabe)."""
    if not facebook_fuer_artikel(produkt.slug, einstellung):
        return None
    reel = seo.get("dateien", {}).get("reel", {})
    text = seo.get("facebook") or {}
    if not (reel.get("video") and reel.get("poster") and text.get("text") and text.get("link")):
        return None
    return {"slug": produkt.slug, "produkt_id": produkt.id, "text": text["text"], "link": text["link"],
            "video": reel["video"], "poster": reel["poster"]}


# Je Plattform: Ordner unter jobs/ und Beschreibungsdatei des Entwurfs
PLATTFORMEN = {"pinterest": ("Pinterest", "pin.json"), "facebook": ("Facebook", "post.json")}


def entwurf_ablegen(jobs: Path, plattform: str, quelle: Path, inhalt: dict) -> None:
    """Reel, Poster und Beschreibung nach jobs/<plattform>/entwurf/<slug>/ (ersetzt einen älteren Entwurf)."""
    ziel = jobs / plattform / "entwurf" / quelle.name
    shutil.rmtree(ziel, ignore_errors=True)
    ziel.mkdir(parents=True)
    for name in (inhalt["video"], inhalt["poster"]):
        shutil.copy2(quelle / name, ziel / name)
    schreibe_json(ziel / PLATTFORMEN[plattform][1], inhalt)


# --- Hilfen ------------------------------------------------------------------
def lies_json(pfad: Path, standard):
    try:
        return json.loads(Path(pfad).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return standard


def schreibe_json(pfad: Path, daten) -> None:
    """Atomar schreiben (erst .tmp, dann umbenennen), damit n8n nie eine halbe Datei liest."""
    pfad = Path(pfad)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    tmp = pfad.with_name(pfad.name + ".tmp")
    tmp.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, pfad)


def jetzt() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def auftrag_im_repo(shop: str, slug: str) -> dict:
    """Einstellungen je Artikel aus dem Repo: auftraege/<shop>/<slug>.yml (wie auftrag.yml)."""
    f = WURZEL / "auftraege" / shop / f"{slug}.yml"
    return yaml.safe_load(f.read_text(encoding="utf-8")) or {} if f.exists() else {}


def vorlagen_hash(shop: str) -> str:
    h = hashlib.sha256()
    for ordner in (WURZEL / "vorlagen" / shop, WURZEL / "stil" / shop):
        for f in sorted(p for p in ordner.rglob("*") if p.is_file()):
            h.update(f.relative_to(WURZEL).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()


# Der Shop-Editor (UX Builder) setzt bei jedem Abruf neue Zufallszahlen in id-Attribute und CSS-Selektoren
# (id="banner-725760437", #text-box-963850955). Sie dürfen den Fingerabdruck nicht ändern, sonst wird der
# Artikel jede Nacht neu beauftragt.
_FLUECHTIGE_ID = re.compile(r"""(["'#])([a-z][a-z-]*)-\d{6,}\b""")


def _ohne_zufalls_ids(text: str | None) -> str | None:
    return _FLUECHTIGE_ID.sub(r"\1\2-#", text) if text else text


def medien_hash(medien: Path | None, slug: str) -> str | None:
    """Prüfsumme des Medienordners eines Artikels (Pfade und Inhalte); None ohne Ordner."""
    ordner = medien / slug if medien is not None else None
    if ordner is None or not ordner.is_dir():
        return None
    h = hashlib.sha256()
    for f in sorted(p for p in ordner.rglob("*") if p.is_file()):
        h.update(f.relative_to(ordner).as_posix().encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def fingerabdruck(daten: dict, shop: str, v_hash: str | None = None, m_hash: str | None = None) -> str:
    """Nur Felder, die ins Video oder seine SEO-Angaben eingehen; Preise, Bestand usw. bleiben außen vor."""
    relevant = {
        "name": daten.get("name"),
        "slug": daten.get("slug"),
        "permalink": daten.get("permalink"),
        "description": _ohne_zufalls_ids(daten.get("description")),
        "short_description": _ohne_zufalls_ids(daten.get("short_description")),
        "tags": sorted(t.get("name", "") for t in daten.get("tags", [])),
        "categories": sorted(k.get("name", "") for k in daten.get("categories", [])),
        "attributes": [[a.get("name"), [t.get("name") for t in a.get("terms", [])]] for a in daten.get("attributes", [])],
        "images": [b.get("id") for b in daten.get("images", [])],
        "auftrag": auftrag_im_repo(shop, daten.get("slug", "")),
        "vorlagen": v_hash if v_hash is not None else vorlagen_hash(shop),
        "stand": RENDER_STAND,
    }
    if m_hash is not None:      # nur mit Medien im Fingerabdruck: alle anderen Artikel behalten ihren bisherigen Wert
        relevant["medien"] = m_hash
    return hashlib.sha256(json.dumps(relevant, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


def pin_fingerabdruck(daten: dict, shop: str, fp: str) -> str | None:
    """Fingerabdruck des Reels (Pinterest, Facebook), getrennt von dem der Galerie (Clemens 21.12.2026: die Galerie-Videos sind
    schon im Shop, für Pinterest nur die Reels neu machen). None, wenn der Artikel kein Reel bekommt (beides aus
    oder `ohne:`). Facebook geht nur ein, wenn es für den Artikel aktiv ist: sonst bleibt der Wert wie vorher. Geht ein: der Galerie-Fingerabdruck `fp` (Produkt, Bilder, Medien, Vorlagen), der eigene Teil der
    Pinterest-Einstellung (Board) und REEL_STAND. Pin-Texte und Saison nicht: die frischt der Dienst in den Entwürfen auf."""
    pin = pinterest_fuer_artikel(daten, pinterest_einstellung(shop))
    fb = facebook_fuer_artikel(daten.get("slug", ""), facebook_einstellung(shop))
    if not (pin and pin.get("reel")) and not fb:
        return None
    teile = {"galerie": fp, "pinterest": pin, "stand": REEL_STAND}
    if fb:
        teile["facebook"] = True
    roh = json.dumps(teile, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(roh.encode()).hexdigest()[:20]


def nur_reel_noetig(stand: dict, pid: str, fp: str, pfp: str | None) -> bool:
    """Galerie unverändert im Shop, nur das Reel fehlt oder ist veraltet."""
    alt = stand.get(pid, {})
    return pfp is not None and alt.get("fingerabdruck") == fp and alt.get("pin_fingerabdruck") != pfp


# --- 1. Abgleich: Katalog -> Aufträge ------------------------------------------
def abgleich(jobs: Path, shop: str, stapel: int, medien: Path | None = None, nur_medien: bool = False) -> dict | None:
    """Liest katalog/katalog.json, schreibt auftraege.json. None, wenn kein neuer Katalog da ist."""
    katalog_datei = jobs / "katalog" / "katalog.json"
    ziel = jobs / "auftraege.json"
    if not katalog_datei.exists():
        return None
    if ziel.exists() and ziel.stat().st_mtime >= katalog_datei.stat().st_mtime:
        return None  # schon abgeglichen
    katalog = lies_json(katalog_datei, [])
    stand = lies_json(jobs / "stand.json", {})
    v_hash = vorlagen_hash(shop)
    in_arbeit = {p.parent.name for p in (jobs / "eingang").glob("*/bereit")} | (
        {p.name for p in (jobs / "fertig").iterdir()} if (jobs / "fertig").exists() else set())
    offen, uebersprungen = [], []
    for d in sorted(katalog, key=lambda d: d.get("id", 0)):
        slug, pid = d.get("slug", ""), str(d.get("id"))
        if auftrag_im_repo(shop, slug).get("video") is False:
            uebersprungen.append({"id": d.get("id"), "slug": slug, "grund": "video: false"})
            continue
        if not d.get("images"):
            uebersprungen.append({"id": d.get("id"), "slug": slug, "grund": "keine Bilder"})
            continue
        m_hash = medien_hash(medien, slug)
        if nur_medien and m_hash is None:
            uebersprungen.append({"id": d.get("id"), "slug": slug, "grund": "keine Medien (--nur-medien)"})
            continue
        fp = fingerabdruck(d, shop, v_hash, m_hash)
        pfp = pin_fingerabdruck(d, shop, fp)
        nur_reel = nur_reel_noetig(stand, pid, fp, pfp)
        if (stand.get(pid, {}).get("fingerabdruck") == fp and not nur_reel) or slug in in_arbeit:
            continue
        alt_fehler = lies_json(jobs / "fehler" / slug / "ergebnis.json", {})
        if alt_fehler.get("fingerabdruck") == fp and (not nur_reel or alt_fehler.get("pin_fingerabdruck") == pfp):
            uebersprungen.append({"id": d.get("id"), "slug": slug, "grund": "Fehler beim letzten Rendern"})
            continue  # erst nach einer Änderung (oder nach 14 Tagen) wieder versuchen
        bilder, gesehen = [], set()
        for b in d["images"]:
            if b["id"] in gesehen:
                continue
            gesehen.add(b["id"])
            bilder.append({"id": b["id"], "url": b.get("src", ""), "datei": f"{len(bilder) + 1:02d}-{b['id']}"})
        auftrag = {"id": d["id"], "slug": slug, "fingerabdruck": fp, "bilder": bilder}
        if nur_reel:
            auftrag["nur_reel"] = True     # nur zur Info; der Dienst entscheidet beim Rendern selbst (stand.json)
        offen.append(auftrag)
    katalog_zeit = dt.datetime.fromtimestamp(katalog_datei.stat().st_mtime, dt.timezone.utc).replace(microsecond=0)
    for a in offen[:stapel]:  # n8n kann keine Ordner anlegen
        (jobs / "eingang" / a["slug"] / "bilder").mkdir(parents=True, exist_ok=True)
    ergebnis = {"erstellt": jetzt(), "katalog_zeit": katalog_zeit.isoformat(), "katalog": len(katalog), "offen_gesamt": len(offen),
                "auftraege": offen[:stapel], "uebersprungen": uebersprungen}
    schreibe_json(ziel, ergebnis)
    return ergebnis


# --- 2. Rendern: eingang -> fertig / fehler -------------------------------------
def rendern(jobs: Path, shop: str, datum: dt.date | None = None, medien: Path | None = None) -> list[str]:
    eingang = jobs / "eingang"
    if not eingang.exists():
        return []
    meldungen = []
    for ordner in sorted(p for p in eingang.iterdir() if p.is_dir() and (p / "bereit").exists()):
        slug = ordner.name
        start = time.time()
        ergebnis = {"slug": slug, "zeit": jetzt()}
        try:
            daten = lies_json(ordner / "produkt.json", None)
            if daten is None:
                raise VorlagenFehler("produkt.json fehlt")
            fp = ergebnis["fingerabdruck"] = fingerabdruck(daten, shop, None, medien_hash(medien, slug))
            pfp = pin_fingerabdruck(daten, shop, fp)
            if pfp is not None:
                ergebnis["pin_fingerabdruck"] = pfp
            stand = lies_json(jobs / "stand.json", {})
            nur_reel = nur_reel_noetig(stand, str(daten.get("id")), fp, pfp)
            produkt = Produkt.aus_store_api(daten)
            if produkt.slug != slug:
                raise VorlagenFehler(f"Ordner {slug} passt nicht zum Produkt {produkt.slug}")
            if not (ordner / "auftrag.yml").exists():
                vorgabe = auftrag_im_repo(shop, slug)
                if vorgabe:
                    (ordner / "auftrag.yml").write_text(yaml.safe_dump(vorgabe, allow_unicode=True), encoding="utf-8")
            arbeit = jobs / "arbeit"
            arbeit.mkdir(exist_ok=True)
            for alt in (arbeit / slug, jobs / "fertig" / slug, jobs / "fehler" / slug):
                shutil.rmtree(alt, ignore_errors=True)
            einstellung = pinterest_einstellung(shop)
            fb_einstellung = facebook_einstellung(shop)
            mit_pin = bool((pinterest_fuer_artikel(daten, einstellung) or {}).get("reel"))
            mit_fb = facebook_fuer_artikel(slug, fb_einstellung)
            mit_reel = pfp is not None
            if nur_reel:            # Galerie ist im Shop: nur das Reel, direkt in die Entwürfe, kein Upload
                formate = ("reel",)
            else:
                formate = FORMATE + ("reel",) if mit_reel else FORMATE
            m = verarbeiten(ordner, shop, datum or dt.date.today(), arbeit, formate,
                            medien / slug if medien is not None else None)
            seo = lies_json(arbeit / slug / "seo.json", {})
            entwuerfe = {}
            if mit_reel:
                if mit_pin:
                    entwuerfe["pinterest"] = pin_bauen(seo, produkt, einstellung, pin_texte(shop))
                if mit_fb:
                    entwuerfe["facebook"] = facebook_bauen(seo, produkt, fb_einstellung)
                fehlt = [PLATTFORMEN[n][0] for n, v in entwuerfe.items() if v is None]
                if fehlt:
                    raise VorlagenFehler("; ".join(m) or f"Reel oder Texte fehlen ({', '.join(fehlt)})")
            if nur_reel:
                for plattform, inhalt in entwuerfe.items():
                    entwurf_ablegen(jobs, plattform, arbeit / slug, inhalt)
                stand = lies_json(jobs / "stand.json", {})
                stand.setdefault(str(produkt.id), {})["pin_fingerabdruck"] = pfp
                schreibe_json(jobs / "stand.json", stand)
                namen = ", ".join(PLATTFORMEN[n][0] for n in entwuerfe)
                meldungen.append(f"REEL   {slug} ({round(time.time() - start, 1)} s, nur {namen}-Entwurf)")
                continue
            galerie = seo.get("dateien", {}).get("galerie", {})
            if not galerie.get("video"):
                raise VorlagenFehler("; ".join(m) or "kein Video erzeugt")
            ergebnis.update({
                "status": "ok", "produkt_id": produkt.id,
                "video": galerie.get("video"), "poster": galerie.get("poster"),
                "titel": seo.get("titel"), "beschreibung": seo.get("beschreibung"), "alt_poster": seo.get("alt_poster"),
                "sekunden": round(time.time() - start, 1), "meldungen": m,
            })
            for plattform, inhalt in entwuerfe.items():
                schreibe_json(arbeit / slug / PLATTFORMEN[plattform][1], inhalt)
                ergebnis["pin" if plattform == "pinterest" else plattform] = True
            schreibe_json(arbeit / slug / "ergebnis.json", ergebnis)
            (jobs / "fertig").mkdir(exist_ok=True)
            os.replace(arbeit / slug, jobs / "fertig" / slug)  # erst ganz fertig sichtbar
            meldungen.append(f"OK     {slug} ({ergebnis['sekunden']} s)")
        except Exception as e:  # noqa: BLE001 – jeder Fehler landet in fehler/, der Dienst läuft weiter
            ergebnis.update({"status": "fehler", "fehler": f"{type(e).__name__}: {e}",
                             "details": traceback.format_exc(limit=3) if not isinstance(e, VorlagenFehler) else ""})
            schreibe_json(jobs / "fehler" / slug / "ergebnis.json", ergebnis)
            meldungen.append(f"FEHLER {slug}: {ergebnis['fehler']}")
        finally:
            shutil.rmtree(ordner, ignore_errors=True)
            shutil.rmtree(jobs / "arbeit" / slug, ignore_errors=True)
    return meldungen


# --- 3. Aufräumen: hochgeladen -> stand.json ------------------------------------
def aufraeumen(jobs: Path, jetzt_zeit: float | None = None) -> list[str]:
    jetzt_zeit = jetzt_zeit or time.time()
    meldungen = []
    fertig = jobs / "fertig"
    if fertig.exists():
        stand = lies_json(jobs / "stand.json", {})
        geaendert = False
        for ordner in sorted(p for p in fertig.iterdir() if p.is_dir() and (p / "hochgeladen.json").exists()):
            e = lies_json(ordner / "ergebnis.json", {})
            h = lies_json(ordner / "hochgeladen.json", {})
            if e.get("produkt_id") and e.get("fingerabdruck"):
                stand[str(e["produkt_id"])] = {"slug": ordner.name, "fingerabdruck": e["fingerabdruck"],
                                              "video_id": h.get("video_id"), "poster_id": h.get("poster_id"),
                                              "hochgeladen": h.get("zeit") or jetzt()}
                if e.get("pin_fingerabdruck") and any(lies_json(ordner / d, None) for _, d in PLATTFORMEN.values()):
                    stand[str(e["produkt_id"])]["pin_fingerabdruck"] = e["pin_fingerabdruck"]
                geaendert = True
            for plattform, (anzeige, datei) in PLATTFORMEN.items():
                inhalt = lies_json(ordner / datei, None)
                if inhalt:     # Entwurf behalten (Freigabe durch Clemens, dann n8n)
                    entwurf_ablegen(jobs, plattform, ordner, inhalt)
                    meldungen.append(f"ENTWURF {ordner.name} ({anzeige})")
            shutil.rmtree(ordner)
            meldungen.append(f"HOCH   {ordner.name}")
        if geaendert:
            schreibe_json(jobs / "stand.json", stand)
    for plattform in PLATTFORMEN:
        entwurf = jobs / plattform / "entwurf"
        if not entwurf.exists():
            continue
        # gepostet: n8n schreibt <plattform>/gepostet/<slug>.json, der Entwurf kann weg
        for ordner in sorted(p for p in entwurf.iterdir() if p.is_dir()):
            if (jobs / plattform / "gepostet" / f"{ordner.name}.json").exists():
                shutil.rmtree(ordner)
                anzeige = "" if plattform == "pinterest" else f" {PLATTFORMEN[plattform][0]}"
                meldungen.append(f"GEPOSTET {ordner.name} (Entwurf{anzeige} entfernt)")
    eingang = jobs / "eingang"
    if eingang.exists():
        for ordner in eingang.iterdir():
            if (ordner.is_dir() and not (ordner / "bereit").exists()
                    and jetzt_zeit - ordner.stat().st_mtime > EINGANG_AUFBEWAHREN.total_seconds()):
                shutil.rmtree(ordner)
                meldungen.append(f"VERWORFEN {ordner.name} (nie bereit)")
    fehler = jobs / "fehler"
    if fehler.exists():
        for ordner in fehler.iterdir():
            if ordner.is_dir() and jetzt_zeit - ordner.stat().st_mtime > FEHLER_AUFBEWAHREN.total_seconds():
                shutil.rmtree(ordner)
    return meldungen


def entwuerfe_auffrischen(jobs: Path, texte: dict, einstellung: dict) -> list[str]:
    """Eigene Pin-Texte und Saison-Fenster in die wartenden Entwürfe (jobs/pinterest/entwurf/<slug>/pin.json) schreiben,
    ohne neues Video.

    Texte: nur Felder aus pinterest/texte/<shop>.yml; wird ein Eintrag gelöscht, bleibt der Text im Entwurf bis zum
    nächsten Rendern (dann wieder automatisch). Saison: immer nach `saisons` für das Board des Entwurfs."""
    meldungen = []
    entwurf = jobs / "pinterest" / "entwurf"
    if not entwurf.exists():
        return meldungen
    for ordner in sorted(p for p in entwurf.iterdir() if p.is_dir()):
        pin = lies_json(ordner / "pin.json", None)
        if not pin:
            continue
        neu = {**pin, **texte.get(ordner.name, {}), "saison": saison_fuer(ordner.name, pin.get("board", ""), einstellung)}
        if neu != pin:
            schreibe_json(ordner / "pin.json", neu)
            meldungen.append(f"PIN    {ordner.name} (Texte/Saison aufgefrischt)")
    return meldungen


def runde(jobs: Path, shop: str, stapel: int, medien: Path | None = None, nur_medien: bool = False) -> list[str]:
    meldungen = aufraeumen(jobs)
    if pinterest_aktiv(shop):
        meldungen += entwuerfe_auffrischen(jobs, pin_texte(shop), pinterest_einstellung(shop))
    a = abgleich(jobs, shop, stapel, medien, nur_medien)
    if a is not None:
        meldungen.append(f"ABGLEICH {a['katalog']} Artikel, {a['offen_gesamt']} offen, "
                         f"{len(a['auftraege'])} beauftragt, {len(a['uebersprungen'])} übersprungen")
    return meldungen + rendern(jobs, shop, None, medien)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jobs", type=Path)
    ap.add_argument("--shop", default="elvesideas")
    ap.add_argument("--stapel", type=int, default=30, help="höchstens so viele Aufträge je Abgleich")
    ap.add_argument("--pause", type=int, default=30, help="Sekunden zwischen zwei Runden")
    ap.add_argument("--medien", type=Path, help="Ordner mit <slug>/stick.* und zusatz/ (renderer.medien), schreibgeschützt")
    ap.add_argument("--nur-medien", action="store_true", help="nur Artikel mit Medienordner beauftragen")
    ap.add_argument("--einmal", action="store_true", help="eine Runde, dann Ende (für Tests)")
    a = ap.parse_args(argv)
    for d in ("katalog", "eingang", "fertig", "fehler", "pinterest/entwurf", "pinterest/gepostet",
              "facebook/entwurf", "facebook/gepostet"):
        (a.jobs / d).mkdir(parents=True, exist_ok=True)
    for plattform, aktiv, was in (("pinterest", pinterest_aktiv(a.shop), "Pins"),
                                  ("facebook", facebook_aktiv(a.shop), "Facebook-Posts")):
        if not aktiv:
            continue
        wurzel = a.jobs / plattform      # Dateien, die n8n immer lesen können muss (n8n legt keine Dateien an)
        if not (wurzel / "freigabe.txt").exists():
            (wurzel / "freigabe.txt").write_text(f"# Freigegebene {was}: ein Artikel-Slug je Zeile (Freigabe durch Clemens)\n",
                                                 encoding="utf-8")
        if not (wurzel / "gepostet" / "_start.json").exists():
            schreibe_json(wurzel / "gepostet" / "_start.json", {})
    print(f"{jetzt()} Renderer-Dienst {RENDER_STAND} gestartet, jobs={a.jobs}, shop={a.shop}", flush=True)
    while True:
        for m in runde(a.jobs, a.shop, a.stapel, a.medien, a.nur_medien):
            print(f"{jetzt()} {m}", flush=True)
        if a.einmal:
            return 0
        time.sleep(a.pause)


if __name__ == "__main__":
    sys.exit(main())
