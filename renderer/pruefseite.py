"""Prüfseite für die Motivwahl: eine HTML-Datei, die alle Kontaktbögen mit Entscheidungsfeldern zeigt (Phase 5).

Aufruf: python -m renderer.pruefseite <ordner>      (der Ausgabeordner von renderer.motivwahl)

Liest <ordner>/motivwahl.json und schreibt <ordner>/index.html. Die Seite zeigt <ordner>/bogen/<slug>.jpg, die unsicheren
Artikel zuerst. Je Artikel: ok, ändern (Motiv und Drehung) oder ohne Animation. Unten steht die fertige Liste der
Entscheidungen zum Kopieren. Die Seite arbeitet nur im Browser (keine Verbindung, keine Anmeldung) und merkt sich
den Stand im Browser (localStorage), man kann also schließen und später weitermachen.

Die Bögen zeigen die bezahlten Stickmotive: Ordner und Seite bleiben bei Clemens, nie ins Repo, nie in einen Artikel
und nie auf eine Seite im Netz.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

VORLAGE = r"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Motivwahl prüfen</title>
<style>
 body{font:15px/1.4 system-ui,sans-serif;margin:0;background:#f4f1ea;color:#222}
 header{position:sticky;top:0;background:#16524f;color:#fff;padding:8px 16px;z-index:5;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
 header label{font-size:14px} header b{font-size:16px}
 main{max-width:1300px;margin:0 auto;padding:12px}
 .a{background:#fff;border:2px solid #ddd;border-radius:8px;margin:14px 0;padding:10px}
 .a.unsicher{border-color:#d08a00} .a.fehler{border-color:#b33} .a.erledigt{opacity:.55}
 .a h2{margin:0 0 4px;font-size:17px} .hinweis{color:#8a5a00;font-size:13px;margin:0 0 6px}
 .a.fehler .hinweis{color:#b33}
 img{max-width:100%;height:auto;display:block;border:1px solid #ccc}
 .steuer{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-top:8px}
 .steuer label{display:flex;gap:4px;align-items:center}
 select,input[type=text]{font:inherit;padding:2px 4px}
 .aendern{display:none;gap:10px;align-items:center;flex-wrap:wrap;margin-top:6px;padding:6px;background:#f7f2e4}
 .a.ae .aendern{display:flex}
 textarea{width:100%;height:200px;font:13px monospace} footer{max-width:1300px;margin:0 auto;padding:12px 12px 60px}
 button{font:inherit;padding:6px 12px}
</style></head><body>
<header><b>Motivwahl prüfen</b><span id="zaehler"></span>
 <label><input type="checkbox" id="nurOffen"> nur offene zeigen</label>
 <label><input type="checkbox" id="nurUnsicher"> nur „ansehen“</label></header>
<main id="liste"></main>
<footer><h3>Entscheidungen (zum Einfügen in den Chat)</h3>
 <p>Nur Abweichungen und bestätigte „ansehen“-Artikel stehen hier. Alles, was fehlt, bleibt wie vorgeschlagen.</p>
 <textarea id="ausgabe" readonly></textarea><p><button id="kopieren">Kopieren</button> <span id="kopiert"></span></p></footer>
<script>
const DATEN = __DATEN__;
const SCHLUESSEL = "motivwahl-pruefung-" + (DATEN.__kennung || "");
const kurz = m => m.split("/").pop();
let stand = {};
try { stand = JSON.parse(localStorage.getItem(SCHLUESSEL) || "{}"); } catch (e) {}
const slugs = Object.keys(DATEN).filter(s => s !== "__kennung").sort((a, b) =>
  (DATEN[a].sicher ? 1 : 0) - (DATEN[b].sicher ? 1 : 0) || a.localeCompare(b));
const liste = document.getElementById("liste");

function standVon(s) {
  return stand[s] || (DATEN[s].sicher && !DATEN[s].fehler ? {art: "ok"} : {art: "offen"});
}
function speichern() { try { localStorage.setItem(SCHLUESSEL, JSON.stringify(stand)); } catch (e) {} }

for (const s of slugs) {
  const v = DATEN[s];
  const div = document.createElement("div");
  div.className = "a" + (v.fehler ? " fehler" : v.sicher ? "" : " unsicher");
  div.id = "a-" + s;
  const motive = [...new Set([v.motiv, ...(v.kandidaten || []).map(k => k.motiv)].filter(Boolean))];
  const kopf = v.fehler ? v.fehler : (kurz(v.motiv || "") + " · " + (v.drehen || 0) + "° · Punkte " + (v.gesamt ?? ""));
  div.innerHTML =
    `<h2>${s}</h2><p class="hinweis">${v.fehler ? "" : "Vorschlag: " + kopf}${v.grund ? " — " + v.grund : ""}${v.zip ? "<br><small>" + v.zip + " (" + (v.motive || "?") + " Motive)</small>" : ""}</p>` +
    `<img loading="lazy" src="bogen/${s}.jpg" alt="Bogen ${s}" onerror="this.outerHTML='<i>kein Bogen vorhanden</i>'">` +
    `<div class="steuer">` +
    `<label><input type="radio" name="r-${s}" value="ok"> ok</label>` +
    `<label><input type="radio" name="r-${s}" value="aendern"> ändern</label>` +
    `<label><input type="radio" name="r-${s}" value="ohne"> ohne Animation</label>` +
    `<label><input type="radio" name="r-${s}" value="offen"> offen</label></div>` +
    `<div class="aendern"><label>Motiv <select class="motiv">${motive.map(m => `<option value="${m}">${kurz(m)}</option>`).join("")}</select></label>` +
    `<label>oder anderes Motiv <input type="text" class="frei" size="26" placeholder="Name wie in der ZIP"></label>` +
    `<label>Drehung <select class="dreh"><option>0</option><option>90</option><option>180</option><option>270</option></select>°</label></div>`;
  liste.appendChild(div);
  const st = standVon(s);
  div.querySelector(`input[value="${st.art}"]`).checked = true;
  if (st.motiv) div.querySelector(".motiv").value = st.motiv;
  if (st.frei) div.querySelector(".frei").value = st.frei;
  div.querySelector(".dreh").value = String(st.drehen ?? v.drehen ?? 0);
  const lesen = () => {
    const art = div.querySelector("input[type=radio]:checked").value;
    stand[s] = {art, motiv: div.querySelector(".motiv").value, frei: div.querySelector(".frei").value.trim(),
                drehen: +div.querySelector(".dreh").value};
    speichern(); aktualisieren();
  };
  div.addEventListener("change", lesen);
  div.addEventListener("input", e => { if (e.target.classList.contains("frei")) lesen(); });
}

function aktualisieren() {
  let offen = 0; const zeilen = [];
  for (const s of slugs) {
    const v = DATEN[s], st = standVon(s), div = document.getElementById("a-" + s);
    div.classList.toggle("ae", st.art === "aendern");
    div.classList.toggle("erledigt", st.art !== "offen");
    if (st.art === "offen") offen++;
    const standard = v.sicher && !v.fehler;
    if (st.art === "ohne") zeilen.push(s + ": ohne Animation");
    else if (st.art === "aendern") zeilen.push(s + ": " + (st.frei || st.motiv || "<Motiv angeben>") + ", " + st.drehen + "°");
    else if (st.art === "ok" && !standard) zeilen.push(s + ": ok");
  }
  document.getElementById("zaehler").textContent = offen + " offen von " + slugs.length;
  document.getElementById("ausgabe").value = zeilen.join("\n");
  const nurOffen = document.getElementById("nurOffen").checked, nurUnsicher = document.getElementById("nurUnsicher").checked;
  for (const s of slugs) {
    const div = document.getElementById("a-" + s), st = standVon(s);
    div.style.display = (nurOffen && st.art !== "offen") || (nurUnsicher && DATEN[s].sicher && !DATEN[s].fehler) ? "none" : "";
  }
}
document.getElementById("nurOffen").onchange = document.getElementById("nurUnsicher").onchange = aktualisieren;
document.getElementById("kopieren").onclick = () => {
  const t = document.getElementById("ausgabe"); t.select();
  navigator.clipboard.writeText(t.value).then(() => document.getElementById("kopiert").textContent = "kopiert",
    () => { document.execCommand("copy"); document.getElementById("kopiert").textContent = "kopiert"; });
};
aktualisieren();
</script></body></html>
"""


def seite(ergebnis: dict[str, dict], kennung: str = "") -> str:
    daten = dict(ergebnis)
    daten["__kennung"] = kennung
    js = json.dumps(daten, ensure_ascii=False).replace("</", "<\\/")
    return VORLAGE.replace("__DATEN__", js)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__.splitlines()[0] + "\nAufruf: python -m renderer.pruefseite <ordner>", file=sys.stderr)
        return 2
    ordner = Path(argv[0])
    datei = ordner / "motivwahl.json"
    ergebnis = json.loads(datei.read_text(encoding="utf-8"))
    (ordner / "index.html").write_text(seite(ergebnis, str(datei.stat().st_mtime_ns)), encoding="utf-8")
    sicher = sum(1 for v in ergebnis.values() if v.get("sicher") and not v.get("fehler"))
    print(f"{ordner / 'index.html'}: {len(ergebnis)} Artikel, {sicher} sicher, {len(ergebnis) - sicher} zum Ansehen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
