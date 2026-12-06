// Abgleich: zuletzt die Datei "bereit" je Auftrag; erst dann fängt der Renderer an.
return $('Aufträge prüfen').all().map(item => ({
  json: { slug: item.json.slug, pfad: `${item.json.ordner}/bereit` },
  binary: { data: { data: Buffer.from('n8n\n').toString('base64'), mimeType: 'text/plain', fileName: 'bereit' } },
}));
