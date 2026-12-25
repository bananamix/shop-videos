// Antwort auf „finish“ prüfen und den Nachweis bauen. Der Nachweis wird sofort geschrieben (vor der Statusprüfung),
// damit derselbe Artikel nie zweimal veröffentlicht wird. Ein Entwurf (video_state DRAFT) bekommt keinen Nachweis.
if ($json.success !== true) throw new Error('Facebook: finish ohne success: ' + JSON.stringify($json).slice(0, 300));
const e = $('Einstellungen').first().json;
if (e.video_state !== 'PUBLISHED') return [];
const a = $('Post wählen').first().json;
const daten = { slug: a.slug, video_id: $('Upload prüfen').first().json.video_id, link: a.link, zeit: new Date().toISOString() };
return [{
  json: { pfad: `${e.jobs}/facebook/gepostet/${a.slug}.json`, ...daten },
  binary: { data: { data: Buffer.from(JSON.stringify(daten)).toString('base64'), mimeType: 'application/json', fileName: 'post.json' } },
}];
