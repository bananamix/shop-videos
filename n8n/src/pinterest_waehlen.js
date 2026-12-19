// Pinterest posten: freigegebenen Entwurf wählen. Freigabe = Slug in jobs/pinterest/freigabe.txt (eine Zeile je Artikel).
// Höchstens ein Pin pro Tag (MEZ) und nie zweimal derselbe Artikel.
const e = $('Einstellungen').first().json;
const frei = new Set(String(($('Freigabe lesen').first().json.data || '')).split(/\r?\n/).map(s => s.trim()).filter(s => s && !s.startsWith('#')));
const gepostet = $('Gepostet lesen').all().map(i => i.json.data || {}).filter(d => d.slug);
const heute = new Date().toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' });
const schon = new Set(gepostet.map(d => d.slug));
if (gepostet.some(d => d.zeit && new Date(d.zeit).toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' }) === heute)) return [];
const kandidaten = $input.all().map(i => i.json.data || {})
  .filter(d => d.slug && frei.has(d.slug) && !schon.has(d.slug) && d.video && d.poster && d.titel && d.link)
  .sort((a, b) => a.slug.localeCompare(b.slug));
if (!kandidaten.length) return [];
const d = kandidaten[0];
return [{ json: { ...d, ordner: `${e.jobs}/pinterest/entwurf/${d.slug}` } }];
