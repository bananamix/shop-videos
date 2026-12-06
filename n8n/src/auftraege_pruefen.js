// Abgleich: auftraege.json des Renderers prüfen und die ersten "anzahl" Aufträge als Items ausgeben.
// Eingabe: ein Item mit json.data = Inhalt von auftraege.json (aus "Aufträge auspacken").
const e = $('Einstellungen').first().json;
const a = $input.first().json.data || {};
const start = new Date(e.start).getTime();
// katalog_zeit ist auf Sekunden gekürzt, deshalb 2 s Toleranz
if (!a.katalog_zeit || new Date(a.katalog_zeit).getTime() < start - 2000) {
  throw new Error('auftraege.json passt nicht zum gerade geschriebenen Katalog: läuft der Renderer (Stack shop-video)?');
}
const katalog = {};
for (const p of $('Katalog laden').all()) katalog[p.json.id] = p.json;
const auftraege = (a.auftraege || []).slice(0, Number(e.anzahl) || 0);
return auftraege
  .filter(x => katalog[x.id])
  .map(x => ({ json: { id: x.id, slug: x.slug, ordner: `${e.jobs}/eingang/${x.slug}`, bilder: x.bilder, produkt: katalog[x.id] } }));
