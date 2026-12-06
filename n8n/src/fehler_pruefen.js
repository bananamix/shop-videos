// Galerie: Renderfehler der letzten 26 Stunden melden (ältere wurden schon gemeldet).
const grenze = Date.now() - 26 * 3600 * 1000;
const neu = $input.all()
  .map(i => i.json.data || {})
  .filter(r => r.status === 'fehler' && new Date(r.zeit).getTime() > grenze);
if (!neu.length) return [];
return [{ json: { anzahl: neu.length, meldung: `Renderfehler bei ${neu.length} Artikel(n): ` + neu.map(r => `${r.slug}: ${r.fehler}`).join(' | ') } }];
