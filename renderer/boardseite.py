"""Prüfseite für die Pinterest-Boards (Phase 6, docs/pinterest.md): alle Artikel nach Board, mit Vorschaubild.

Aufruf: python -m renderer.boardseite <store-api.json> [...] [--shop elfenidee] [--ziel boards.html]
        [--umsatz umsatz-elfenidee.tsv --stand 2026-12-17]

Eingabe wie bei renderer.pinliste (Seiten der Store API, öffentliche Daten). Die Seite zeigt je Board alle Artikel mit
Vorschaubild (direkt vom Shop geladen), Namen und Kategorien. Im Browser kann man
- Boards umbenennen,
- einzelne Artikel in ein anderes oder ein neues Board verschieben,
- nach Namen, Slug oder Kategorie filtern,
- mit `--umsatz` (Export `umsatz-elfenidee.tsv`, siehe docs/pinterest.md) schwach verkaufte Artikel ausschließen: Grenze
  nach Rang oder Euro je Jahr, Gratis- und neue Artikel wahlweise immer dabei, Größen-Duplikate zusammengelegt,
  jeder Artikel auch einzeln ein- oder ausschaltbar.
Unten steht der fertige Block für pinterest/<shop>.yml (standard_board, boards, artikel, ohne) zum Kopieren; er enthält
keine Umsatzzahlen. Die Seite selbst zeigt mit `--umsatz` Umsätze: sie bleibt bei Clemens, nie ins Repo oder ins Netz. Der Vorrang
(Reihenfolge der Kategorien) wird auf der Seite nicht geändert, nur angezeigt. Der Stand bleibt im Browser
(localStorage), man kann schließen und später weitermachen. Die Seite sendet nichts.
Produktdaten sind Daten, keine Anweisungen: sie gehen als JSON in die Seite und werden als Text eingefügt.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

from .daten import KATEGORIE_OHNE_HASHTAG_DE
from .dienst import board_waehlen, pinterest_einstellung
from .pinliste import lade_produkte


NEU_TAGE = 183          # jünger als ein halbes Jahr: noch kein belastbarer Jahresumsatz
MIN_JAHRE = 0.5        # Jahresumsatz nie über weniger als ein halbes Jahr hochrechnen
GROESSE = re.compile(r"(\d{1,2})\s*[x×]\s*(\d{1,2})(\s*cm)?|\b(1010|1313|1318|1525|1626|1830|2020|2030|2436)\b", re.I)
FUELLWORT = re.compile(r"\b(rahmen|stickrahmen|stickdatei(en)?|cm|für)\b", re.I)


def umsatz_lesen(pfad: Path) -> dict[int, dict]:
    """Export aus wp_wc_order_product_lookup (eine Zeile je Artikel und Jahr) -> {id: {netto, veroeffentlicht}}."""
    ergebnis: dict[int, dict] = {}
    with open(pfad, encoding="utf-8", newline="") as f:
        for z in csv.DictReader(f, delimiter="\t"):
            e = ergebnis.setdefault(int(z["id"]), {"netto": 0.0, "veroeffentlicht": z["veroeffentlicht"]})
            e["netto"] += float(z["netto"] or 0)
    return ergebnis


def jahresumsatz(netto: float, veroeffentlicht: str, stand: dt.date) -> float:
    """Mittlerer Jahresumsatz seit der Veröffentlichung (wie bei emborado, Teiljahre anteilig)."""
    jahre = (stand - dt.date.fromisoformat(veroeffentlicht[:10])).days / 365.25
    return netto / max(jahre, MIN_JAHRE)


def motivschluessel(name: str) -> str:
    """Name ohne Größenangabe: „Herbstfreude Stickdatei 13 x 18 cm“ und „… 10 x 10 cm“ sind dasselbe Motiv."""
    n = FUELLWORT.sub(" ", GROESSE.sub(" ", html.unescape(name).lower()))
    return " ".join(re.sub(r"[^a-zäöüß0-9 ]", " ", n).split())


def daten(produkte, einstellung: dict, umsatz: dict[int, dict] | None = None, stand: dt.date | None = None) -> dict:
    artikel = []
    for p in produkte:
        bilder = p.roh.get("images") or []
        artikel.append({"slug": p.slug, "name": p.name, "link": p.permalink, "kat": [k for k in p.kategorien if not KATEGORIE_OHNE_HASHTAG_DE.search(k)] or p.kategorien,
                        "bild": (bilder[0].get("thumbnail") or bilder[0].get("src", "")) if bilder else "",
                        "board": board_waehlen(p.kategorien, einstellung, p.slug, p.tags),
                        "regel": board_waehlen(p.kategorien, dict(einstellung, artikel={}), p.slug, p.tags)})
    if umsatz is not None:
        stand = stand or dt.date.today()
        for a, p in zip(artikel, produkte):
            u = umsatz.get(p.id)
            a["u"] = round(jahresumsatz(u["netto"], u["veroeffentlicht"], stand), 2) if u else 0.0
            a["neu"] = bool(u) and (stand - dt.date.fromisoformat(u["veroeffentlicht"][:10])).days < NEU_TAGE
            a["gratis"] = p.ist_gratis_de()
            a["gruppe"] = motivschluessel(p.name)
        gruppen = collections.defaultdict(list)
        for a in artikel:
            gruppen[a["gruppe"]].append(a)
        for liste in gruppen.values():
            # ein Pin je Motiv: der Artikel mit dem meisten Umsatz steht für alle Größen, gezählt wird die Summe
            liste.sort(key=lambda a: -a["u"])
            summe = round(sum(a["u"] for a in liste), 2)
            for i, a in enumerate(liste):
                a["mu"] = summe
                a["doppelt_von"] = liste[0]["slug"] if i else ""
        rang = sorted((a for a in artikel if not a["doppelt_von"]), key=lambda a: -a["mu"])
        for i, a in enumerate(rang, 1):
            a["rang"] = i
    boards = []
    for b in list((einstellung.get("boards") or {}).values()) + [einstellung.get("standard_board") or ""]:
        if b and b not in boards:
            boards.append(str(b))
    return {"artikel": artikel, "boards": boards, "standard": str(einstellung.get("standard_board") or ""),
            "regeln": [[str(k), str(v)] for k, v in (einstellung.get("boards") or {}).items()],
            "einzeln": {str(k): str(v) for k, v in (einstellung.get("artikel") or {}).items()},
            "umsatz": umsatz is not None, "stand": stand.isoformat() if stand else ""}


VORLAGE = r"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pinterest-Boards prüfen – __SHOP__</title>
<style>
 body{font:14px/1.4 system-ui,sans-serif;margin:0;background:#f4f1ea;color:#222}
 header{position:sticky;top:0;z-index:5;background:#16524f;color:#fff;padding:8px 14px}
 header .zeile{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
 header input[type=search]{font:inherit;padding:3px 6px;width:240px} header input[type=number]{font:inherit;width:70px}
 header select{font:inherit}
 .grenze{display:none;gap:12px;align-items:center;flex-wrap:wrap;margin-top:6px;padding-top:6px;border-top:1px solid #ffffff44}
 .mitumsatz .grenze{display:flex}
 .chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}
 .chip{background:#ffffff22;border-radius:12px;padding:2px 9px;cursor:pointer;white-space:nowrap}
 main{max-width:1400px;margin:0 auto;padding:10px 14px}
 .hilfe{background:#fff;border:1px solid #ddd;border-radius:8px;padding:8px 12px}
 .board{background:#fff;border:1px solid #ddd;border-radius:8px;margin:16px 0;padding:10px}
 .kopf{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
 .kopf input{font:600 17px system-ui;padding:2px 6px;border:1px solid #bbb;border-radius:4px;width:280px}
 .kopf .n{color:#666} .kopf .quelle{color:#16524f;font-size:12px}
 .gitter{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin-top:8px}
 .k{border:2px solid #e4e0d8;border-radius:6px;padding:5px;background:#fff;display:flex;flex-direction:column;gap:3px}
 .k.verschoben{border-color:#d08a00;background:#fff8e8}
 .k.raus{opacity:.38;background:#eee} .k.raus:hover{opacity:.8} .k.hand{outline:2px dashed #16524f}
 .k img{width:100%;aspect-ratio:1;object-fit:cover;background:#eee;border-radius:4px}
 .k a{color:#222;text-decoration:none;font-weight:600;font-size:13px} .k a:hover{text-decoration:underline}
 .k .kat{color:#777;font-size:11px} .k select{font:inherit;font-size:12px;width:100%}
 .k .hin{font-size:11px;color:#8a5a00} .k .u{font-size:12px;color:#16524f} .k label{font-size:12px}
 footer{max-width:1400px;margin:0 auto;padding:10px 14px 60px}
 textarea{width:100%;height:320px;font:13px monospace} button{font:inherit;padding:5px 12px}
 details{background:#fff;border:1px solid #ddd;border-radius:8px;padding:6px 12px;margin-top:10px}
 table{border-collapse:collapse} td{border-bottom:1px solid #eee;padding:2px 10px 2px 0}
</style></head><body>
<header><div class="zeile"><b>Pinterest-Boards prüfen – __SHOP__</b><span id="summe"></span>
 <input type="search" id="filter" placeholder="Filter: Name, Slug oder Kategorie"><button id="neu">Neues Board</button>
 <button id="zurueck" title="Alle Änderungen dieser Seite verwerfen">Zurücksetzen</button></div>
 <div class="grenze"><b>Auf Pinterest:</b>
  <label><select id="art"><option value="rang">die besten</option><option value="euro">ab Ø €/Jahr</option></select>
   <input type="number" id="wert" min="0"></label>
  <label><input type="checkbox" id="gratis"> Gratis-Artikel immer</label>
  <label><input type="checkbox" id="neue"> neue Artikel (unter 6 Monaten) immer</label>
  <label><input type="checkbox" id="ausblenden"> ausgeschlossene ausblenden</label>
  <span id="drin"></span></div>
 <div class="chips" id="chips"></div></header>
<main>
<div class="hilfe"><b>So geht's:</b> Jede Karte ist ein Artikel. Passt das Board nicht, im Auswahlfeld der Karte ein anderes
wählen (die Karte wird orange). Boardnamen direkt im Kopf des Boards ändern. „Neues Board“ legt ein leeres Board an.
<span class="nurumsatz">Oben die Grenze für den Umsatz wählen: ausgegraute Karten bekommen keinen Pin. Gezählt wird der mittlere
Jahresumsatz seit der Veröffentlichung (Stand __STAND__); Größen-Duplikate desselben Motivs werden zusammengezählt und nur der
umsatzstärkste Artikel bekommt den Pin. Mit dem Häkchen „Pin“ auf der Karte lässt sich jeder Artikel einzeln ein- oder
ausschalten (gestrichelter Rahmen).</span>
Ganz unten steht der fertige Block für <code>pinterest/__SHOP__.yml</code>: kopieren und an Claude schicken (ohne Umsatzzahlen).
Der Stand bleibt in diesem Browser gespeichert. Die Seite sendet nichts; nur die Vorschaubilder kommen vom Shop.</div>
<details><summary>Regeln (Kategorie → Board, oben hat Vorrang)</summary><table id="regeln"></table></details>
<div id="boards"></div>
</main>
<footer><h2>Block für pinterest/__SHOP__.yml</h2>
<p id="aenderungen"></p><textarea id="ausgabe" readonly></textarea><p><button id="kopieren">Kopieren</button></p></footer>
<script id="daten" type="application/json">__DATEN__</script>
<script>
const D = JSON.parse(document.getElementById('daten').textContent);
const SCHLUESSEL = 'pinterest-boards-__SHOP__';
const LEER = {namen: {}, wahl: {}, neu: [], hand: {}, art: 'rang', wert: 180, gratis: true, neue: true, ausblenden: false};
let S = Object.assign({}, LEER, JSON.parse(localStorage.getItem(SCHLUESSEL) || 'null') || {});
const speichern = () => localStorage.setItem(SCHLUESSEL, JSON.stringify(S));
const el = (tag, attr = {}, ...kinder) => { const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attr)) { if (k === 'text') e.textContent = v; else e.setAttribute(k, v); }
  kinder.forEach(k => k && e.append(k)); return e; };
const name = b => S.namen[b] || b;
const alleBoards = () => D.boards.concat(S.neu.filter(b => !D.boards.includes(b)));
const boardVon = a => S.wahl[a.slug] || a.board;
const euro = x => x.toLocaleString('de-DE', {minimumFractionDigits: 0, maximumFractionDigits: 0}) + ' €';
function filterPasst(a) { const f = document.getElementById('filter').value.trim().toLowerCase();
  return !f || (a.name + ' ' + a.slug + ' ' + a.kat.join(' ')).toLowerCase().includes(f); }

// Grund, warum ein Artikel (k)einen Pin bekommt: [drin, Text]
function pinStatus(a) {
  if (!D.umsatz) return [true, ''];
  if (a.slug in S.hand) return [S.hand[a.slug], S.hand[a.slug] ? 'von Hand dabei' : 'von Hand ausgeschlossen'];
  if (a.doppelt_von) return [false, 'Größen-Duplikat, Pin über ' + a.doppelt_von];
  if (a.gratis && S.gratis) return [true, 'Gratis-Artikel'];
  if (a.neu && S.neue) return [true, 'neu (unter 6 Monaten)'];
  const ok = S.art === 'rang' ? a.rang <= S.wert : a.mu >= S.wert;
  return [ok, ok ? '' : 'Umsatz unter der Grenze'];
}

function zeichnen() {
  document.body.classList.toggle('mitumsatz', D.umsatz);
  document.querySelectorAll('.nurumsatz').forEach(e => e.style.display = D.umsatz ? '' : 'none');
  const box = document.getElementById('boards'); box.textContent = '';
  const chips = document.getElementById('chips'); chips.textContent = '';
  let sichtbar = 0, drin = 0;
  for (const b of alleBoards()) {
    let liste = D.artikel.filter(a => boardVon(a) === b);
    if (D.umsatz) liste = liste.slice().sort((x, y) => y.mu - x.mu || y.u - x.u);
    const mitPin = liste.filter(a => pinStatus(a)[0]).length; drin += mitPin;
    const zeigen = liste.filter(a => filterPasst(a) && !(S.ausblenden && !pinStatus(a)[0])); sichtbar += zeigen.length;
    const zahl = D.umsatz ? `${mitPin} von ${liste.length}` : `${liste.length}`;
    const chip = el('span', {class: 'chip', text: `${name(b) || '(kein Board)'} ${zahl}`});
    chip.onclick = () => document.getElementById('b-' + alleBoards().indexOf(b)).scrollIntoView({behavior: 'smooth'});
    chips.append(chip);
    const titel = el('input', {value: name(b)});
    titel.onchange = () => { const v = titel.value.trim(); if (v && v !== b) S.namen[b] = v; else delete S.namen[b];
      speichern(); zeichnen(); };
    const quellen = D.regeln.filter(r => r[1] === b).map(r => r[0]);
    const quelle = b === D.standard ? 'Standard: alle übrigen Artikel' : S.neu.includes(b) ? 'neu' :
                   quellen.length ? 'aus: ' + quellen.join(', ') : '';
    const sek = el('section', {class: 'board', id: 'b-' + alleBoards().indexOf(b)},
      el('div', {class: 'kopf'}, titel,
         el('span', {class: 'n', text: D.umsatz ? `${mitPin} Pins von ${liste.length} Artikeln` : `${liste.length} Artikel`}),
         el('span', {class: 'quelle', text: quelle})));
    const gitter = el('div', {class: 'gitter'});
    for (const a of zeigen) {
      const wahl = el('select');
      for (const z of alleBoards()) { const o = el('option', {value: z, text: name(z) || '(kein Board)'});
        if (z === boardVon(a)) o.selected = true; wahl.append(o); }
      wahl.onchange = () => { if (wahl.value === a.board) delete S.wahl[a.slug]; else S.wahl[a.slug] = wahl.value;
        speichern(); zeichnen(); };
      const [ok, grund] = pinStatus(a);
      let umsatzZeile = null, pin = null;
      if (D.umsatz) {
        const teile = [`Ø ${euro(a.u)}/Jahr`];
        if (a.mu !== a.u) teile.push(`Motiv ${euro(a.mu)}`);
        if (a.rang) teile.push(`Rang ${a.rang}`);
        umsatzZeile = el('span', {class: 'u', text: teile.join(' · ')});
        const kasten = el('input', {type: 'checkbox'}); kasten.checked = ok;
        kasten.onchange = () => { delete S.hand[a.slug];
          if (pinStatus(a)[0] !== kasten.checked) S.hand[a.slug] = kasten.checked; speichern(); zeichnen(); };
        pin = el('label', {}, kasten, document.createTextNode(' Pin' + (grund ? ' – ' + grund : '')));
      }
      const k = el('div', {class: 'k' + (S.wahl[a.slug] ? ' verschoben' : '') + (ok ? '' : ' raus') +
                                 (a.slug in S.hand ? ' hand' : '')},
        a.bild ? el('img', {src: a.bild, loading: 'lazy', alt: ''}) : null,
        el('a', {href: a.link, target: '_blank', rel: 'noopener', text: a.name}),
        el('span', {class: 'kat', text: a.kat.join(' · ')}), umsatzZeile,
        S.wahl[a.slug] ? el('span', {class: 'hin', text: 'vorher: ' + (name(a.board) || '(kein Board)')}) : null,
        pin, wahl);
      gitter.append(k);
    }
    sek.append(gitter); box.append(sek);
  }
  document.getElementById('summe').textContent = `${D.artikel.length} Artikel, ${alleBoards().length} Boards` +
    (document.getElementById('filter').value ? `, ${sichtbar} gezeigt` : '');
  document.getElementById('drin').textContent = `→ ${drin} Pins (bei 1 Pin/Tag rund ${Math.round(drin / 30)} Monate)`;
  ausgabe();
}

const q = s => /^[\w äöüÄÖÜß&.-]+$/.test(s) && !/^\s|\s$/.test(s) && !/^[&-]/.test(s) ? s : JSON.stringify(s);
function ausgabe() {
  const z = ['standard_board: ' + q(name(D.standard)), 'boards:'];
  for (const [k, b] of D.regeln) z.push(`  ${q(k)}: ${q(name(b))}`);
  const einzeln = Object.assign({}, D.einzeln);
  for (const a of D.artikel) { if (S.wahl[a.slug]) einzeln[a.slug] = S.wahl[a.slug]; }
  for (const a of D.artikel) { if (einzeln[a.slug] && einzeln[a.slug] === a.regel) delete einzeln[a.slug]; }
  const slugs = Object.keys(einzeln).sort();
  if (!slugs.length) z.push('artikel: {}'); else { z.push('artikel:'); for (const s of slugs) z.push(`  ${q(s)}: ${q(name(einzeln[s]))}`); }
  const ohne = D.umsatz ? D.artikel.filter(a => !pinStatus(a)[0]).map(a => a.slug).sort() : [];
  if (D.umsatz) {
    z.push(`# ohne Pin: ${ohne.length} Artikel (Grenze: ${S.art === 'rang' ? 'die besten ' + S.wert : 'ab ' + S.wert + ' €/Jahr'}` +
           `${S.gratis ? ', Gratis immer' : ''}${S.neue ? ', neue immer' : ''}, Größen-Duplikate zusammengelegt)`);
    if (!ohne.length) z.push('ohne: []'); else { z.push('ohne:'); for (const s of ohne) z.push(`  - ${q(s)}`); }
  }
  document.getElementById('ausgabe').value = z.join('\n') + '\n';
  const n = Object.keys(S.namen).length, v = Object.keys(S.wahl).length, h = Object.keys(S.hand).length;
  document.getElementById('aenderungen').textContent =
    `${n} Board(s) umbenannt, ${v} Artikel verschoben, ${S.neu.length} neue(s) Board(s)` +
    (D.umsatz ? `, ${h} Artikel von Hand ein- oder ausgeschaltet, ${ohne.length} ohne Pin.` : '.');
}

document.getElementById('regeln').append(...D.regeln.map(([k, b], i) =>
  el('tr', {}, el('td', {text: String(i + 1)}), el('td', {text: k}), el('td', {text: '→ ' + b}))));
document.getElementById('filter').oninput = zeichnen;
const art = document.getElementById('art'), wert = document.getElementById('wert');
art.value = S.art; wert.value = S.wert;
art.onchange = () => { S.art = art.value; S.wert = S.art === 'rang' ? 180 : 30; wert.value = S.wert; speichern(); zeichnen(); };
wert.oninput = () => { S.wert = Number(wert.value) || 0; speichern(); zeichnen(); };
for (const id of ['gratis', 'neue', 'ausblenden']) { const c = document.getElementById(id); c.checked = S[id];
  c.onchange = () => { S[id] = c.checked; speichern(); zeichnen(); }; }
document.getElementById('neu').onclick = () => { const b = (prompt('Name des neuen Boards:') || '').trim();
  if (b && !alleBoards().includes(b)) { S.neu.push(b); speichern(); zeichnen(); } };
document.getElementById('zurueck').onclick = () => { if (confirm('Alle Änderungen verwerfen?')) {
  S = JSON.parse(JSON.stringify(LEER)); speichern(); art.value = S.art; wert.value = S.wert;
  for (const id of ['gratis', 'neue', 'ausblenden']) document.getElementById(id).checked = S[id]; zeichnen(); } };
document.getElementById('kopieren').onclick = () => { const t = document.getElementById('ausgabe'); t.select();
  navigator.clipboard ? navigator.clipboard.writeText(t.value) : document.execCommand('copy'); };
zeichnen();
</script></body></html>
"""


def seite(d: dict, shop: str) -> str:
    # JSON im <script>: "</" maskieren, damit kein Produkttext das Skript beenden kann
    roh = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    return (VORLAGE.replace("__SHOP__", shop).replace("__STAND__", d.get("stand") or "–")
            .replace("__DATEN__", roh))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dateien", nargs="+", type=Path)
    ap.add_argument("--shop", default="elfenidee")
    ap.add_argument("--ziel", type=Path, default=Path("boards.html"))
    ap.add_argument("--umsatz", type=Path, help="Export umsatz-elfenidee.tsv (nicht im Repo)")
    ap.add_argument("--stand", type=dt.date.fromisoformat, help="Datum des Exports, Standard heute")
    a = ap.parse_args(argv)
    d = daten(lade_produkte(a.dateien), pinterest_einstellung(a.shop),
              umsatz_lesen(a.umsatz) if a.umsatz else None, a.stand)
    a.ziel.write_text(seite(d, a.shop), encoding="utf-8")
    print(f"{a.ziel}: {len(d['artikel'])} Artikel, {len(d['boards'])} Boards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
