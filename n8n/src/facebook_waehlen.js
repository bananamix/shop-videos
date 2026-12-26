// Facebook posten: freigegebenen Entwurf wählen. Freigabe = Slug in jobs/facebook/freigabe.txt (eine Zeile je Artikel,
// Reihenfolge = Posting-Reihenfolge). Höchstens ein Post pro Tag (MEZ) und nie zweimal derselbe Artikel.
const e = $('Einstellungen').first().json;
if (!/^\d+$/.test(String(e.page_id || ''))) throw new Error('page_id in „Einstellungen“ fehlt (Zahl, die ID der Facebook-Seite)');
const zeilen = String(($('Freigabe lesen').first().json.data || '')).split(/\r?\n/).map(s => s.trim()).filter(s => s && !s.startsWith('#'));
const gepostet = $('Gepostet lesen').all().map(i => i.json.data || {}).filter(d => d.slug);
const tag = z => new Date(z).toLocaleDateString('sv-SE', { timeZone: 'Europe/Berlin' });
const heute = e.heute || tag(Date.now());   // e.heute nur in Tests
if (gepostet.some(d => d.zeit && tag(d.zeit) === heute)) return [];
const schon = new Set(gepostet.map(d => d.slug));
const entwuerfe = new Map($input.all().map(i => i.json.data || {})
  .filter(d => d.slug && d.video && d.text).map(d => [d.slug, d]));
const slug = zeilen.find(s => entwuerfe.has(s) && !schon.has(s));
if (!slug) return [];
return [{ json: { ...entwuerfe.get(slug), ordner: `${e.jobs}/facebook/entwurf/${slug}` } }];
