// Pinterest: Pin-Angaben aus seo.json prüfen (Grenzen der Pinterest-API: Titel 100, Beschreibung 800, Alt-Text 500).
const e = $('Einstellungen').first().json;
const seo = $input.first().json.data || {};
const p = seo.pinterest || {};
const video = ((seo.dateien || {}).galerie || {}).video;
const fehler = [];
if (!e.slug) fehler.push('in „Einstellungen“ den Artikelordner (slug) eintragen');
if (!p.titel || p.titel.length > 100) fehler.push('Titel fehlt oder ist zu lang');
if (!p.beschreibung || p.beschreibung.length > 800) fehler.push('Beschreibung fehlt oder ist zu lang');
if ((p.alt_text || '').length > 500) fehler.push('Alt-Text zu lang');
if (e.mit_link && !/^https:\/\//.test(p.link || '')) fehler.push('Link zur Produktseite fehlt');
if (!video) fehler.push('kein Video in seo.json');
if (fehler.length) throw new Error(`Pin ${e.slug}: ${fehler.join('; ')}`);
return [{ json: {
  slug: e.slug, ordner: `${e.jobs}/pinterest/${e.slug}`, video,
  titel: p.titel, beschreibung: p.beschreibung, alt_text: p.alt_text || '', link: p.link,
} }];
