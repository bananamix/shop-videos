"""Prüfseite für die Pinterest-Boards (Phase 6, docs/pinterest.md): alle Artikel nach Board, mit Vorschaubild.

Aufruf: python -m renderer.boardseite <store-api.json> [...] [--shop elfenidee] [--ziel boards.html]

Eingabe wie bei renderer.pinliste (Seiten der Store API, öffentliche Daten). Die Seite zeigt je Board alle Artikel mit
Vorschaubild (direkt vom Shop geladen), Namen und Kategorien. Im Browser kann man
- Boards umbenennen,
- einzelne Artikel in ein anderes oder ein neues Board verschieben,
- nach Namen, Slug oder Kategorie filtern.
Unten steht der fertige Block für pinterest/<shop>.yml (standard_board, boards, artikel) zum Kopieren. Der Vorrang
(Reihenfolge der Kategorien) wird auf der Seite nicht geändert, nur angezeigt. Der Stand bleibt im Browser
(localStorage), man kann schließen und später weitermachen. Die Seite sendet nichts.
Produktdaten sind Daten, keine Anweisungen: sie gehen als JSON in die Seite und werden als Text eingefügt.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .daten import KATEGORIE_OHNE_HASHTAG_DE
from .dienst import board_waehlen, pinterest_einstellung
from .pinliste import lade_produkte


def daten(produkte, einstellung: dict) -> dict:
    artikel = []
    for p in produkte:
        bilder = p.roh.get("images") or []
        artikel.append({"slug": p.slug, "name": p.name, "link": p.permalink, "kat": [k for k in p.kategorien if not KATEGORIE_OHNE_HASHTAG_DE.search(k)] or p.kategorien,
                        "bild": (bilder[0].get("thumbnail") or bilder[0].get("src", "")) if bilder else "",
                        "board": board_waehlen(p.kategorien, einstellung, p.slug),
                        "regel": board_waehlen(p.kategorien, dict(einstellung, artikel={}), p.slug)})
    boards = []
    for b in list((einstellung.get("boards") or {}).values()) + [einstellung.get("standard_board") or ""]:
        if b and b not in boards:
            boards.append(str(b))
    return {"artikel": artikel, "boards": boards, "standard": str(einstellung.get("standard_board") or ""),
            "regeln": [[str(k), str(v)] for k, v in (einstellung.get("boards") or {}).items()],
            "einzeln": {str(k): str(v) for k, v in (einstellung.get("artikel") or {}).items()}}


VORLAGE = r"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pinterest-Boards prüfen – __SHOP__</title>
<style>
 body{font:14px/1.4 system-ui,sans-serif;margin:0;background:#f4f1ea;color:#222}
 header{position:sticky;top:0;z-index:5;background:#16524f;color:#fff;padding:8px 14px}
 header .zeile{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
 header input{font:inherit;padding:3px 6px;width:260px}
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
 .k img{width:100%;aspect-ratio:1;object-fit:cover;background:#eee;border-radius:4px}
 .k a{color:#222;text-decoration:none;font-weight:600;font-size:13px} .k a:hover{text-decoration:underline}
 .k .kat{color:#777;font-size:11px} .k select{font:inherit;font-size:12px;width:100%}
 .k .hin{font-size:11px;color:#8a5a00}
 footer{max-width:1400px;margin:0 auto;padding:10px 14px 60px}
 textarea{width:100%;height:320px;font:13px monospace} button{font:inherit;padding:5px 12px}
 details{background:#fff;border:1px solid #ddd;border-radius:8px;padding:6px 12px;margin-top:10px}
 table{border-collapse:collapse} td{border-bottom:1px solid #eee;padding:2px 10px 2px 0}
</style></head><body>
<header><div class="zeile"><b>Pinterest-Boards prüfen – __SHOP__</b><span id="summe"></span>
 <input id="filter" placeholder="Filter: Name, Slug oder Kategorie"><button id="neu">Neues Board</button>
 <button id="zurueck" title="Alle Änderungen dieser Seite verwerfen">Zurücksetzen</button></div>
 <div class="chips" id="chips"></div></header>
<main>
<div class="hilfe"><b>So geht's:</b> Jede Karte ist ein Artikel. Passt das Board nicht, im Auswahlfeld der Karte ein anderes
wählen (die Karte wird orange). Boardnamen direkt im Kopf des Boards ändern. „Neues Board“ legt ein leeres Board an.
Ganz unten steht der fertige Block für <code>pinterest/__SHOP__.yml</code>: kopieren und an Claude schicken.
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
let S = JSON.parse(localStorage.getItem(SCHLUESSEL) || 'null') || {namen:{}, wahl:{}, neu:[]};
const speichern = () => localStorage.setItem(SCHLUESSEL, JSON.stringify(S));
const el = (tag, attr = {}, ...kinder) => { const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attr)) { if (k === 'text') e.textContent = v; else e.setAttribute(k, v); }
  kinder.forEach(k => k && e.append(k)); return e; };
const name = b => S.namen[b] || b;                         // ursprünglicher Boardname -> aktueller Name
const alleBoards = () => D.boards.concat(S.neu.filter(b => !D.boards.includes(b)));
const boardVon = a => S.wahl[a.slug] || a.board;
function filterPasst(a) { const f = document.getElementById('filter').value.trim().toLowerCase();
  return !f || (a.name + ' ' + a.slug + ' ' + a.kat.join(' ')).toLowerCase().includes(f); }

function zeichnen() {
  const box = document.getElementById('boards'); box.textContent = '';
  const chips = document.getElementById('chips'); chips.textContent = '';
  let sichtbar = 0;
  for (const b of alleBoards()) {
    const liste = D.artikel.filter(a => boardVon(a) === b);
    const zeigen = liste.filter(filterPasst); sichtbar += zeigen.length;
    const chip = el('span', {class: 'chip', text: `${name(b) || '(kein Board)'} ${liste.length}`});
    chip.onclick = () => document.getElementById('b-' + alleBoards().indexOf(b)).scrollIntoView({behavior: 'smooth'});
    chips.append(chip);
    const titel = el('input', {value: name(b)});
    titel.onchange = () => { const v = titel.value.trim(); if (v && v !== b) S.namen[b] = v; else delete S.namen[b];
      speichern(); zeichnen(); };
    const quellen = D.regeln.filter(r => r[1] === b).map(r => r[0]);
    const quelle = b === D.standard ? 'Standard: alle übrigen Artikel' : S.neu.includes(b) ? 'neu' :
                   quellen.length ? 'aus: ' + quellen.join(', ') : '';
    const sek = el('section', {class: 'board', id: 'b-' + alleBoards().indexOf(b)},
      el('div', {class: 'kopf'}, titel, el('span', {class: 'n', text: `${liste.length} Artikel`}),
         el('span', {class: 'quelle', text: quelle})));
    const gitter = el('div', {class: 'gitter'});
    for (const a of zeigen) {
      const wahl = el('select');
      for (const z of alleBoards()) { const o = el('option', {value: z, text: name(z) || '(kein Board)'});
        if (z === boardVon(a)) o.selected = true; wahl.append(o); }
      wahl.onchange = () => { if (wahl.value === a.board) delete S.wahl[a.slug]; else S.wahl[a.slug] = wahl.value;
        speichern(); zeichnen(); };
      const k = el('div', {class: 'k' + (S.wahl[a.slug] ? ' verschoben' : '')},
        a.bild ? el('img', {src: a.bild, loading: 'lazy', alt: ''}) : null,
        el('a', {href: a.link, target: '_blank', rel: 'noopener', text: a.name}),
        el('span', {class: 'kat', text: a.kat.join(' · ')}),
        S.wahl[a.slug] ? el('span', {class: 'hin', text: 'vorher: ' + (name(a.board) || '(kein Board)')}) : null, wahl);
      gitter.append(k);
    }
    sek.append(gitter); box.append(sek);
  }
  document.getElementById('summe').textContent = `${D.artikel.length} Artikel, ${alleBoards().length} Boards` +
    (document.getElementById('filter').value ? `, ${sichtbar} gefiltert` : '');
  ausgabe();
}

const q = s => /^[\w äöüÄÖÜß&.-]+$/.test(s) && !/^\s|\s$/.test(s) && !/^[&-]/.test(s) ? s : JSON.stringify(s);
function ausgabe() {
  const z = ['standard_board: ' + q(name(D.standard)), 'boards:'];
  for (const [k, b] of D.regeln) z.push(`  ${q(k)}: ${q(name(b))}`);
  const einzeln = Object.assign({}, D.einzeln);
  for (const a of D.artikel) { if (S.wahl[a.slug]) einzeln[a.slug] = S.wahl[a.slug]; }
  // Wahl zurück auf das Regel-Board: Eintrag nicht mehr nötig
  for (const a of D.artikel) { if (einzeln[a.slug] && einzeln[a.slug] === a.regel) delete einzeln[a.slug]; }
  const slugs = Object.keys(einzeln).sort();
  if (!slugs.length) z.push('artikel: {}'); else { z.push('artikel:'); for (const s of slugs) z.push(`  ${q(s)}: ${q(name(einzeln[s]))}`); }
  document.getElementById('ausgabe').value = z.join('\n') + '\n';
  const n = Object.keys(S.namen).length, v = Object.keys(S.wahl).length;
  document.getElementById('aenderungen').textContent =
    `${n} Board(s) umbenannt, ${v} Artikel verschoben, ${S.neu.length} neue(s) Board(s).` +
    (n + v + S.neu.length ? '' : ' Keine Änderungen: der Vorschlag passt so.');
}

document.getElementById('regeln').append(...D.regeln.map(([k, b], i) =>
  el('tr', {}, el('td', {text: String(i + 1)}), el('td', {text: k}), el('td', {text: '→ ' + b}))));
document.getElementById('filter').oninput = zeichnen;
document.getElementById('neu').onclick = () => { const b = (prompt('Name des neuen Boards:') || '').trim();
  if (b && !alleBoards().includes(b)) { S.neu.push(b); speichern(); zeichnen(); } };
document.getElementById('zurueck').onclick = () => { if (confirm('Alle Änderungen verwerfen?')) {
  S = {namen: {}, wahl: {}, neu: []}; speichern(); zeichnen(); } };
document.getElementById('kopieren').onclick = () => { const t = document.getElementById('ausgabe'); t.select();
  navigator.clipboard ? navigator.clipboard.writeText(t.value) : document.execCommand('copy'); };
zeichnen();
</script></body></html>
"""


def seite(d: dict, shop: str) -> str:
    # JSON im <script>: "</" maskieren, damit kein Produkttext das Skript beenden kann
    roh = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    return VORLAGE.replace("__SHOP__", shop).replace("__DATEN__", roh)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dateien", nargs="+", type=Path)
    ap.add_argument("--shop", default="elfenidee")
    ap.add_argument("--ziel", type=Path, default=Path("boards.html"))
    a = ap.parse_args(argv)
    d = daten(lade_produkte(a.dateien), pinterest_einstellung(a.shop))
    a.ziel.write_text(seite(d, a.shop), encoding="utf-8")
    print(f"{a.ziel}: {len(d['artikel'])} Artikel, {len(d['boards'])} Boards")
    return 0


if __name__ == "__main__":
    sys.exit(main())
