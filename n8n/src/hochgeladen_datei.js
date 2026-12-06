// Galerie: hochgeladen.json für den Renderer (der merkt sich den Stand und räumt auf).
const a = $('Je Artikel').item.json;
const daten = {
  video_id: $('Video hochladen').item.json.id,
  poster_id: $('Poster hochladen').item.json.id,
  zeit: new Date().toISOString(),
};
return {
  json: { slug: a.slug, pfad: `${a.ordner}/hochgeladen.json`, ...daten },
  binary: { data: { data: Buffer.from(JSON.stringify(daten)).toString('base64'), mimeType: 'application/json', fileName: 'hochgeladen.json' } },
};
