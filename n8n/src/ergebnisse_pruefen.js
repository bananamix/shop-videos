// Galerie: fertige Videos (status ok) mit allen Angaben für den Upload.
const e = $('Einstellungen').first().json;
const out = [];
for (const item of $input.all()) {
  const r = item.json.data || {};
  if (r.status !== 'ok' || !r.produkt_id || !r.video || !r.poster) continue;
  out.push({ json: {
    slug: r.slug, produkt_id: r.produkt_id, ordner: `${e.jobs}/fertig/${r.slug}`,
    video: r.video, poster: r.poster, titel: r.titel || '', beschreibung: r.beschreibung || '',
    alt_poster: r.alt_poster || '',
  } });
}
return out.slice(0, Number(e.anzahl) || out.length);
