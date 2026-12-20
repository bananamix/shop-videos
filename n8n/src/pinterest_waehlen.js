// Pinterest posten: freigegebenen Entwurf wählen. Freigabe = Slug in jobs/pinterest/freigabe.txt (eine Zeile je Artikel).
// Höchstens ein Pin pro Tag (MEZ) und nie zweimal derselbe Artikel.
// Saison-Kalender (pin.json: saison {name, von, bis}, aus pinterest/<shop>.yml: saisons): Artikel außerhalb ihres
// Fensters warten. Die Artikel einer laufenden Saison werden gleichmäßig über ihr Fenster verteilt: heute ist eine Saison
// dran, wenn sie hinter dem Plan liegt (übrige / übrige Tage >= alle / alle Tage); bei mehreren die früher endende.
// Sonst ein ganzjähriger Artikel (ohne saison), und gibt es keinen mehr, doch ein Saisonartikel (kein leerer Tag).
// Innerhalb einer Gruppe gilt die Reihenfolge von freigabe.txt.
const e = $('Einstellungen').first().json;
const zeilen = String(($('Freigabe lesen').first().json.data || '')).split(/\r?\n/).map(s => s.trim()).filter(s => s && !s.startsWith('#'));
const rang = new Map(zeilen.map((s, i) => [s, i]));
const gepostet = $('Gepostet lesen').all().map(i => i.json.data || {}).filter(d => d.slug);
const heute = e.heute || new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' });   // e.heute nur in Tests
const schon = new Set(gepostet.map(d => d.slug));
if (gepostet.some(d => d.zeit && new Date(d.zeit).toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' }) === heute)) return [];

const TAG = 86400000;
function ostern(jahr) {   // Ostersonntag (gregorianisch, Gauß/Meeus)
  const a = jahr % 19, b = Math.floor(jahr / 100), c = jahr % 100, d = Math.floor(b / 4), f = b % 4;
  const g = Math.floor((b + 8) / 25), h = (19 * a + b - d - Math.floor((b - g + 1) / 3) + 15) % 30;
  const i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * f + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
  const monat = Math.floor((h + l - 7 * m + 114) / 31), tag = ((h + l - 7 * m + 114) % 31) + 1;
  return Date.UTC(jahr, monat - 1, tag);
}
function datum(angabe, jahr) {   // "MM-TT" oder "ostern-56" / "ostern+3" -> ms (UTC-Mitternacht)
  const o = /^ostern([+-]\d+)$/.exec(angabe);
  if (o) return ostern(jahr) + Number(o[1]) * TAG;
  const [mo, ta] = angabe.split('-').map(Number);
  return Date.UTC(jahr, mo - 1, ta);
}
const [hj, hm, ht] = heute.split('-').map(Number);
const jetzt = Date.UTC(hj, hm - 1, ht);
function fenster(s) {   // laufendes Fenster {von, bis} (ms) oder null; Fenster über den Jahreswechsel möglich
  for (const jahr of [hj - 1, hj]) {
    const von = datum(s.von, jahr);
    let bis = datum(s.bis, jahr);
    if (bis < von) bis = datum(s.bis, jahr + 1);
    if (von <= jetzt && jetzt <= bis) return { von, bis };
  }
  return null;
}
function tagDatum(iso) {   // Posttag (MEZ) als ms
  const [j, m, t] = new Date(iso).toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' }).split('-').map(Number);
  return Date.UTC(j, m - 1, t);
}

const saisons = new Map();   // name -> {ende, fenster, artikel: []}
const ganzjaehrig = [];
for (const d of $input.all().map(i => i.json.data || {})) {
  if (!(d.slug && rang.has(d.slug) && !schon.has(d.slug) && d.video && d.poster && d.titel && d.link)) continue;
  if (d.saison && d.saison.von && d.saison.bis) {
    const f = fenster(d.saison);
    if (f === null) continue;                  // außerhalb der Saison: wartet
    const name = d.saison.name || `${d.saison.von}/${d.saison.bis}`;
    if (!saisons.has(name)) saisons.set(name, { name, f, artikel: [] });
    saisons.get(name).artikel.push(d);
  } else {
    ganzjaehrig.push(d);
  }
}
const nachFreigabe = (a, b) => rang.get(a.slug) - rang.get(b.slug);
const laufend = [...saisons.values()].sort((a, b) => a.f.bis - b.f.bis);
for (const s of laufend) {
  s.artikel.sort(nachFreigabe);
  const schonImFenster = gepostet.filter(g => g.saison === s.name && g.zeit && tagDatum(g.zeit) >= s.f.von).length;
  const uebrig = s.artikel.length, alle = uebrig + schonImFenster;
  const tageUebrig = Math.round((s.f.bis - jetzt) / TAG) + 1, tageAlle = Math.round((s.f.bis - s.f.von) / TAG) + 1;
  s.dran = uebrig * tageAlle >= tageUebrig * alle;   // hinter dem Plan oder genau darauf
}
ganzjaehrig.sort(nachFreigabe);
const dran = laufend.find(s => s.dran);
const d = dran ? dran.artikel[0] : (ganzjaehrig[0] || (laufend[0] && laufend[0].artikel[0]));
if (!d) return [];
return [{ json: { ...d, ordner: `${e.jobs}/pinterest/entwurf/${d.slug}` } }];
